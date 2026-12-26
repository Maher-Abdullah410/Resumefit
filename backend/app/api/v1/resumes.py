import re
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.resume import Resume, ResumeSection
from app.models.user import User
from app.schemas.builder import ImportPdfTextIn
from app.services.builder_service import render_builder_resume_text, validate_builder_content
from app.services.encryption_service import encrypt_text
from app.services.entitlement_service import check_saved_resume_entitlement
from app.services.pdf_service import MAX_PDF_BYTES, extract_text_from_pdf_bytes

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/extract-pdf")
async def extract_pdf(
    file: UploadFile = File(...),
    _current_user: User = Depends(get_current_user),
):
    content = await file.read(MAX_PDF_BYTES + 1)
    return extract_text_from_pdf_bytes(content)


def _parse_sections_from_text(text: str) -> dict:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone_match = re.search(r"(\+?\d[\d\s().-]{7,}\d)", text)
    github_match = re.search(r"(https?://(?:www\.)?github\.com/\S+|github\.com/\S+)", text, re.IGNORECASE)
    linkedin_match = re.search(r"(https?://(?:www\.)?linkedin\.com/\S+|linkedin\.com/\S+)", text, re.IGNORECASE)

    bullets = [ln.lstrip("-*• ").strip() for ln in lines if ln.startswith(("-", "*", "•"))][:6]
    return {
        "personal_info": {
            "full_name": lines[0][:80] if lines else "",
            "email": email_match.group(0) if email_match else "",
            "phone": phone_match.group(0) if phone_match else "",
            "city": "",
            "github": github_match.group(0) if github_match else "",
            "linkedin": linkedin_match.group(0) if linkedin_match else "",
            "portfolio": "",
        },
        "summary": " ".join(lines[1:4])[:500] if len(lines) > 1 else "",
        "education": [],
        "projects": [{"name": "Imported Project", "tech_stack": "", "link": "", "bullets": bullets}] if bullets else [],
        "experience": [],
        "skills": {"languages": [], "frameworks": [], "databases": [], "tools": []},
        "optional_sections": {"certifications": [], "achievements": [], "extracurriculars": [], "references_enabled": False, "references": []},
    }


@router.post("/import-to-builder", status_code=201)
def import_pdf_to_builder(
    body: ImportPdfTextIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    check_saved_resume_entitlement(db, current_user.id)
    parsed = _parse_sections_from_text(body.extracted_text)
    rendered = render_builder_resume_text(body.title, parsed) or body.extracted_text

    resume = Resume(
        user_id=current_user.id,
        title=body.title.strip(),
        target_role=body.target_role.strip(),
        template="ats_safe",
        include_photo=False,
        source="uploaded",
        encrypted_raw_text=encrypt_text(rendered),
    )
    db.add(resume)
    db.flush()
    sec = ResumeSection(resume_id=resume.id, **parsed)
    db.add(sec)
    db.commit()
    db.refresh(resume)

    return {
        "id": resume.id,
        "title": resume.title,
        "target_role": resume.target_role,
        "template": resume.template,
        "include_photo": resume.include_photo,
        "photo_id": resume.photo_id,
        "source": resume.source,
        "sections": parsed,
        "rendered_text": rendered,
        "warnings": validate_builder_content(parsed),
        "created_at": resume.created_at,
        "updated_at": resume.updated_at,
    }
