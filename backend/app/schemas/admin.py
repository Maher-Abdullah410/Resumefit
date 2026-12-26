import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RevealContentIn(BaseModel):
    reason: str = Field(min_length=5, max_length=500)


class ReviewStatusIn(BaseModel):
    review_status: Literal["unreviewed", "reviewed", "flagged"]
    admin_note: str | None = Field(default=None, max_length=2000)


class ScoringConfigIn(BaseModel):
    keyword_weight: float = Field(ge=0.0, le=1.0)
    formatting_weight: float = Field(ge=0.0, le=1.0)
    completeness_weight: float = Field(ge=0.0, le=1.0)
    confirm: bool = True


class ScoringTestIn(BaseModel):
    resume_text: str = Field(min_length=50, max_length=30000)
    job_description: str = Field(min_length=30, max_length=10000)
    keyword_weight: float = 0.50
    formatting_weight: float = 0.25
    completeness_weight: float = 0.25


class AdminSuspendIn(BaseModel):
    is_suspended: bool
    reason: str = Field(min_length=3, max_length=500)


class AdminManualPaymentReviewIn(BaseModel):
    note: str = Field(default="", max_length=500)


class AdminAuditOut(BaseModel):
    id: uuid.UUID
    actor_email_masked: str | None
    actor_role: str
    action: str
    target_type: str
    target_id: str
    reason: str | None
    metadata_json: dict
    ip_address: str | None
    created_at: datetime
