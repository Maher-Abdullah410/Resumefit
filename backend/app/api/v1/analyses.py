import logging
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.cli import ensure_default_scoring_config
from app.core.errors import AppError
from app.db.session import get_db
from app.models.analysis import GeneratedRewrite, JobDescription, ResumeAnalysis
from app.models.user import User
from app.schemas.analysis import (
    AnalysisCreate,
    AnalysisDetail,
    AnalysisOut,
    BatchRewriteRequest,
    CoverLetterOut,
    ExtractKeywordsIn,
    ExtractKeywordsOut,
    ResumeTextUpdateIn,
    RewriteDecisionIn,
    RewriteOut,
    RewriteRecordOut,
    RewriteRequest,
)
from app.services.ats_scoring_service import analyze_resume
from app.services.encryption_service import decrypt_text, encrypt_text
from app.services.entitlement_service import (
    check_analysis_entitlement,
    check_rewrite_entitlement,
    require_pro_feature,
)
from app.services.export_service import build_tailored_resume_pdf
from app.services.gemini import (
    generate_cover_letter,
    generate_resume_suggestions,
    rewrite_resume_bullets,
)
from app.services.keyword_service import extract_jd_terms
from app.services.pdf_service import MAX_PDF_BYTES, extract_text_from_pdf_bytes

router = APIRouter(prefix="/analyses", tags=["analyses"])
logger = logging.getLogger(__name__)


def _detail_payload(analysis: ResumeAnalysis, rewrites: list[GeneratedRewrite]) -> dict:
    return {
        "id": analysis.id,
        "job_title": analysis.job_title,
        "source": analysis.source,
        "template_used": analysis.template_used,
        "custom_keywords": analysis.custom_keywords,
        "ats_score": analysis.ats_score,
        "keyword_score": analysis.keyword_score,
        "formatting_score": analysis.formatting_score,
        "completeness_score": analysis.completeness_score,
        "deductions": analysis.deductions,
        "matched_skills": analysis.matched_skills,
        "missing_skills": analysis.missing_skills,
        "matched_keywords": analysis.matched_keywords,
        "missing_keywords": analysis.missing_keywords,
        "suggestions": analysis.suggestions,
        "suggestions_error": analysis.suggestions_error,
        "created_at": analysis.created_at,
        "resume_text": decrypt_text(analysis.resume_text),
        "job_description": analysis.job_description,
        "cover_letter_draft": analysis.cover_letter_draft,
        "rewrites": rewrites,
    }


@router.post("/extract")
async def extract_resume_text(
    file: UploadFile = File(...),
    _current_user: User = Depends(get_current_user),
):
    content = await file.read(MAX_PDF_BYTES + 1)
    return extract_text_from_pdf_bytes(content)


@router.post("/extract-keywords", response_model=ExtractKeywordsOut)
def extract_job_keywords(
    body: ExtractKeywordsIn,
    _current_user: User = Depends(get_current_user),
):
    """FR-11: Extract required skills and keywords from JD so user can edit before analyzing."""
    return extract_jd_terms(body.job_description)


