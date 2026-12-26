import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, LargeBinary, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Photo(Base):
    """Encrypted profile photo uploaded for optional inclusion in Designed resume exports."""

    __tablename__ = "photos"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    crop_shape: Mapped[str] = mapped_column(String(16), nullable=False, default="circle", server_default="circle")
    encrypted_blob: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


Index("idx_photos_user_id", Photo.user_id)


class Resume(Base):
    """Saved resume created via the Beginner Resume Builder or imported from a PDF."""

    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False, default="Untitled Resume")
    target_role: Mapped[str] = mapped_column(String(120), nullable=False, default="Software Engineer")
    template: Mapped[str] = mapped_column(String(32), nullable=False, default="ats_safe", server_default="ats_safe")
    include_photo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    photo_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("photos.id", ondelete="SET NULL"), nullable=True)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="builder", server_default="builder")
    encrypted_raw_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


Index("idx_resumes_user_updated", Resume.user_id, Resume.updated_at)


class ResumeSection(Base):
    """Structured sections for a Resume Builder document."""

    __tablename__ = "resume_sections"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    resume_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    personal_info: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    education: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    projects: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    experience: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    skills: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    optional_sections: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
