import hashlib
import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.cli import ensure_default_plans
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import utcnow
from app.db.session import get_db
from app.models.billing import Payment, Plan, Subscription, WebhookEvent
from app.models.resume import Resume
from app.models.user import User
from app.schemas.billing import CheckoutRequest, CheckoutResponse, PaymentOut, PlanOut, UsageOut
from app.services.email_service import send_payment_failed_email, send_payment_receipt_email
from app.services.encryption_service import encrypt_bytes
from app.services.entitlement_service import get_effective_plan_and_subscription, get_or_create_usage
from app.services.export_service import build_invoice_pdf
from app.services.payment import get_payment_provider

router = APIRouter(tags=["billing"])
MAX_PROOF_BYTES = 5 * 1024 * 1024


def _invoice_number() -> str:
    return f"INV-{utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"


@router.get("/billing/plans", response_model=list[PlanOut])
def list_plans(db: Session = Depends(get_db)):
    ensure_default_plans(db)
    db.commit()
    return list(db.scalars(select(Plan).where(Plan.is_active.is_(True)).order_by(Plan.price_usd_cents.asc())))


@router.get("/billing/usage", response_model=UsageOut)
def get_my_usage(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    plan, _ = get_effective_plan_and_subscription(db, current_user.id)
    counter = get_or_create_usage(db, current_user.id)
    saved_count = db.scalar(select(func.count(Resume.id)).where(Resume.user_id == current_user.id)) or 0
    db.commit()
    return UsageOut(
        period_ym=counter.period_ym,
        analyses_used=counter.analyses_used,
        analyses_limit=int(plan.limits.get("analyses_per_month", 3)),
        ai_rewrites_used=counter.ai_rewrites_used,
        ai_rewrites_limit=int(plan.limits.get("ai_rewrites_per_month", 5)),
        saved_resumes_used=saved_count,
        saved_resumes_limit=int(plan.limits.get("saved_resumes", 1)),
        plan_code=plan.code,
        plan_name=plan.name,
        limits=plan.limits,
    )


@router.get("/billing/subscription")
def get_my_subscription(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    plan, sub = get_effective_plan_and_subscription(db, current_user.id)
    db.commit()
    return {
        "plan_code": plan.code,
        "plan_name": plan.name,
        "limits": plan.limits,
        "subscription": (
            {
                "id": sub.id,
                "provider": sub.provider,
                "status": sub.status,
                "cancel_at_period_end": sub.cancel_at_period_end,
                "current_period_start": sub.current_period_start,
                "current_period_end": sub.current_period_end,
            }
            if sub
            else None
        ),
        "test_mode_notice": "Test mode: no real money is charged.",
    }


@router.get("/billing/payments", response_model=list[PaymentOut])
def list_my_payments(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return list(
        db.scalars(
            select(Payment).where(Payment.user_id == current_user.id).order_by(Payment.created_at.desc())
        )
    )


@router.post("/billing/checkout", response_model=CheckoutResponse)
def create_checkout(
    body: CheckoutRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_default_plans(db)
    plan = db.scalar(select(Plan).where(Plan.code == body.plan_code, Plan.is_active.is_(True)))
    if plan is None:
        raise AppError(404, "PLAN_NOT_FOUND", "Selected plan was not found.")

    provider = get_payment_provider(body.provider)
    settings = get_settings()
    base = settings.frontend_url.rstrip("/")
    idem_key = f"chk_{current_user.id}_{uuid.uuid4().hex[:12]}"
    amount = plan.price_pkr * 100 if body.currency == "PKR" else plan.price_usd_cents

    session = provider.create_checkout_session(
        user_id=str(current_user.id),
        user_email=current_user.email,
        plan_code=plan.code,
        plan_name=plan.name,
        amount_cents=amount,
        currency=body.currency,
        interval=plan.interval,
        success_url=f"{base}/checkout/success?session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{base}/checkout/cancel",
        idempotency_key=idem_key,
        stripe_price_id=plan.stripe_price_id,
    )

    payment = Payment(
        user_id=current_user.id,
        anonymized_user_ref=hashlib.sha256(str(current_user.id).encode()).hexdigest()[:24],
        plan_id=plan.id,
        provider=provider.name,
        provider_payment_id=session.provider_session_id,
        idempotency_key=idem_key,
        amount_cents=amount,
        currency=body.currency,
        status="pending",
        invoice_number=_invoice_number(),
        is_test_mode=True,
    )
    db.add(payment)
    db.commit()

    return CheckoutResponse(
        provider=provider.name,
        checkout_url=session.checkout_url,
        session_id=session.provider_session_id,
    )


@router.post("/billing/manual-payment", response_model=PaymentOut, status_code=201)
async def submit_manual_payment(
    plan_code: str = Form(...),
    reference_note: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submit a Bank Transfer / Easypaisa screenshot for manual admin approval."""
    ensure_default_plans(db)
    plan = db.scalar(select(Plan).where(Plan.code == plan_code, Plan.is_active.is_(True)))
    if plan is None or plan.code == "free":
        raise AppError(400, "INVALID_PLAN", "Choose a paid Pro plan for manual transfer.")

    raw = await file.read(MAX_PROOF_BYTES + 1)
    if len(raw) > MAX_PROOF_BYTES:
        raise AppError(413, "FILE_TOO_LARGE", "Proof file must be 5 MB or smaller.")
    if raw.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif raw.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif raw.startswith(b"%PDF-"):
        mime = "application/pdf"
    else:
        raise AppError(400, "INVALID_PROOF_FILE", "Upload a JPG, PNG, or PDF transfer screenshot.")

    payment = Payment(
        user_id=current_user.id,
        anonymized_user_ref=hashlib.sha256(str(current_user.id).encode()).hexdigest()[:24],
        plan_id=plan.id,
        provider="manual",
        provider_payment_id=f"manual_{uuid.uuid4().hex[:12]}",
        idempotency_key=f"man_{current_user.id}_{uuid.uuid4().hex[:12]}",
        amount_cents=plan.price_pkr * 100,
        currency="PKR",
        status="pending",
        proof_file_enc=encrypt_bytes(raw),
        proof_mime_type=mime,
        invoice_number=_invoice_number(),
        is_test_mode=True,
        review_note=reference_note[:500] if reference_note else None,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


@router.post("/billing/cancel")
def cancel_subscription(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """FR-36: Cancel anytime; access continues until current_period_end."""
    sub = db.scalar(
        select(Subscription)
        .where(Subscription.user_id == current_user.id, Subscription.status == "active")
        .order_by(Subscription.updated_at.desc())
    )
    if sub is None:
        raise AppError(404, "NO_ACTIVE_SUBSCRIPTION", "No active subscription found to cancel.")
    sub.status = "canceled"
    sub.cancel_at_period_end = True
    sub.canceled_at = utcnow()
    db.commit()
    return {
        "status": sub.status,
        "cancel_at_period_end": sub.cancel_at_period_end,
        "current_period_end": sub.current_period_end,
        "message": "Your subscription is canceled. Pro access remains active until the end of your current billing period.",
    }


@router.get("/billing/payments/{payment_id}/invoice.pdf")
def download_invoice(
    payment_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payment = db.scalar(
        select(Payment).where(Payment.id == payment_id, Payment.user_id == current_user.id)
    )
    if payment is None:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    plan = db.get(Plan, payment.plan_id)
    amount_label = (
        f"PKR {payment.amount_cents // 100}"
        if payment.currency == "PKR"
        else f"${payment.amount_cents / 100:.2f} {payment.currency}"
    )
    pdf_bytes = build_invoice_pdf(
        invoice_number=payment.invoice_number,
        plan_name=plan.name if plan else "ResumeFit Pro",
        amount_label=amount_label,
        provider=payment.provider,
        status=payment.status,
        created_at_str=payment.created_at.strftime("%Y-%m-%d %H:%M UTC"),
        user_email=current_user.email,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{payment.invoice_number}.pdf"'},
    )


def _process_verified_webhook(db: Session, event_id: str, event_type: str, provider: str, data: dict) -> dict:
    # Idempotency guard (FR-35)
    existing = db.scalar(select(WebhookEvent).where(WebhookEvent.event_id == event_id))
    if existing is not None:
        return {"received": True, "duplicate": True}

    db.add(WebhookEvent(provider=provider, event_id=event_id, event_type=event_type, payload=data))

    metadata = data.get("metadata") or {}
    idem_key = metadata.get("idempotency_key") or data.get("idempotency_key")
    session_id = data.get("id") or data.get("session_id")

    payment = None
    if idem_key:
        payment = db.scalar(select(Payment).where(Payment.idempotency_key == idem_key))
    if payment is None and session_id:
        payment = db.scalar(select(Payment).where(Payment.provider_payment_id == session_id))

    if event_type in ("checkout.session.completed", "invoice.payment_succeeded", "payment.succeeded"):
        user_id_raw = metadata.get("user_id") or (str(payment.user_id) if payment and payment.user_id else None)
        plan_code = metadata.get("plan_code")
        plan = db.scalar(select(Plan).where(Plan.code == plan_code)) if plan_code else (
            db.get(Plan, payment.plan_id) if payment else None
        )
        if user_id_raw and plan:
            uid = uuid.UUID(str(user_id_raw))
            now = utcnow()
            days = 365 if plan.interval == "year" else 30
            sub = db.scalar(
                select(Subscription)
                .where(Subscription.user_id == uid, Subscription.status.in_(("active", "past_due", "canceled")))
                .order_by(Subscription.updated_at.desc())
            )
            if sub is None:
                sub = Subscription(
                    user_id=uid,
                    plan_id=plan.id,
                    provider=provider,
                    provider_subscription_id=str(data.get("subscription") or session_id or ""),
                    provider_customer_id=str(data.get("customer") or ""),
                    status="active",
                    cancel_at_period_end=False,
                    current_period_start=now,
                    current_period_end=now + timedelta(days=days),
                )
                db.add(sub)
                db.flush()
            else:
                sub.plan_id = plan.id
                sub.provider = provider
                sub.status = "active"
                sub.cancel_at_period_end = False
                sub.current_period_start = now
                sub.current_period_end = now + timedelta(days=days)

            if payment is not None:
                payment.status = "succeeded"
                payment.subscription_id = sub.id
                if data.get("payment_intent"):
                    payment.provider_payment_id = str(data["payment_intent"])

            user = db.get(User, uid)
            if user:
                amount_label = (
                    f"PKR {plan.price_pkr}" if payment and payment.currency == "PKR"
                    else f"${plan.price_usd_cents / 100:.2f}"
                )
                send_payment_receipt_email(
                    user.email,
                    plan.name,
                    amount_label,
                    payment.invoice_number if payment else _invoice_number(),
                )

    elif event_type in ("invoice.payment_failed", "payment.failed"):
        if payment is not None:
            payment.status = "failed"
            if payment.subscription_id:
                sub = db.get(Subscription, payment.subscription_id)
                if sub:
                    sub.status = "past_due"
            if payment.user_id:
                user = db.get(User, payment.user_id)
                plan = db.get(Plan, payment.plan_id)
                if user and plan:
                    send_payment_failed_email(user.email, plan.name)

    elif event_type in ("customer.subscription.deleted", "subscription.canceled"):
        sub_id = str(data.get("id") or "")
        if sub_id:
            sub = db.scalar(select(Subscription).where(Subscription.provider_subscription_id == sub_id))
            if sub:
                sub.status = "canceled"
                sub.canceled_at = utcnow()

    db.commit()
    return {"received": True, "duplicate": False}


@router.post("/webhooks/stripe")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    sig = request.headers.get("stripe-signature")
    event = get_payment_provider("stripe").verify_webhook(payload, sig)
    return _process_verified_webhook(db, event.event_id, event.event_type, event.provider, event.data)


@router.post("/webhooks/local")
async def local_sandbox_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    sig = request.headers.get("x-local-signature")
    event = get_payment_provider("local_sandbox").verify_webhook(payload, sig)
    return _process_verified_webhook(db, event.event_id, event.event_type, event.provider, event.data)
