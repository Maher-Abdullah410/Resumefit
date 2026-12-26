"""Server-side plan resolution, monthly usage counters, and fast entitlement guards (NFR-28 <= 50 ms)."""
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cli import ensure_default_plans
from app.core.errors import AppError
from app.core.security import as_utc, utcnow
from app.models.billing import Plan, Subscription, UsageCounter
from app.models.resume import Resume


def current_period_ym() -> str:
    return utcnow().strftime("%Y-%m")


def get_effective_plan_and_subscription(db: Session, user_id: uuid.UUID) -> tuple[Plan, Subscription | None]:
    """Return user's active (or canceled-within-period) plan; defaults to Free plan."""
    ensure_default_plans(db)
    now = utcnow()
    sub = db.scalar(
        select(Subscription)
        .where(
            Subscription.user_id == user_id,
            Subscription.status.in_(("active", "canceled", "past_due")),
        )
        .order_by(Subscription.updated_at.desc())
    )
    if sub is not None:
        if sub.status in ("active", "canceled") and as_utc(sub.current_period_end) > now:
            plan = db.get(Plan, sub.plan_id)
            if plan:
                return plan, sub
        elif sub.status == "canceled" and as_utc(sub.current_period_end) <= now:
            sub.status = "expired"
            db.flush()

    free_plan = db.scalar(select(Plan).where(Plan.code == "free"))
    return free_plan, sub


def get_or_create_usage(db: Session, user_id: uuid.UUID) -> UsageCounter:
    ym = current_period_ym()
    counter = db.scalar(
        select(UsageCounter).where(UsageCounter.user_id == user_id, UsageCounter.period_ym == ym)
    )
    if counter is None:
        counter = UsageCounter(user_id=user_id, period_ym=ym, analyses_used=0, ai_rewrites_used=0)
        db.add(counter)
        db.flush()
    return counter


def check_analysis_entitlement(db: Session, user_id: uuid.UUID) -> UsageCounter:
    plan, _ = get_effective_plan_and_subscription(db, user_id)
    counter = get_or_create_usage(db, user_id)
    limit = int(plan.limits.get("analyses_per_month", 3))
    if limit != -1 and counter.analyses_used >= limit:
        raise AppError(
            402,
            "PLAN_LIMIT_REACHED",
            f"Monthly limit of {limit} ATS analyses reached on the {plan.name} plan. Upgrade to Pro for unlimited analyses.",
        )
    return counter


def check_rewrite_entitlement(db: Session, user_id: uuid.UUID, requested_count: int) -> UsageCounter:
    plan, _ = get_effective_plan_and_subscription(db, user_id)
    counter = get_or_create_usage(db, user_id)
    limit = int(plan.limits.get("ai_rewrites_per_month", 5))
    if limit != -1 and (counter.ai_rewrites_used + requested_count) > limit:
        raise AppError(
            402,
            "PLAN_LIMIT_REACHED",
            f"Monthly limit of {limit} AI bullet rewrites reached on the {plan.name} plan. Upgrade to Pro to continue.",
        )
    return counter


def check_saved_resume_entitlement(db: Session, user_id: uuid.UUID) -> None:
    plan, _ = get_effective_plan_and_subscription(db, user_id)
    limit = int(plan.limits.get("saved_resumes", 1))
    if limit != -1:
        count = db.scalar(select(func.count(Resume.id)).where(Resume.user_id == user_id)) or 0
        if count >= limit:
            raise AppError(
                402,
                "PLAN_LIMIT_REACHED",
                f"Saved resume limit ({limit}) reached on the {plan.name} plan. Upgrade to Pro for unlimited resumes.",
            )


def require_pro_feature(db: Session, user_id: uuid.UUID, feature_key: str, feature_label: str) -> None:
    plan, _ = get_effective_plan_and_subscription(db, user_id)
    if not bool(plan.limits.get(feature_key, False)):
        raise AppError(
            402,
            "PRO_FEATURE_REQUIRED",
            f"{feature_label} is available on the Pro plan. Upgrade to unlock it.",
        )
