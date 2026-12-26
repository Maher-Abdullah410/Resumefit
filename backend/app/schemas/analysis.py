import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ExtractKeywordsIn(BaseModel):
    job_description: str = Field(min_length=20, max_length=10000)


class ExtractKeywordsOut(BaseModel):
    skills: list[str]
    keywords: list[str]


class AnalysisCreate(BaseModel):
    job_title: str = Field(default="Resume analysis", min_length=1, max_length=120)
    custom_keywords: list[Annotated[str, Field(min_length=2, max_length=40)]] = Field(
        default_factory=list, max_length=30
    )
    resume_text: str = Field(min_length=100, max_length=30000)
    job_description: str = Field(min_length=50, max_length=10000)
    resume_id: uuid.UUID | None = None
    source: Literal["uploaded", "built"] = "uploaded"
    template_used: str | None = None

    @field_validator("resume_text", "job_description")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be blank")
        return value


class ResumeTextUpdateIn(BaseModel):
    resume_text: str = Field(min_length=100, max_length=30000)
    custom_keywords: list[str] | None = None


class RewriteRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    analysis_id: uuid.UUID
    original_bullet: str
    rewritten_bullet: str
    edited_bullet: str | None = None
    status: str
    hallucination_flags: list[str] = Field(default_factory=list)
    created_at: datetime


class AnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_title: str
    source: str = "uploaded"
    template_used: str | None = None
    custom_keywords: list[str]
    ats_score: int
    keyword_score: int = 0
    formatting_score: int = 0
    completeness_score: int = 0
    deductions: list[dict] = Field(default_factory=list)
    matched_skills: list[str]
    missing_skills: list[str]
    matched_keywords: list[str]
    missing_keywords: list[str]
    suggestions: list[str]
    suggestions_error: str | None
    created_at: datetime


class AnalysisDetail(AnalysisOut):
    resume_text: str
    job_description: str
    cover_letter_draft: str | None = None
    rewrites: list[RewriteRecordOut] = Field(default_factory=list)


class RewriteRequest(BaseModel):
    bullet: str = Field(min_length=3, max_length=2000)


class BatchRewriteRequest(BaseModel):
    bullets: list[Annotated[str, Field(min_length=3, max_length=1000)]] = Field(min_length=1, max_length=10)


class RewriteDecisionIn(BaseModel):
    status: Literal["accepted", "edited", "rejected", "pending"]
    edited_bullet: str | None = Field(default=None, max_length=2000)


class RewriteOut(BaseModel):
    suggestion: str
    hallucination_flags: list[str] = Field(default_factory=list)


class CoverLetterOut(BaseModel):
    cover_letter: str
