import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ResumeSectionsPayload(BaseModel):
    personal_info: dict = Field(default_factory=dict)
    summary: str = Field(default="", max_length=3000)
    education: list[dict] = Field(default_factory=list)
    projects: list[dict] = Field(default_factory=list)
    experience: list[dict] = Field(default_factory=list)
    skills: dict = Field(default_factory=dict)
    optional_sections: dict = Field(default_factory=dict)


class ResumeBuilderCreate(BaseModel):
    title: str = Field(default="My Beginner Resume", min_length=1, max_length=120)
    target_role: str = Field(default="Software Engineer Intern", min_length=1, max_length=120)
    template: Literal["ats_safe", "classic", "modern"] = "ats_safe"
    include_photo: bool = False
    source: Literal["builder", "uploaded"] = "builder"
    sections: ResumeSectionsPayload = Field(default_factory=ResumeSectionsPayload)


class ResumeBuilderUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    target_role: str | None = Field(default=None, min_length=1, max_length=120)
    template: Literal["ats_safe", "classic", "modern"] | None = None
    include_photo: bool | None = None
    sections: ResumeSectionsPayload | None = None


class ResumeBuilderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    target_role: str
    template: str
    include_photo: bool
    photo_id: uuid.UUID | None = None
    source: str
    sections: ResumeSectionsPayload
    rendered_text: str
    warnings: list[dict] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class BuilderAiAssistIn(BaseModel):
    mode: Literal["summary", "project_bullets", "skills"]
    target_role: str = Field(min_length=2, max_length=120)
    supplied_data: dict = Field(default_factory=dict)


class BuilderAiAssistOut(BaseModel):
    content: str = ""
    items: list[str] = Field(default_factory=list)
    questions: list[str] = Field(default_factory=list)
    hallucination_flags: list[str] = Field(default_factory=list)


class SendToAnalyzerIn(BaseModel):
    job_title: str = Field(default="Target Role", min_length=1, max_length=120)
    job_description: str = Field(min_length=50, max_length=10000)
    custom_keywords: list[str] = Field(default_factory=list)


class ImportPdfTextIn(BaseModel):
    title: str = Field(default="Imported Resume", min_length=1, max_length=120)
    target_role: str = Field(default="Software Engineer", min_length=1, max_length=120)
    extracted_text: str = Field(min_length=30, max_length=30000)
