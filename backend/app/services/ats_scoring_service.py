"""Deterministic 50/25/25 ATS scoring engine (Keyword Match, Formatting, Section Completeness)."""
import re

from app.services.keyword_service import (
    _WORD_RE,
    extract_jd_terms,
    stem_token,
    term_matches_resume,
)

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(\+?\d[\d\s().-]{7,}\d)")
_LINK_RE = re.compile(r"(github\.com|linkedin\.com|https?://)", re.IGNORECASE)

_SECTION_PATTERNS = {
    "contact": lambda t: bool(_EMAIL_RE.search(t) or _PHONE_RE.search(t)),
    "summary": lambda t: bool(
        re.search(r"\b(summary|objective|profile|about me)\b", t, re.IGNORECASE)
    ),
    "education": lambda t: bool(
        re.search(r"\b(education|university|bachelor|master|b\.?sc|m\.?sc|degree|cgpa|gpa)\b", t, re.IGNORECASE)
    ),
    "skills": lambda t: bool(
        re.search(r"\b(skills|technologies|tech stack|tools|programming languages)\b", t, re.IGNORECASE)
    ),
    "experience_or_projects": lambda t: bool(
        re.search(r"\b(experience|employment|internship|projects|capstone|hackathon|work history)\b", t, re.IGNORECASE)
    ),
}


def _evaluate_formatting(resume_text: str) -> tuple[int, list[dict]]:
    score = 100
    deductions: list[dict] = []
    words = resume_text.split()
    word_count = len(words)
    lines = [ln.strip() for ln in resume_text.splitlines() if ln.strip()]

    if not (_EMAIL_RE.search(resume_text) and _PHONE_RE.search(resume_text)):
        loss = 20
        score -= loss
        deductions.append({
            "category": "formatting",
            "points_lost": loss,
            "reason": "Missing complete contact details (email and phone number).",
            "fix": "Add a clear header with your email address and phone number.",
        })

    if word_count < 120:
        loss = 25
        score -= loss
        deductions.append({
            "category": "formatting",
            "points_lost": loss,
            "reason": f"Resume text is very brief ({word_count} words); ATS parsers prefer structured detail.",
            "fix": "Expand project and experience bullet points to 200–700 words.",
        })
    elif word_count > 1300:
        loss = 15
        score -= loss
        deductions.append({
            "category": "formatting",
            "points_lost": loss,
            "reason": f"Resume is very long ({word_count} words), which may exceed 1–2 pages.",
            "fix": "Trim older or unrelated details to keep the resume concise.",
        })

    # Detect pipe/tab table-like multi-column formatting artifacts
    table_lines = sum(1 for ln in lines if ln.count("|") >= 2 or "\t\t" in ln or "   " in ln and ln.count("   ") >= 3)
    if lines and table_lines / max(len(lines), 1) > 0.25:
        loss = 20
        score -= loss
        deductions.append({
            "category": "formatting",
            "points_lost": loss,
            "reason": "Detected multi-column or table-style spacing that can scramble ATS parsing.",
            "fix": "Use a clean single-column layout without tables or multi-column text boxes.",
        })

    # Detect standard headings
    heading_hits = sum(
        1 for key in ("summary", "education", "skills", "experience_or_projects")
        if _SECTION_PATTERNS[key](resume_text)
    )
    if heading_hits < 3:
        loss = 20
        score -= loss
        deductions.append({
            "category": "formatting",
            "points_lost": loss,
            "reason": "Few standard ATS section headings detected.",
            "fix": "Use standard headings: Summary, Education, Projects, Experience, Skills.",
        })

    # Bullet structure check
    bullet_lines = sum(1 for ln in lines if ln.startswith(("-", "*", "•")))
    if bullet_lines == 0 and len(lines) > 5:
        loss = 15
        score -= loss
        deductions.append({
            "category": "formatting",
            "points_lost": loss,
            "reason": "No bullet points detected; dense paragraphs reduce scannability.",
            "fix": "Format project and role achievements as concise bullet points starting with action verbs.",
        })

    return max(0, score), deductions


def _evaluate_completeness(resume_text: str) -> tuple[int, list[dict], list[str]]:
    present: list[str] = []
    missing_sections: list[str] = []
    deductions: list[dict] = []

    labels = {
        "contact": ("Contact Information", "Add your email, phone, city, and LinkedIn/GitHub links."),
        "summary": ("Summary / Objective", "Add a concise 2–3 sentence summary aligned to the target role."),
        "education": ("Education", "Include your university, degree, and expected graduation year."),
        "skills": ("Skills", "List your technical skills grouped cleanly by category."),
        "experience_or_projects": ("Experience or Projects", "Add internships, capstone projects, or hackathons."),
    }

    for key, check in _SECTION_PATTERNS.items():
        if check(resume_text):
            present.append(key)
        else:
            missing_sections.append(key)
            title, fix = labels[key]
            deductions.append({
                "category": "completeness",
                "points_lost": 20,
                "reason": f"Missing {title} section.",
                "fix": fix,
            })

    score = len(present) * 20
    return score, deductions, missing_sections


