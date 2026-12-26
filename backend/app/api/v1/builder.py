import uuid
from io import BytesIO

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from PIL import Image as PilImage, ImageDraw
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.cli import ensure_default_scoring_config
from app.core.errors import AppError
from app.db.session import get_db
from app.models.analysis import JobDescription, ResumeAnalysis
from app.models.resume import Photo, Resume, ResumeSection
from app.models.user import User
from app.schemas.analysis import AnalysisOut
from app.schemas.builder import (
    BuilderAiAssistIn,
    BuilderAiAssistOut,
    ResumeBuilderCreate,
    ResumeBuilderOut,
    ResumeBuilderUpdate,
    ResumeSectionsPayload,
    SendToAnalyzerIn,
)
from app.services.ai_service import builder_ai_assist, generate_resume_suggestions
from app.services.ats_scoring_service import analyze_resume
from app.services.builder_service import render_builder_resume_text, validate_builder_content
from app.services.encryption_service import decrypt_bytes, encrypt_bytes, encrypt_text
from app.services.entitlement_service import (
    check_analysis_entitlement,
    check_rewrite_entitlement,
    check_saved_resume_entitlement,
    require_pro_feature,
)
from app.services.export_service import build_builder_pdf

router = APIRouter(prefix="/builder", tags=["builder"])

MAX_PHOTO_BYTES = 2 * 1024 * 1024  # 2 MB (Section 5.3)


def _sections_dict(sec: ResumeSection) -> dict:
    return {
        "personal_info": sec.personal_info or {},
        "summary": sec.summary or "",
        "education": sec.education or [],
        "projects": sec.projects or [],
        "experience": sec.experience or [],
        "skills": sec.skills or {},
        "optional_sections": sec.optional_sections or {},
    }


def _to_out(resume: Resume, sec: ResumeSection) -> dict:
    sec_dict = _sections_dict(sec)
    rendered = render_builder_resume_text(resume.title, sec_dict)
    return {
        "id": resume.id,
        "title": resume.title,
        "target_role": resume.target_role,
        "template": resume.template,
        "include_photo": resume.include_photo,
        "photo_id": resume.photo_id,
        "source": resume.source,
        "sections": sec_dict,
        "rendered_text": rendered,
        "warnings": validate_builder_content(sec_dict),
        "created_at": resume.created_at,
        "updated_at": resume.updated_at,
    }


def _get_owned_resume(db: Session, resume_id: uuid.UUID, user_id: uuid.UUID) -> tuple[Resume, ResumeSection]:
    resume = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user_id))
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found.")
    sec = db.scalar(select(ResumeSection).where(ResumeSection.resume_id == resume.id))
    if sec is None:
        sec = ResumeSection(resume_id=resume.id)
        db.add(sec)
        db.flush()
    return resume, sec


