"""LangChain + Google Gemini AI service with 3x retry, no-invented-facts rule, and hallucination post-check."""
import json
import logging
import re
import time
import uuid
from collections.abc import Mapping

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.models.admin import AiCallLog

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
MAX_SUGGESTIONS = 5

NO_INVENTED_FACTS_RULE = (
    "CRITICAL RULE — NO INVENTED FACTS: "
    "Use ONLY facts, employers, job titles, degrees, projects, technologies, metrics, and numbers "
    "explicitly present in the user's supplied text. NEVER invent experience, companies, titles, "
    "credentials, dates, or statistics. If essential details are missing, state what question the "
    "user should answer instead of making anything up."
)

_NUMBER_RE = re.compile(r"(?<!\w)\d+(?:\.\d+)?%?")
_DEGREE_TERMS = {
    "phd", "doctorate", "master", "masters", "msc", "m.sc", "mba",
    "bachelor", "bachelors", "bsc", "b.sc", "bs", "ms", "certified", "certification",
}
_TITLE_TERMS = {
    "ceo", "cto", "vp", "director", "principal", "staff", "architect",
    "manager", "lead", "senior", "head",
}
_PROPER_NOUN_RE = re.compile(r"\b[A-Z][a-zA-Z0-9&.-]{2,}(?:\s+[A-Z][a-zA-Z0-9&.-]{2,})*\b")
_COMMON_CAPITALIZED = {
    "the", "and", "for", "with", "built", "developed", "created", "designed",
    "implemented", "improved", "managed", "led", "reduced", "increased", "deployed",
    "automated", "engineered", "architected", "optimized", "collaborated", "using",
    "api", "rest", "sql", "aws", "gcp", "docker", "react", "python", "fastapi",
}


def check_invented_facts(original_text: str, candidate_text: str, allowed_context: str = "") -> list[str]:
    """Post-check flagging rewrites containing new numbers, degrees, titles, or proper entities."""
    flags: list[str] = []
    baseline = f"{original_text}\n{allowed_context}"
    orig_lower = original_text.casefold()
    cand_lower = candidate_text.casefold()

    orig_nums = set(_NUMBER_RE.findall(original_text))
    cand_nums = set(_NUMBER_RE.findall(candidate_text))
    new_nums = sorted(cand_nums - orig_nums)
    if new_nums:
        flags.append(f"New number(s)/metric(s) not in original: {', '.join(new_nums[:5])}")

    new_degrees = sorted(
        term for term in _DEGREE_TERMS
        if re.search(rf"\b{re.escape(term)}\b", cand_lower)
        and not re.search(rf"\b{re.escape(term)}\b", orig_lower)
    )
    if new_degrees:
        flags.append(f"New credential/degree term(s) not in original: {', '.join(new_degrees)}")

    new_titles = sorted(
        term for term in _TITLE_TERMS
        if re.search(rf"\b{re.escape(term)}\b", cand_lower)
        and not re.search(rf"\b{re.escape(term)}\b", orig_lower)
    )
    if new_titles:
        flags.append(f"New seniority/title claim(s) not in original: {', '.join(new_titles)}")

    baseline_lower = baseline.casefold()
    new_entities: list[str] = []
    for match in _PROPER_NOUN_RE.finditer(candidate_text):
        phrase = match.group(0)
        if match.start() == 0:
            # Skip first capitalized word of sentence unless multi-word
            if " " not in phrase:
                continue
        if phrase.casefold() in _COMMON_CAPITALIZED:
            continue
        if phrase.casefold() not in baseline_lower and phrase not in new_entities:
            new_entities.append(phrase)
    if new_entities:
        flags.append(f"Unverified entity/proper noun(s): {', '.join(new_entities[:4])}")

    return flags


def _strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.rstrip().endswith("```"):
            cleaned = cleaned.rstrip()[:-3]
    return cleaned.strip()


def _create_llm():
    settings = get_settings()
    if not settings.gemini_api_key or not settings.gemini_api_key.strip():
        raise AppError(
            503,
            "GEMINI_NOT_CONFIGURED",
            "AI features are unavailable because GEMINI_API_KEY is not configured.",
        )
    return ChatGoogleGenerativeAI(
        model=settings.gemini_model.strip(),
        google_api_key=settings.gemini_api_key.strip(),
        temperature=0.2,
        max_output_tokens=2048,
        timeout=45,
        max_retries=0,  # Managed explicitly in _invoke_with_retry so retries are logged
    )


