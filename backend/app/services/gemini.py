"""Compatibility wrapper around app.services.ai_service."""
from app.services.ai_service import (
    builder_ai_assist,
    check_invented_facts,
    generate_cover_letter,
    generate_resume_suggestions,
    rewrite_resume_bullet,
    rewrite_resume_bullets,
)

__all__ = [
    "builder_ai_assist",
    "check_invented_facts",
    "generate_cover_letter",
    "generate_resume_suggestions",
    "rewrite_resume_bullet",
    "rewrite_resume_bullets",
]