@router.get("/resumes", response_model=list[ResumeBuilderOut])
def list_resumes(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    resumes = list(
        db.scalars(select(Resume).where(Resume.user_id == current_user.id).order_by(Resume.updated_at.desc()))
    )
    out = []
    for r in resumes:
        sec = db.scalar(select(ResumeSection).where(ResumeSection.resume_id == r.id)) or ResumeSection(resume_id=r.id)
        out.append(_to_out(r, sec))
    return out


@router.post("/resumes", response_model=ResumeBuilderOut, status_code=201)
def create_resume(
    body: ResumeBuilderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    check_saved_resume_entitlement(db, current_user.id)
    if body.template != "ats_safe":
        require_pro_feature(db, current_user.id, "all_templates", "Classic and Modern templates")
    if body.include_photo:
        require_pro_feature(db, current_user.id, "photo_allowed", "Profile photo option")

    sec_dict = body.sections.model_dump()
    rendered = render_builder_resume_text(body.title, sec_dict)
    resume = Resume(
        user_id=current_user.id,
        title=body.title.strip(),
        target_role=body.target_role.strip(),
        template=body.template,
        include_photo=body.include_photo,
        source=body.source,
        encrypted_raw_text=encrypt_text(rendered),
    )
    db.add(resume)
    db.flush()
    sec = ResumeSection(resume_id=resume.id, **sec_dict)
    db.add(sec)
    db.commit()
    db.refresh(resume)
    db.refresh(sec)
    return _to_out(resume, sec)


@router.get("/resumes/{resume_id}", response_model=ResumeBuilderOut)
def get_resume(
    resume_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume, sec = _get_owned_resume(db, resume_id, current_user.id)
    return _to_out(resume, sec)


@router.put("/resumes/{resume_id}", response_model=ResumeBuilderOut)
def update_resume(
    resume_id: uuid.UUID,
    body: ResumeBuilderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume, sec = _get_owned_resume(db, resume_id, current_user.id)
    if body.template is not None and body.template != "ats_safe" and body.template != resume.template:
        require_pro_feature(db, current_user.id, "all_templates", "Classic and Modern templates")
    if body.include_photo is True and not resume.include_photo:
        require_pro_feature(db, current_user.id, "photo_allowed", "Profile photo option")

    if body.title is not None:
        resume.title = body.title.strip()
    if body.target_role is not None:
        resume.target_role = body.target_role.strip()
    if body.template is not None:
        resume.template = body.template
    if body.include_photo is not None:
        resume.include_photo = body.include_photo
    if body.sections is not None:
        sec_data = body.sections.model_dump()
        sec.personal_info = sec_data["personal_info"]
        sec.summary = sec_data["summary"]
        sec.education = sec_data["education"]
        sec.projects = sec_data["projects"]
        sec.experience = sec_data["experience"]
        sec.skills = sec_data["skills"]
        sec.optional_sections = sec_data["optional_sections"]

    rendered = render_builder_resume_text(resume.title, _sections_dict(sec))
    resume.encrypted_raw_text = encrypt_text(rendered)
    db.commit()
    db.refresh(resume)
    db.refresh(sec)
    return _to_out(resume, sec)


@router.post("/resumes/{resume_id}/duplicate", response_model=ResumeBuilderOut, status_code=201)
def duplicate_resume(
    resume_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    check_saved_resume_entitlement(db, current_user.id)
    src, src_sec = _get_owned_resume(db, resume_id, current_user.id)
    sec_dict = _sections_dict(src_sec)
    copy = Resume(
        user_id=current_user.id,
        title=f"{src.title} (Copy)"[:120],
        target_role=src.target_role,
        template=src.template,
        include_photo=False,
        source=src.source,
        encrypted_raw_text=src.encrypted_raw_text,
    )
    db.add(copy)
    db.flush()
    copy_sec = ResumeSection(resume_id=copy.id, **sec_dict)
    db.add(copy_sec)
    db.commit()
    db.refresh(copy)
    db.refresh(copy_sec)
    return _to_out(copy, copy_sec)


@router.delete("/resumes/{resume_id}", status_code=204)
def delete_resume(
    resume_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume, _ = _get_owned_resume(db, resume_id, current_user.id)
    photo_id = resume.photo_id
    db.delete(resume)
    db.flush()
    if photo_id:
        photo = db.get(Photo, photo_id)
        if photo and photo.user_id == current_user.id:
            db.delete(photo)
    db.commit()
    return Response(status_code=204)


@router.post("/resumes/{resume_id}/validate-rules")
def validate_rules(
    resume_id: uuid.UUID,
    body: ResumeSectionsPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned_resume(db, resume_id, current_user.id)
    return {"warnings": validate_builder_content(body.model_dump())}


def _process_and_validate_photo(raw: bytes, crop_shape: str) -> tuple[bytes, str]:
    if len(raw) > MAX_PHOTO_BYTES:
        raise AppError(413, "PHOTO_TOO_LARGE", "Profile photo must be 2 MB or smaller.")
    is_jpeg = raw.startswith(b"\xff\xd8\xff")
    is_png = raw.startswith(b"\x89PNG\r\n\x1a\n")
    if not (is_jpeg or is_png):
        raise AppError(400, "INVALID_PHOTO", "Only JPG and PNG images are allowed.")

    try:
        img = PilImage.open(BytesIO(raw)).convert("RGBA")
        # Center square crop & resize to 320x320
        side = min(img.width, img.height)
        left = (img.width - side) // 2
        top = (img.height - side) // 2
        img = img.crop((left, top, left + side, top + side)).resize((320, 320))
        if crop_shape == "circle":
            mask = PilImage.new("L", (320, 320), 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, 320, 320), fill=255)
            out_img = PilImage.new("RGBA", (320, 320), (255, 255, 255, 0))
            out_img.paste(img, (0, 0), mask)
            out_buf = BytesIO()
            out_img.save(out_buf, format="PNG")
            return out_buf.getvalue(), "image/png"
        out_buf = BytesIO()
        img.convert("RGB").save(out_buf, format="JPEG", quality=90)
        return out_buf.getvalue(), "image/jpeg"
    except Exception as exc:
        raise AppError(400, "INVALID_PHOTO", "Could not process image file.") from exc


@router.post("/resumes/{resume_id}/photo")
async def upload_photo(
    resume_id: uuid.UUID,
    file: UploadFile = File(...),
    crop_shape: str = Form("circle"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_pro_feature(db, current_user.id, "photo_allowed", "Profile photo upload")
    resume, _ = _get_owned_resume(db, resume_id, current_user.id)
    if crop_shape not in ("square", "circle"):
        crop_shape = "circle"

    raw = await file.read(MAX_PHOTO_BYTES + 1)
    processed_bytes, mime_type = _process_and_validate_photo(raw, crop_shape)

    if resume.photo_id:
        old = db.get(Photo, resume.photo_id)
        if old:
            db.delete(old)
            db.flush()

    photo = Photo(
        user_id=current_user.id,
        mime_type=mime_type,
        size_bytes=len(processed_bytes),
        crop_shape=crop_shape,
        encrypted_blob=encrypt_bytes(processed_bytes),
    )
    db.add(photo)
    db.flush()
    resume.photo_id = photo.id
    resume.include_photo = True
    db.commit()
    return {"photo_id": photo.id, "mime_type": mime_type, "crop_shape": crop_shape}


@router.get("/resumes/{resume_id}/photo")
def get_photo(
    resume_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume, _ = _get_owned_resume(db, resume_id, current_user.id)
    if not resume.photo_id:
        raise HTTPException(status_code=404, detail="No photo uploaded.")
    photo = db.get(Photo, resume.photo_id)
    if not photo or photo.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Photo not found.")
    return Response(content=decrypt_bytes(photo.encrypted_blob), media_type=photo.mime_type)


@router.delete("/resumes/{resume_id}/photo", status_code=204)
def delete_photo(
    resume_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume, _ = _get_owned_resume(db, resume_id, current_user.id)
    if resume.photo_id:
        photo = db.get(Photo, resume.photo_id)
        if photo and photo.user_id == current_user.id:
            db.delete(photo)
        resume.photo_id = None
    resume.include_photo = False
    db.commit()
    return Response(status_code=204)


@router.post("/resumes/{resume_id}/send-to-analyzer", response_model=AnalysisOut, status_code=201)
def send_to_analyzer(
    resume_id: uuid.UUID,
    body: SendToAnalyzerIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """FR-31: Score a built resume straight in the ATS Analyzer."""
    usage = check_analysis_entitlement(db, current_user.id)
    resume, sec = _get_owned_resume(db, resume_id, current_user.id)
    rendered = render_builder_resume_text(resume.title, _sections_dict(sec))
    if len(rendered) < 50:
        raise AppError(422, "RESUME_TOO_SHORT", "Add more content to your resume before analyzing.")

    scoring_cfg = ensure_default_scoring_config(db)
    custom_kw = list(dict.fromkeys(k.strip() for k in body.custom_keywords if k.strip()))
    result = analyze_resume(
        rendered,
        body.job_description,
        custom_kw,
        keyword_weight=scoring_cfg.keyword_weight,
        formatting_weight=scoring_cfg.formatting_weight,
        completeness_weight=scoring_cfg.completeness_weight,
    )

    jd_row = JobDescription(
        user_id=current_user.id,
        title=body.job_title.strip(),
        raw_text=body.job_description,
        extracted_skills=result["matched_skills"] + result["missing_skills"],
        extracted_keywords=result["matched_keywords"] + result["missing_keywords"],
        custom_keywords=custom_kw,
    )
    db.add(jd_row)
    db.flush()

    suggestions_error = None
    try:
        suggestions = generate_resume_suggestions(rendered, body.job_description)
    except AppError as exc:
        if not exc.code.startswith("GEMINI_"):
            raise
        suggestions = []
        suggestions_error = exc.message

    analysis = ResumeAnalysis(
        user_id=current_user.id,
        resume_id=resume.id,
        job_description_id=jd_row.id,
        source="built",
        template_used=resume.template,
        job_title=body.job_title.strip(),
        custom_keywords=custom_kw,
        resume_text=encrypt_text(rendered),
        job_description=body.job_description,
        ats_score=result["ats_score"],
        keyword_score=result["keyword_score"],
        formatting_score=result["formatting_score"],
        completeness_score=result["completeness_score"],
        deductions=result["deductions"],
        matched_skills=result["matched_skills"],
        missing_skills=result["missing_skills"],
        matched_keywords=result["matched_keywords"],
        missing_keywords=result["missing_keywords"],
        suggestions=suggestions,
        suggestions_error=suggestions_error,
    )
    db.add(analysis)
    usage.analyses_used += 1
    db.commit()
    db.refresh(analysis)
    return analysis


@router.get("/resumes/{resume_id}/pdf")
def export_builder_pdf(
    resume_id: uuid.UUID,
    mode: str = Query("ats_safe", pattern="^(ats_safe|designed)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """FR-32: Export ATS-Safe (Free+Pro, no photo) or Designed (Pro, optional photo) PDF."""
    if mode == "designed":
        require_pro_feature(db, current_user.id, "designed_pdf", "Designed PDF export")

    resume, sec = _get_owned_resume(db, resume_id, current_user.id)
    photo_bytes = None
    if mode == "designed" and resume.include_photo and resume.photo_id and resume.template in ("classic", "modern"):
        photo = db.get(Photo, resume.photo_id)
        if photo and photo.user_id == current_user.id:
            photo_bytes = decrypt_bytes(photo.encrypted_blob)

    pdf_bytes = build_builder_pdf(
        title=resume.title,
        template=resume.template,
        sections=_sections_dict(sec),
        mode=mode,
        photo_bytes=photo_bytes,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="ResumeFit-{mode}-{resume.id}.pdf"'},
    )


@router.post("/ai/assist", response_model=BuilderAiAssistOut)
def ai_assist(
    body: BuilderAiAssistIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """FR-29: Generate/improve summary, project bullets, or skill suggestions with no invented facts."""
    usage = check_rewrite_entitlement(db, current_user.id, 1)
    result = builder_ai_assist(
        body.mode, body.target_role, body.supplied_data, db=db, user_id=current_user.id
    )
    usage.ai_rewrites_used += 1
    db.commit()
    return result
