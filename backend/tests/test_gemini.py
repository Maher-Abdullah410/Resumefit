import json
from types import SimpleNamespace

import pytest

from app.core.errors import AppError
from app.services import ai_service


def test_check_invented_facts_flags_new_numbers_degrees_and_titles():
    orig = "Built a Python API using FastAPI and PostgreSQL for student records."
    rewritten = "Senior Lead Architect who boosted speed by 45% with a PhD at Acme Corp."
    flags = ai_service.check_invented_facts(orig, rewritten)
    assert any("45%" in f for f in flags)
    assert any("phd" in f.lower() for f in flags)
    assert any("senior" in f.lower() or "lead" in f.lower() for f in flags)


def test_ai_retries_three_times_and_raises_friendly_error(monkeypatch):
    calls = {"n": 0}

    class BrokenLlm:
        def invoke(self, messages):
            calls["n"] += 1
            raise RuntimeError("429 resource_exhausted quota")

    monkeypatch.setattr(ai_service, "_create_llm", lambda: BrokenLlm())
    monkeypatch.setattr(ai_service.time, "sleep", lambda _s: None)

    with pytest.raises(AppError) as exc:
        ai_service.generate_resume_suggestions("Resume text here", "Job description here")

    assert calls["n"] == 3
    assert exc.value.code == "GEMINI_QUOTA_EXCEEDED"


def test_ai_unconfigured_raises_503(monkeypatch):
    monkeypatch.setattr(
        ai_service,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key="", gemini_model="gemini-3.5-flash-lite"),
    )
    with pytest.raises(AppError) as exc:
        ai_service._create_llm()
    assert exc.value.status_code == 503
    assert exc.value.code == "GEMINI_NOT_CONFIGURED"


def test_rewrite_extracts_text_from_langchain_content_blocks(monkeypatch):
    original = "Built a Python API and reduced response latency by 20%."
    rewritten = "Developed a Python API that decreased response latency by 20%."

    class BlockContentLlm:
        def invoke(self, messages):
            return SimpleNamespace(
                content=[
                    {
                        "type": "text",
                        "text": (
                            "```json\n"
                            f"{json.dumps({'rewrites': [{'original': original, 'rewritten': rewritten}]})}\n"
                            "```"
                        ),
                        "extras": {"signature": "ignored metadata"},
                    }
                ]
            )

    monkeypatch.setattr(ai_service, "_create_llm", lambda: BlockContentLlm())

    result = ai_service.rewrite_resume_bullets(
        [original],
        "Seeking a backend engineer experienced in Python APIs.",
        original,
    )

    assert result[0]["rewritten_bullet"] == rewritten