@router.post("", response_model=AnalysisOut, status_code=201)
def create_analysis(
    body: AnalysisCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    usage = check_analysis_entitlement(db, current_user.id)
    scoring_cfg = ensure_default_scoring_config(db)

    custom_keywords = list(dict.fromkeys(kw.strip() for kw in body.custom_keywords if kw.strip()))
    result = analyze_resume(
        body.resume_text,
        body.job_description,
        custom_keywords,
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
        custom_keywords=custom_keywords,
    )
    db.add(jd_row)
    db.flush()

    suggestions_error = None
    try:
        suggestions = generate_resume_suggestions(body.resume_text, body.job_description)
    except AppError as exc:
        if not exc.code.startswith("GEMINI_"):
            raise
        logger.warning("Saving resume analysis without Gemini suggestions: %s", exc.code)
        suggestions = []
        suggestions_error = exc.message

    analysis = ResumeAnalysis(
        user_id=current_user.id,
        resume_id=body.resume_id,
        job_description_id=jd_row.id,
        source=body.source,
        template_used=body.template_used,
        job_title=body.job_title.strip(),
        custom_keywords=custom_keywords,
        resume_text=encrypt_text(body.resume_text),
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


@router.get("", response_model=list[AnalysisOut])
def list_analyses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list(
        db.scalars(
            select(ResumeAnalysis)
            .where(ResumeAnalysis.user_id == current_user.id)
            .order_by(ResumeAnalysis.created_at.desc())
        )
    )


@router.get("/{analysis_id}", response_model=AnalysisDetail)
def get_analysis(
    analysis_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analysis = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    rewrites = list(
        db.scalars(
            select(GeneratedRewrite)
            .where(GeneratedRewrite.analysis_id == analysis.id)
            .order_by(GeneratedRewrite.created_at.asc())
        )
    )
    return _detail_payload(analysis, rewrites)


@router.patch("/{analysis_id}/resume-text", response_model=AnalysisDetail)
def update_resume_text_and_rescore(
    analysis_id: uuid.UUID,
    body: ResumeTextUpdateIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """FR-15: Refresh deterministic ATS score immediately when the user edits resume text."""
    analysis = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    scoring_cfg = ensure_default_scoring_config(db)
    custom_kw = (
        list(dict.fromkeys(k.strip() for k in body.custom_keywords if k.strip()))
        if body.custom_keywords is not None
        else analysis.custom_keywords
    )
    result = analyze_resume(
        body.resume_text,
        analysis.job_description,
        custom_kw,
        keyword_weight=scoring_cfg.keyword_weight,
        formatting_weight=scoring_cfg.formatting_weight,
        completeness_weight=scoring_cfg.completeness_weight,
    )
    analysis.resume_text = encrypt_text(body.resume_text)
    analysis.custom_keywords = custom_kw
    analysis.ats_score = result["ats_score"]
    analysis.keyword_score = result["keyword_score"]
    analysis.formatting_score = result["formatting_score"]
    analysis.completeness_score = result["completeness_score"]
    analysis.deductions = result["deductions"]
    analysis.matched_skills = result["matched_skills"]
    analysis.missing_skills = result["missing_skills"]
    analysis.matched_keywords = result["matched_keywords"]
    analysis.missing_keywords = result["missing_keywords"]
    db.commit()
    db.refresh(analysis)

    rewrites = list(
        db.scalars(
            select(GeneratedRewrite)
            .where(GeneratedRewrite.analysis_id == analysis.id)
            .order_by(GeneratedRewrite.created_at.asc())
        )
    )
    return _detail_payload(analysis, rewrites)


@router.delete("/{analysis_id}", status_code=204)
def delete_analysis(
    analysis_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analysis = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    db.delete(analysis)
    db.commit()
    return Response(status_code=204)


@router.post("/{analysis_id}/rewrite", response_model=RewriteOut)
def rewrite_bullet(
    analysis_id: uuid.UUID,
    body: RewriteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analysis = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    usage = check_rewrite_entitlement(db, current_user.id, 1)
    plain_resume = decrypt_text(analysis.resume_text)
    items = rewrite_resume_bullets(
        [body.bullet], analysis.job_description, plain_resume, db=db, user_id=current_user.id
    )
    first = items[0]
    row = GeneratedRewrite(
        analysis_id=analysis.id,
        original_bullet=first["original_bullet"],
        rewritten_bullet=first["rewritten_bullet"],
        hallucination_flags=first["hallucination_flags"],
        status="pending",
    )
    db.add(row)
    usage.ai_rewrites_used += 1
    db.commit()
    return RewriteOut(
        suggestion=first["rewritten_bullet"],
        hallucination_flags=first["hallucination_flags"],
    )


@router.post("/{analysis_id}/rewrites", response_model=list[RewriteRecordOut], status_code=201)
def rewrite_bullets_batch(
    analysis_id: uuid.UUID,
    body: BatchRewriteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """FR-16..FR-19: Batch rewrite up to 10 selected bullets with no-invented-facts post-check."""
    analysis = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    usage = check_rewrite_entitlement(db, current_user.id, len(body.bullets))
    plain_resume = decrypt_text(analysis.resume_text)
    items = rewrite_resume_bullets(
        body.bullets, analysis.job_description, plain_resume, db=db, user_id=current_user.id
    )
    created: list[GeneratedRewrite] = []
    for item in items:
        row = GeneratedRewrite(
            analysis_id=analysis.id,
            original_bullet=item["original_bullet"],
            rewritten_bullet=item["rewritten_bullet"],
            hallucination_flags=item["hallucination_flags"],
            status="pending",
        )
        db.add(row)
        created.append(row)
    usage.ai_rewrites_used += len(created)
    db.commit()
    for row in created:
        db.refresh(row)
    return created


@router.patch("/{analysis_id}/rewrites/{rewrite_id}", response_model=RewriteRecordOut)
def decide_rewrite(
    analysis_id: uuid.UUID,
    rewrite_id: uuid.UUID,
    body: RewriteDecisionIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """FR-18: Accept, edit, or reject a rewrite suggestion."""
    analysis = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    row = db.scalar(
        select(GeneratedRewrite).where(
            GeneratedRewrite.id == rewrite_id,
            GeneratedRewrite.analysis_id == analysis.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Rewrite suggestion not found.")
    row.status = body.status
    if body.status == "edited" and body.edited_bullet is not None:
        row.edited_bullet = body.edited_bullet.strip()
    db.commit()
    db.refresh(row)
    return row


@router.post("/{analysis_id}/cover-letter", response_model=CoverLetterOut)
def create_cover_letter(
    analysis_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_pro_feature(db, current_user.id, "cover_letter", "Cover letter generation")
    analysis = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    plain_resume = decrypt_text(analysis.resume_text)
    letter = generate_cover_letter(
        plain_resume, analysis.job_description, db=db, user_id=current_user.id
    )
    analysis.cover_letter_draft = letter
    db.commit()
    return CoverLetterOut(cover_letter=letter)


@router.get("/{analysis_id}/pdf")
def export_tailored_pdf(
    analysis_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """FR-24: Export tailored resume with accepted/edited bullet rewrites as a PDF."""
    analysis = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    accepted = list(
        db.scalars(
            select(GeneratedRewrite).where(
                GeneratedRewrite.analysis_id == analysis.id,
                GeneratedRewrite.status.in_(("accepted", "edited")),
            )
        )
    )
    pdf_bytes = build_tailored_resume_pdf(
        analysis.job_title,
        decrypt_text(analysis.resume_text),
        [
            {
                "original_bullet": r.original_bullet,
                "rewritten_bullet": r.rewritten_bullet,
                "edited_bullet": r.edited_bullet,
            }
            for r in accepted
        ],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="ResumeFit-{analysis.id}.pdf"'},
    )