def _log_ai_call(
    db: Session | None,
    *,
    user_id: uuid.UUID | None,
    operation: str,
    status: str,
    retries: int,
    flagged_hallucination: bool,
    latency_ms: int,
    error_code: str | None = None,
) -> None:
    if db is None:
        return
    try:
        db.add(
            AiCallLog(
                user_id=user_id,
                operation=operation,
                status=status,
                retries=retries,
                flagged_hallucination=flagged_hallucination,
                latency_ms=latency_ms,
                error_code=error_code,
            )
        )
        db.flush()
    except Exception:
        logger.debug("Could not persist AiCallLog", exc_info=True)


def _message_content_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, str):
                text_parts.append(block)
            elif isinstance(block, Mapping):
                text = block.get("text")
                if isinstance(text, str):
                    text_parts.append(text)
        return "\n".join(text_parts)
    return ""


def _invoke_with_retry(
    system_prompt: str,
    user_prompt: str,
    *,
    operation: str,
    db: Session | None = None,
    user_id: uuid.UUID | None = None,
) -> tuple[str, int, int]:
    """Invoke LangChain Gemini chat model with up to 3 attempts."""
    llm = _create_llm()
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
    start = time.monotonic()
    last_exc: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = llm.invoke(messages)
            content = _message_content_text(response.content)
            latency_ms = int((time.monotonic() - start) * 1000)
            return content, attempt - 1, latency_ms
        except AppError:
            raise
        except Exception as exc:
            last_exc = exc
            logger.warning("Gemini LangChain attempt %d/%d failed: %s", attempt, MAX_RETRIES, exc)
            if attempt < MAX_RETRIES:
                time.sleep(0.4 * attempt)

    latency_ms = int((time.monotonic() - start) * 1000)
    err_str = str(last_exc).lower()
    if "401" in err_str or "403" in err_str or "api_key" in err_str or "permission" in err_str:
        code, msg = "GEMINI_AUTH_ERROR", "Gemini rejected the API key or permissions."
    elif "429" in err_str or "quota" in err_str or "resource_exhausted" in err_str:
        code, msg = "GEMINI_QUOTA_EXCEEDED", "Gemini quota or rate limit reached. Try again later."
    elif "404" in err_str or "not found" in err_str:
        code, msg = "GEMINI_MODEL_NOT_FOUND", "Configured Gemini model was not found."
    else:
        code, msg = "GEMINI_SERVICE_ERROR", "AI service is temporarily unavailable after 3 attempts."

    _log_ai_call(
        db,
        user_id=user_id,
        operation=operation,
        status="failed",
        retries=MAX_RETRIES - 1,
        flagged_hallucination=False,
        latency_ms=latency_ms,
        error_code=code,
    )
    raise AppError(502, code, msg)


def _parse_json_response(raw_text: str) -> dict:
    cleaned = _strip_code_fences(raw_text)
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            try:
                data = json.loads(cleaned[start : end + 1])
                if isinstance(data, dict):
                    return data
            except json.JSONDecodeError:
                pass
    raise AppError(502, "GEMINI_INVALID_RESPONSE", "AI returned an unreadable response. Please retry.")


def generate_resume_suggestions(
    resume_text: str,
    job_description: str,
    *,
    db: Session | None = None,
    user_id: uuid.UUID | None = None,
) -> list[str]:
    system_prompt = (
        "You are an ATS resume advisor.\n"
        f"{NO_INVENTED_FACTS_RULE}\n"
        'Respond strictly with JSON: {"suggestions": ["..."]} containing 3 to 5 concrete suggestions.'
    )
    user_prompt = (
        f"Job Description:\n{job_description[:4000]}\n\n"
        f"Candidate Resume:\n{resume_text[:8000]}"
    )
    raw, retries, latency_ms = _invoke_with_retry(
        system_prompt, user_prompt, operation="suggestions", db=db, user_id=user_id
    )
    data = _parse_json_response(raw)
    suggestions = [str(item).strip() for item in data.get("suggestions", []) if str(item).strip()]
    _log_ai_call(
        db,
        user_id=user_id,
        operation="suggestions",
        status="success",
        retries=retries,
        flagged_hallucination=False,
        latency_ms=latency_ms,
    )
    return suggestions[:MAX_SUGGESTIONS]


