import base64
import csv
import io
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.cli import ensure_default_scoring_config
from app.core.errors import AppError
from app.core.security import new_reset_token, hash_token, utcnow
from app.db.session import get_db
from app.models.admin import AiCallLog, AuditLog, ScoringConfig
from app.models.analysis import ResumeAnalysis
from app.models.billing import Payment, Plan, Subscription
from app.models.resume import Photo, Resume
from app.models.user import PasswordResetToken, User
from app.schemas.admin import (
    AdminManualPaymentReviewIn,
    AdminSuspendIn,
    RevealContentIn,
    ReviewStatusIn,
    ScoringConfigIn,
    ScoringTestIn,
)
from app.services.ats_scoring_service import analyze_resume, compute_improvement_potential, score_verdict
from app.services.audit_service import mask_email, mask_name, mask_resume_text, record_audit_log
from app.services.email_service import send_password_reset_email, send_payment_receipt_email
from app.services.encryption_service import decrypt_bytes, decrypt_text
from app.services.entitlement_service import get_effective_plan_and_subscription
from app.services.payment import get_payment_provider

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("/dashboard")
def admin_dashboard(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    week_ago = utcnow() - timedelta(days=7)
    total_users = db.scalar(select(func.count(User.id))) or 0
    new_users_week = db.scalar(select(func.count(User.id)).where(User.created_at >= week_ago)) or 0
    total_analyses = db.scalar(select(func.count(ResumeAnalysis.id))) or 0
    avg_score = db.scalar(select(func.avg(ResumeAnalysis.ats_score))) or 0
    active_subs = (
        db.scalar(select(func.count(Subscription.id)).where(Subscription.status == "active")) or 0
    )
    revenue_cents = (
        db.scalar(
            select(func.coalesce(func.sum(Payment.amount_cents), 0)).where(
                Payment.status == "succeeded", Payment.currency == "USD"
            )
        )
        or 0
    )
    revenue_pkr_cents = (
        db.scalar(
            select(func.coalesce(func.sum(Payment.amount_cents), 0)).where(
                Payment.status == "succeeded", Payment.currency == "PKR"
            )
        )
        or 0
    )
    ai_total = db.scalar(select(func.count(AiCallLog.id))) or 0
    ai_success = (
        db.scalar(select(func.count(AiCallLog.id)).where(AiCallLog.status == "success")) or 0
    )
    ai_failed = db.scalar(select(func.count(AiCallLog.id)).where(AiCallLog.status == "failed")) or 0
    ai_hallucinations = (
        db.scalar(select(func.count(AiCallLog.id)).where(AiCallLog.flagged_hallucination.is_(True))) or 0
    )

    return {
        "total_users": total_users,
        "new_users_week": new_users_week,
        "total_analyses": total_analyses,
        "average_ats_score": round(float(avg_score), 1),
        "active_subscribers": active_subs,
        "test_revenue_usd": round(revenue_cents / 100, 2),
        "test_revenue_pkr": revenue_pkr_cents // 100,
        "ai_calls_total": ai_total,
        "ai_calls_success": ai_success,
        "ai_calls_failed": ai_failed,
        "ai_success_rate": round((ai_success / ai_total) * 100, 1) if ai_total else 100.0,
        "ai_hallucination_flags": ai_hallucinations,
    }


@router.get("/reviews")
def list_reviews(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    score_range: str | None = Query(None, pattern="^(weak|needs_improvement|strong)$"),
    source: str | None = Query(None, pattern="^(uploaded|built)$"),
    template: str | None = None,
    review_status: str | None = Query(None, pattern="^(unreviewed|reviewed|flagged)$"),
    search: str | None = None,
    sort: str = Query("newest", pattern="^(newest|oldest|score_asc|score_desc)$"),
    db: Session = Depends(get_db),
):
    """FR-42: Paginated masked resume/analysis review list."""
    stmt = select(ResumeAnalysis, User).join(User, ResumeAnalysis.user_id == User.id)
    count_stmt = select(func.count(ResumeAnalysis.id)).join(User, ResumeAnalysis.user_id == User.id)

    filters = []
    if score_range == "weak":
        filters.append(ResumeAnalysis.ats_score < 50)
    elif score_range == "needs_improvement":
        filters.append(ResumeAnalysis.ats_score.between(50, 79))
    elif score_range == "strong":
        filters.append(ResumeAnalysis.ats_score >= 80)

    if source:
        filters.append(ResumeAnalysis.source == source)
    if template:
        filters.append(ResumeAnalysis.template_used == template)
    if review_status:
        filters.append(ResumeAnalysis.review_status == review_status)
    if search and search.strip():
        q = f"%{search.strip()}%"
        filters.append(or_(ResumeAnalysis.job_title.ilike(q), User.email.ilike(q)))

    for f in filters:
        stmt = stmt.where(f)
        count_stmt = count_stmt.where(f)

    total = db.scalar(count_stmt) or 0
    if sort == "oldest":
        stmt = stmt.order_by(ResumeAnalysis.created_at.asc())
    elif sort == "score_asc":
        stmt = stmt.order_by(ResumeAnalysis.ats_score.asc())
    elif sort == "score_desc":
        stmt = stmt.order_by(ResumeAnalysis.ats_score.desc())
    else:
        stmt = stmt.order_by(ResumeAnalysis.created_at.desc())

    rows = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    items = []
    for analysis, owner in rows:
        items.append({
            "id": analysis.id,
            "user_masked": mask_email(owner.email),
            "user_name_masked": mask_name(owner.full_name),
            "job_title": analysis.job_title,
            "source": analysis.source,
            "template_used": analysis.template_used,
            "ats_score": analysis.ats_score,
            "keyword_score": analysis.keyword_score,
            "formatting_score": analysis.formatting_score,
            "completeness_score": analysis.completeness_score,
            "verdict": score_verdict(analysis.ats_score),
            "review_status": analysis.review_status,
            "created_at": analysis.created_at,
        })

    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/reviews/{analysis_id}")
def review_detail_quality_check(
    analysis_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """FR-43: Score quality check with masked content by default."""
    analysis = db.get(ResumeAnalysis, analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    owner = db.get(User, analysis.user_id)
    cfg = ensure_default_scoring_config(db)
    plain_resume = decrypt_text(analysis.resume_text)
    recomputed = analyze_resume(
        plain_resume,
        analysis.job_description,
        analysis.custom_keywords,
        keyword_weight=cfg.keyword_weight,
        formatting_weight=cfg.formatting_weight,
        completeness_weight=cfg.completeness_weight,
    )
    potential = compute_improvement_potential(
        recomputed,
        keyword_weight=cfg.keyword_weight,
        formatting_weight=cfg.formatting_weight,
        completeness_weight=cfg.completeness_weight,
    )
    return {
        "id": analysis.id,
        "user_masked": mask_email(owner.email if owner else None),
        "job_title": analysis.job_title,
        "source": analysis.source,
        "template_used": analysis.template_used,
        "stored_score": analysis.ats_score,
        "recomputed_score": recomputed["ats_score"],
        "is_consistent": analysis.ats_score == recomputed["ats_score"],
        "breakdown": {
            "keyword_score": recomputed["keyword_score"],
            "formatting_score": recomputed["formatting_score"],
            "completeness_score": recomputed["completeness_score"],
        },
        "deductions": recomputed["deductions"],
        "matched_skills": recomputed["matched_skills"],
        "missing_skills": recomputed["missing_skills"],
        "matched_keywords": recomputed["matched_keywords"],
        "missing_keywords": recomputed["missing_keywords"],
        "verdict": score_verdict(analysis.ats_score),
        "improvement_potential": potential,
        "review_status": analysis.review_status,
        "admin_note": analysis.admin_note,
        "masked_resume_text": mask_resume_text(plain_resume),
        "is_masked": True,
        "created_at": analysis.created_at,
    }


@router.post("/reviews/{analysis_id}/reveal")
def reveal_review_content(
    analysis_id: uuid.UUID,
    body: RevealContentIn,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Privacy rule C.3: Reveal unmasked resume text/photo only with a logged reason."""
    analysis = db.get(ResumeAnalysis, analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    plain_resume = decrypt_text(analysis.resume_text)
    photo_data_uri = None
    if analysis.resume_id:
        res = db.get(Resume, analysis.resume_id)
        if res and res.photo_id:
            photo = db.get(Photo, res.photo_id)
            if photo:
                b64 = base64.b64encode(decrypt_bytes(photo.encrypted_blob)).decode("ascii")
                photo_data_uri = f"data:{photo.mime_type};base64,{b64}"

    record_audit_log(
        db,
        actor=admin,
        action="reveal_resume_content",
        target_type="analysis",
        target_id=str(analysis.id),
        reason=body.reason.strip(),
        ip_address=_client_ip(request),
    )
    db.commit()
    return {
        "id": analysis.id,
        "unmasked_resume_text": plain_resume,
        "photo_data_uri": photo_data_uri,
        "is_masked": False,
    }


@router.patch("/reviews/{analysis_id}/status")
def update_review_status(
    analysis_id: uuid.UUID,
    body: ReviewStatusIn,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    analysis = db.get(ResumeAnalysis, analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    analysis.review_status = body.review_status
    analysis.admin_note = body.admin_note
    analysis.reviewed_by = admin.id
    analysis.reviewed_at = utcnow()
    record_audit_log(
        db,
        actor=admin,
        action=f"mark_review_{body.review_status}",
        target_type="analysis",
        target_id=str(analysis.id),
        reason=body.admin_note,
        ip_address=_client_ip(request),
    )
    db.commit()
    return {"id": analysis.id, "review_status": analysis.review_status, "admin_note": analysis.admin_note}


@router.get("/analytics")
def admin_analytics(db: Session = Depends(get_db)):
    """FR-44 & FR-49: Score distribution, template averages, top missing keywords/issues, trend, AI usage."""
    analyses = list(db.scalars(select(ResumeAnalysis).order_by(ResumeAnalysis.created_at.asc())))
    buckets = {"0-19": 0, "20-39": 0, "40-59": 0, "60-79": 0, "80-100": 0}
    template_scores: dict[str, list[int]] = {}
    missing_counter: Counter[str] = Counter()
    issue_counter: Counter[str] = Counter()
    trend_map: dict[str, list[int]] = {}

    for a in analyses:
        s = a.ats_score
        if s < 20:
            buckets["0-19"] += 1
        elif s < 40:
            buckets["20-39"] += 1
        elif s < 60:
            buckets["40-59"] += 1
        elif s < 80:
            buckets["60-79"] += 1
        else:
            buckets["80-100"] += 1

        tpl = a.template_used or a.source or "uploaded"
        template_scores.setdefault(tpl, []).append(s)

        for term in (a.missing_skills or []) + (a.missing_keywords or []):
            missing_counter[term] += 1
        for d in a.deductions or []:
            if d.get("category") == "formatting":
                issue_counter[d.get("reason", "Formatting issue")] += 1

        day = a.created_at.strftime("%Y-%m-%d")
        trend_map.setdefault(day, []).append(s)

    avg_by_template = [
        {"template": k, "average_score": round(sum(v) / len(v), 1), "count": len(v)}
        for k, v in template_scores.items()
    ]
    trend = [
        {"date": day, "average_score": round(sum(vals) / len(vals), 1), "count": len(vals)}
        for day, vals in sorted(trend_map.items())[-30:]
    ]

    ai_logs = list(db.scalars(select(AiCallLog).order_by(AiCallLog.created_at.desc()).limit(500)))
    ai_by_day: dict[str, dict] = {}
    for log in ai_logs:
        day = log.created_at.strftime("%Y-%m-%d")
        entry = ai_by_day.setdefault(day, {"date": day, "total": 0, "failures": 0, "retries": 0, "hallucinations": 0})
        entry["total"] += 1
        if log.status == "failed":
            entry["failures"] += 1
        entry["retries"] += log.retries
        if log.flagged_hallucination:
            entry["hallucinations"] += 1

    return {
        "histogram": [{"range": k, "count": v} for k, v in buckets.items()],
        "average_by_template": avg_by_template,
        "top_missing_keywords": [{"keyword": k, "count": c} for k, c in missing_counter.most_common(10)],
        "top_formatting_issues": [{"issue": k, "count": c} for k, c in issue_counter.most_common(10)],
        "score_trend": trend,
        "ai_monitor": {
            "total_calls": len(ai_logs),
            "failures": sum(1 for x in ai_logs if x.status == "failed"),
            "retries": sum(x.retries for x in ai_logs),
            "flagged_hallucinations": sum(1 for x in ai_logs if x.flagged_hallucination),
            "daily": list(sorted(ai_by_day.values(), key=lambda d: d["date"])),
        },
    }


@router.get("/scoring-config")
def get_scoring_config(db: Session = Depends(get_db)):
    cfg = ensure_default_scoring_config(db)
    db.commit()
    return {
        "keyword_weight": cfg.keyword_weight,
        "formatting_weight": cfg.formatting_weight,
        "completeness_weight": cfg.completeness_weight,
        "updated_at": cfg.updated_at,
    }


@router.put("/scoring-config")
def update_scoring_config(
    body: ScoringConfigIn,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    if not body.confirm:
        raise AppError(400, "CONFIRMATION_REQUIRED", "Explicit confirmation is required to update scoring weights.")
    total = round(body.keyword_weight + body.formatting_weight + body.completeness_weight, 4)
    if abs(total - 1.0) > 0.01:
        raise AppError(422, "INVALID_WEIGHTS", "Scoring weights must sum to 1.00.")

    cfg = ensure_default_scoring_config(db)
    cfg.keyword_weight = body.keyword_weight
    cfg.formatting_weight = body.formatting_weight
    cfg.completeness_weight = body.completeness_weight
    cfg.updated_by = admin.id
    record_audit_log(
        db,
        actor=admin,
        action="update_scoring_weights",
        target_type="scoring_config",
        target_id=str(cfg.id),
        metadata={
            "keyword_weight": body.keyword_weight,
            "formatting_weight": body.formatting_weight,
            "completeness_weight": body.completeness_weight,
        },
        ip_address=_client_ip(request),
    )
    db.commit()
    return {
        "keyword_weight": cfg.keyword_weight,
        "formatting_weight": cfg.formatting_weight,
        "completeness_weight": cfg.completeness_weight,
    }


@router.post("/scoring-config/test")
def test_scoring_weights(body: ScoringTestIn):
    return analyze_resume(
        body.resume_text,
        body.job_description,
        keyword_weight=body.keyword_weight,
        formatting_weight=body.formatting_weight,
        completeness_weight=body.completeness_weight,
    )


@router.get("/users")
def list_users(
    search: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(User)
    count_stmt = select(func.count(User.id))
    if search and search.strip():
        q = f"%{search.strip()}%"
        cond = or_(User.email.ilike(q), User.full_name.ilike(q))
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total = db.scalar(count_stmt) or 0
    users = list(db.scalars(stmt.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)))
    items = []
    for u in users:
        plan, _ = get_effective_plan_and_subscription(db, u.id)
        items.append({
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_suspended": u.is_suspended,
            "plan_code": plan.code,
            "plan_name": plan.name,
            "created_at": u.created_at,
        })
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.patch("/users/{user_id}/suspend")
def suspend_or_reactivate_user(
    user_id: uuid.UUID,
    body: AdminSuspendIn,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == admin.id:
        raise AppError(400, "CANNOT_SUSPEND_SELF", "Administrators cannot suspend themselves.")
    target.is_suspended = body.is_suspended
    record_audit_log(
        db,
        actor=admin,
        action="suspend_user" if body.is_suspended else "reactivate_user",
        target_type="user",
        target_id=str(target.id),
        reason=body.reason,
        ip_address=_client_ip(request),
    )
    db.commit()
    return {"id": target.id, "is_suspended": target.is_suspended}


@router.post("/users/{user_id}/force-password-reset")
def force_password_reset(
    user_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found.")
    raw = new_reset_token()
    db.add(PasswordResetToken(user_id=target.id, token_hash=hash_token(raw), expires_at=utcnow() + timedelta(minutes=30)))
    send_password_reset_email(target.email, raw)
    record_audit_log(
        db,
        actor=admin,
        action="force_password_reset",
        target_type="user",
        target_id=str(target.id),
        ip_address=_client_ip(request),
    )
    db.commit()
    return {"message": "Password reset link issued and sent to user."}


@router.delete("/users/{user_id}", status_code=204)
def admin_delete_user(
    user_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == admin.id:
        raise AppError(400, "CANNOT_DELETE_SELF", "Administrators cannot delete themselves via admin panel.")
    record_audit_log(
        db,
        actor=admin,
        action="admin_delete_user",
        target_type="user",
        target_id=str(target.id),
        reason="Deleted by administrator on user/support request",
        ip_address=_client_ip(request),
    )
    db.execute(delete(User).where(User.id == target.id))
    db.commit()
    return Response(status_code=204)


@router.get("/payments")
def admin_list_payments(
    status: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(Payment)
    count_stmt = select(func.count(Payment.id))
    if status:
        stmt = stmt.where(Payment.status == status)
        count_stmt = count_stmt.where(Payment.status == status)
    total = db.scalar(count_stmt) or 0
    rows = list(db.scalars(stmt.order_by(Payment.created_at.desc()).offset((page - 1) * page_size).limit(page_size)))
    items = []
    for p in rows:
        owner = db.get(User, p.user_id) if p.user_id else None
        plan = db.get(Plan, p.plan_id)
        items.append({
            "id": p.id,
            "user_masked": mask_email(owner.email) if owner else (p.anonymized_user_ref or "deleted"),
            "plan_name": plan.name if plan else "",
            "provider": p.provider,
            "amount_cents": p.amount_cents,
            "currency": p.currency,
            "status": p.status,
            "invoice_number": p.invoice_number,
            "has_proof": bool(p.proof_file_enc),
            "is_test_mode": p.is_test_mode,
            "created_at": p.created_at,
        })
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/payments/{payment_id}/proof")
def view_manual_payment_proof(
    payment_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    p = db.get(Payment, payment_id)
    if p is None or not p.proof_file_enc:
        raise HTTPException(status_code=404, detail="Payment proof not found.")
    record_audit_log(
        db,
        actor=admin,
        action="view_payment_proof",
        target_type="payment",
        target_id=str(p.id),
        ip_address=_client_ip(request),
    )
    db.commit()
    return Response(content=decrypt_bytes(p.proof_file_enc), media_type=p.proof_mime_type or "application/octet-stream")


@router.post("/payments/{payment_id}/approve-manual")
def approve_manual_payment(
    payment_id: uuid.UUID,
    body: AdminManualPaymentReviewIn,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    p = db.get(Payment, payment_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Payment not found.")
    if p.status != "pending":
        raise AppError(400, "INVALID_PAYMENT_STATE", "Only pending payments can be approved.")
    plan = db.get(Plan, p.plan_id)
    now = utcnow()
    days = 365 if plan and plan.interval == "year" else 30

    if p.user_id and plan:
        sub = Subscription(
            user_id=p.user_id,
            plan_id=plan.id,
            provider="manual",
            status="active",
            cancel_at_period_end=False,
            current_period_start=now,
            current_period_end=now + timedelta(days=days),
        )
        db.add(sub)
        db.flush()
        p.subscription_id = sub.id
        owner = db.get(User, p.user_id)
        if owner:
            send_payment_receipt_email(owner.email, plan.name, f"PKR {p.amount_cents // 100}", p.invoice_number)

    p.status = "succeeded"
    p.reviewed_by = admin.id
    p.review_note = body.note or p.review_note
    record_audit_log(
        db,
        actor=admin,
        action="approve_manual_payment",
        target_type="payment",
        target_id=str(p.id),
        reason=body.note,
        ip_address=_client_ip(request),
    )
    db.commit()
    return {"id": p.id, "status": p.status}


@router.post("/payments/{payment_id}/reject-manual")
def reject_manual_payment(
    payment_id: uuid.UUID,
    body: AdminManualPaymentReviewIn,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    p = db.get(Payment, payment_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Payment not found.")
    p.status = "rejected"
    p.reviewed_by = admin.id
    p.review_note = body.note
    record_audit_log(
        db,
        actor=admin,
        action="reject_manual_payment",
        target_type="payment",
        target_id=str(p.id),
        reason=body.note,
        ip_address=_client_ip(request),
    )
    db.commit()
    return {"id": p.id, "status": p.status}


@router.post("/payments/{payment_id}/refund")
def refund_test_payment(
    payment_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    p = db.get(Payment, payment_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Payment not found.")
    if p.status != "succeeded":
        raise AppError(400, "INVALID_PAYMENT_STATE", "Only succeeded payments can be refunded.")
    if p.provider in ("stripe", "local_sandbox") and p.provider_payment_id:
        try:
            get_payment_provider(p.provider).refund_payment(p.provider_payment_id, p.amount_cents)
        except Exception:
            pass
    p.status = "refunded"
    if p.subscription_id:
        sub = db.get(Subscription, p.subscription_id)
        if sub:
            sub.status = "canceled"
            sub.canceled_at = utcnow()
    record_audit_log(
        db,
        actor=admin,
        action="refund_test_payment",
        target_type="payment",
        target_id=str(p.id),
        ip_address=_client_ip(request),
    )
    db.commit()
    return {"id": p.id, "status": p.status}


@router.get("/audit-logs")
def list_audit_logs(
    action: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))
    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action.strip()}%"))
        count_stmt = count_stmt.where(AuditLog.action.ilike(f"%{action.strip()}%"))
    total = db.scalar(count_stmt) or 0
    rows = list(db.scalars(stmt.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)))
    return {
        "items": [
            {
                "id": r.id,
                "actor_email_masked": r.actor_email_masked,
                "actor_role": r.actor_role,
                "action": r.action,
                "target_type": r.target_type,
                "target_id": r.target_id,
                "reason": r.reason,
                "metadata_json": r.metadata_json,
                "ip_address": r.ip_address,
                "created_at": r.created_at,
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/audit-logs/export.csv")
def export_audit_logs_csv(db: Session = Depends(get_db)):
    rows = list(db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(5000)))
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "created_at", "actor_email_masked", "actor_role", "action", "target_type", "target_id", "reason", "ip_address"])
    for r in rows:
        writer.writerow([
            str(r.id),
            r.created_at.isoformat(),
            r.actor_email_masked or "",
            r.actor_role,
            r.action,
            r.target_type,
            r.target_id,
            r.reason or "",
            r.ip_address or "",
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="resumefit_audit_logs.csv"'},
    )
