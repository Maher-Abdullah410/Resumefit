"""Append-only audit logging and PII masking utilities for admin privacy compliance."""
import re
from sqlalchemy.orm import Session

from app.models.admin import AuditLog
from app.models.user import User

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(\+?\d[\d\s().-]{7,}\d)")
_URL_RE = re.compile(r"https?://\S+|www\.\S+|linkedin\.com/\S+|github\.com/\S+", re.IGNORECASE)


def mask_email(email: str | None) -> str:
    if not email or "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if len(local) <= 1:
        return f"*@{domain}"
    return f"{local[0]}{'*' * min(4, len(local) - 1)}@{domain}"


def mask_name(name: str | None) -> str:
    if not name:
        return "User ***"
    parts = name.strip().split()
    return " ".join(f"{p[0]}***" if len(p) > 1 else "*" for p in parts)


def mask_resume_text(text: str) -> str:
    """Redact personal identifiers (first line name, email, phone, profile URLs) for default admin view."""
    if not text:
        return ""
    masked = _EMAIL_RE.sub("[EMAIL REDACTED]", text)
    masked = _PHONE_RE.sub("[PHONE REDACTED]", masked)
    masked = _URL_RE.sub("[LINK REDACTED]", masked)
    lines = masked.splitlines()
    if lines:
        first = lines[0].strip()
        if 2 <= len(first) <= 60 and not any(k in first.lower() for k in ("summary", "experience", "education", "skills")):
            lines[0] = "[NAME REDACTED]"
    return "\n".join(lines)


def record_audit_log(
    db: Session,
    *,
    actor: User | None,
    action: str,
    target_type: str,
    target_id: str,
    reason: str | None = None,
    metadata: dict | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor.id if actor else None,
        actor_email_masked=mask_email(actor.email) if actor else "system",
        actor_role=actor.role if actor else "system",
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        reason=reason,
        metadata_json=metadata or {},
        ip_address=ip_address,
    )
    db.add(entry)
    db.flush()
    return entry