def rewrite_resume_bullets(
    bullets: list[str],
    job_description: str,
    full_resume_text: str,
    *,
    db: Session | None = None,
    user_id: uuid.UUID | None = None,
) -> list[dict]:
    """Rewrite 1 to 10 selected bullets aligned to JD, running a no-invented-facts post-check."""
    system_prompt = (
        "You are a factual resume editor tailoring bullet points for an applicant tracking system.\n"
        f"{NO_INVENTED_FACTS_RULE}\n"
        "Respond strictly with JSON: {\"rewrites\": [{\"original\": \"...\", \"rewritten\": \"...\"}]} "
        "preserving the exact order and count of the input bullets."
    )
    bullet_lines = "\n".join(f"{i + 1}. {b}" for i, b in enumerate(bullets))
    user_prompt = (
        f"Job Description:\n{job_description[:4000]}\n\n"
        f"Full Resume Context (for factual grounding only):\n{full_resume_text[:6000]}\n\n"
        f"Bullets to rewrite:\n{bullet_lines}"
    )
    raw, retries, latency_ms = _invoke_with_retry(
        system_prompt, user_prompt, operation="rewrite", db=db, user_id=user_id
    )
    data = _parse_json_response(raw)
    raw_items = data.get("rewrites", [])
    results: list[dict] = []
    any_flagged = False

    for idx, orig in enumerate(bullets):
        rewritten = ""
        if idx < len(raw_items) and isinstance(raw_items[idx], dict):
            rewritten = str(raw_items[idx].get("rewritten", "")).strip()
        if not rewritten:
            rewritten = orig
        flags = check_invented_facts(orig, rewritten, allowed_context=full_resume_text)
        if flags:
            any_flagged = True
        results.append({
            "original_bullet": orig,
            "rewritten_bullet": rewritten,
            "hallucination_flags": flags,
        })

    _log_ai_call(
        db,
        user_id=user_id,
        operation="rewrite",
        status="success",
        retries=retries,
        flagged_hallucination=any_flagged,
        latency_ms=latency_ms,
    )
    return results


def rewrite_resume_bullet(
    bullet: str,
    resume_text: str,
    job_description: str,
    *,
    db: Session | None = None,
    user_id: uuid.UUID | None = None,
) -> str:
    """Single-bullet compatibility wrapper."""
    items = rewrite_resume_bullets([bullet], job_description, resume_text, db=db, user_id=user_id)
    return items[0]["rewritten_bullet"]


def generate_cover_letter(
    resume_text: str,
    job_description: str,
    *,
    db: Session | None = None,
    user_id: uuid.UUID | None = None,
) -> str:
    system_prompt = (
        "You write concise, honest, professional cover letters (under 320 words).\n"
        f"{NO_INVENTED_FACTS_RULE}\n"
        'Respond strictly with JSON: {"cover_letter": "..."}'
    )
    user_prompt = (
        f"Job Description:\n{job_description[:4000]}\n\n"
        f"Candidate Resume:\n{resume_text[:8000]}"
    )
    raw, retries, latency_ms = _invoke_with_retry(
        system_prompt, user_prompt, operation="cover_letter", db=db, user_id=user_id
    )
    data = _parse_json_response(raw)
    letter = str(data.get("cover_letter", "")).strip()
    if not letter:
        raise AppError(502, "GEMINI_INVALID_RESPONSE", "AI returned an empty cover letter.")
    flags = check_invented_facts(resume_text, letter)
    _log_ai_call(
        db,
        user_id=user_id,
        operation="cover_letter",
        status="success",
        retries=retries,
        flagged_hallucination=bool(flags),
        latency_ms=latency_ms,
    )
    return letter


def builder_ai_assist(
    mode: str,
    target_role: str,
    supplied_data: dict,
    *,
    db: Session | None = None,
    user_id: uuid.UUID | None = None,
) -> dict:
    """AI assistance for Resume Builder (summary, project_bullets, skills) with no invented facts."""
    system_prompt = (
        "You are an encouraging resume coach helping students and fresh graduates.\n"
        f"{NO_INVENTED_FACTS_RULE}\n"
        "If the user supplied too little information to write a factual result without guessing, "
        "return clarifying questions in 'questions' instead of inventing details.\n"
        'Respond strictly with JSON: {"content": "...", "items": ["..."], "questions": ["..."]}'
    )
    user_prompt = (
        f"Assist mode: {mode}\n"
        f"Target role: {target_role}\n"
        f"User-supplied details:\n{json.dumps(supplied_data, ensure_ascii=False)[:6000]}"
    )
    raw, retries, latency_ms = _invoke_with_retry(
        system_prompt, user_prompt, operation="builder_assist", db=db, user_id=user_id
    )
    data = _parse_json_response(raw)
    content = str(data.get("content", "")).strip()
    items = [str(i).strip() for i in data.get("items", []) if str(i).strip()]
    questions = [str(q).strip() for q in data.get("questions", []) if str(q).strip()]
    source_blob = json.dumps(supplied_data, ensure_ascii=False)
    combined_output = f"{content}\n" + "\n".join(items)
    flags = check_invented_facts(source_blob, combined_output) if mode != "skills" else []

    _log_ai_call(
        db,
        user_id=user_id,
        operation="builder_assist",
        status="success",
        retries=retries,
        flagged_hallucination=bool(flags),
        latency_ms=latency_ms,
    )
    return {
        "content": content,
        "items": items,
        "questions": questions,
        "hallucination_flags": flags,
    }