def analyze_resume(
    resume_text: str,
    job_description: str,
    custom_keywords: list[str] | None = None,
    *,
    keyword_weight: float = 0.50,
    formatting_weight: float = 0.25,
    completeness_weight: float = 0.25,
) -> dict:
    """Deterministic ATS score (50% keywords, 25% formatting, 25% completeness) with deduction explanations."""
    resume_lower = resume_text.casefold()
    resume_stems = {stem_token(tok) for tok in _WORD_RE.findall(resume_lower)}

    jd_terms = extract_jd_terms(job_description, custom_keywords)
    job_skills = jd_terms["skills"]
    job_keywords = jd_terms["keywords"]

    matched_skills = [s for s in job_skills if term_matches_resume(resume_lower, resume_stems, s)]
    missing_skills = [s for s in job_skills if s not in matched_skills]

    matched_keywords = [k for k in job_keywords if term_matches_resume(resume_lower, resume_stems, k)]
    missing_keywords = [k for k in job_keywords if k not in matched_keywords]

    total_terms = len(job_skills) + len(job_keywords)
    matched_terms = len(matched_skills) + len(matched_keywords)
    if total_terms > 0:
        # Weight detected technical skills slightly higher inside keyword match
        skill_ratio = len(matched_skills) / len(job_skills) if job_skills else None
        kw_ratio = len(matched_keywords) / len(job_keywords) if job_keywords else None
        if skill_ratio is not None and kw_ratio is not None:
            keyword_score = round((skill_ratio * 0.65 + kw_ratio * 0.35) * 100)
        elif skill_ratio is not None:
            keyword_score = round(skill_ratio * 100)
        else:
            keyword_score = round((kw_ratio or 0.0) * 100)
    else:
        keyword_score = 0

    deductions: list[dict] = []
    if missing_skills or missing_keywords:
        missing_preview = ", ".join((missing_skills + missing_keywords)[:6])
        kw_lost = max(0, 100 - keyword_score)
        if kw_lost > 0:
            deductions.append({
                "category": "keywords",
                "points_lost": kw_lost,
                "reason": f"Missing {len(missing_skills) + len(missing_keywords)} job terms (e.g. {missing_preview}).",
                "fix": f"Incorporate relevant missing skills you actually possess: {missing_preview}.",
            })

    formatting_score, fmt_deductions = _evaluate_formatting(resume_text)
    completeness_score, cmp_deductions, missing_sections = _evaluate_completeness(resume_text)
    deductions.extend(fmt_deductions)
    deductions.extend(cmp_deductions)

    # Normalize weights safely in case custom weights are tested
    weight_sum = keyword_weight + formatting_weight + completeness_weight
    if weight_sum <= 0:
        keyword_weight, formatting_weight, completeness_weight, weight_sum = 0.50, 0.25, 0.25, 1.0

    ats_score = round(
        (
            keyword_score * keyword_weight
            + formatting_score * formatting_weight
            + completeness_score * completeness_weight
        )
        / weight_sum
    )
    ats_score = max(0, min(100, ats_score))

    return {
        "ats_score": ats_score,
        "keyword_score": keyword_score,
        "formatting_score": formatting_score,
        "completeness_score": completeness_score,
        "deductions": deductions,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "missing_sections": missing_sections,
        "total_terms": total_terms,
        "matched_terms": matched_terms,
    }


def score_verdict(ats_score: int) -> str:
    if ats_score >= 80:
        return "Strong (80+)"
    if ats_score >= 50:
        return "Needs improvement (50-79)"
    return "Weak (<50)"


def compute_improvement_potential(
    analysis_result: dict,
    *,
    keyword_weight: float = 0.50,
    formatting_weight: float = 0.25,
    completeness_weight: float = 0.25,
) -> dict:
    """Compute max achievable score if missing keywords/sections were fixed and rank top 5 fixes."""
    weight_sum = keyword_weight + formatting_weight + completeness_weight or 1.0
    max_achievable = round(
        (100 * keyword_weight + 100 * formatting_weight + 100 * completeness_weight) / weight_sum
    )
    current = analysis_result["ats_score"]

    ranked_fixes: list[dict] = []
    for d in analysis_result.get("deductions", []):
        cat = d["category"]
        cat_weight = (
            keyword_weight if cat == "keywords"
            else formatting_weight if cat == "formatting"
            else completeness_weight
        ) / weight_sum
        estimated_gain = max(1, round(d["points_lost"] * cat_weight))
        ranked_fixes.append({
            "category": cat,
            "estimated_gain": estimated_gain,
            "reason": d["reason"],
            "fix": d["fix"],
        })

    ranked_fixes.sort(key=lambda item: -item["estimated_gain"])
    return {
        "current_score": current,
        "max_achievable_score": max(current, min(100, max_achievable)),
        "verdict": score_verdict(current),
        "top_fixes": ranked_fixes[:5],
    }
