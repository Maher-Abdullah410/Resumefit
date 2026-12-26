"""CLI commands for seeding initial plans, scoring weights, and the first admin account."""
import argparse
import re
import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password, utcnow
from app.db.session import get_sessionmaker
from app.models.admin import ScoringConfig
from app.models.billing import Plan
from app.models.user import User

DEFAULT_PLANS = [
    {
        "code": "free",
        "name": "Free Starter",
        "description": "Essential ATS checking and 1 ATS-Safe resume draft.",
        "price_usd_cents": 0,
        "price_pkr": 0,
        "interval": "none",
        "limits": {
            "analyses_per_month": 3,
            "saved_resumes": 1,
            "ai_rewrites_per_month": 5,
            "designed_pdf": False,
            "photo_allowed": False,
            "cover_letter": False,
            "all_templates": False,
        },
    },
    {
        "code": "pro_monthly",
        "name": "Pro Monthly",
        "description": "Unlimited ATS analyses, all resume templates, Designed PDFs, photos, and cover letters.",
        "price_usd_cents": 900,
        "price_pkr": 1500,
        "interval": "month",
        "limits": {
            "analyses_per_month": -1,
            "saved_resumes": -1,
            "ai_rewrites_per_month": 100,
            "designed_pdf": True,
            "photo_allowed": True,
            "cover_letter": True,
            "all_templates": True,
        },
    },
    {
        "code": "pro_yearly",
        "name": "Pro Yearly",
        "description": "Save 33% annually with full Pro access to all templates, AI tools, and exports.",
        "price_usd_cents": 7200,
        "price_pkr": 12000,
        "interval": "year",
        "limits": {
            "analyses_per_month": -1,
            "saved_resumes": -1,
            "ai_rewrites_per_month": 200,
            "designed_pdf": True,
            "photo_allowed": True,
            "cover_letter": True,
            "all_templates": True,
        },
    },
]


def ensure_default_plans(db: Session) -> list[Plan]:
    settings = get_settings()
    plans: list[Plan] = []
    for item in DEFAULT_PLANS:
        existing = db.scalar(select(Plan).where(Plan.code == item["code"]))
        if existing is None:
            stripe_price = None
            if item["code"] == "pro_monthly":
                stripe_price = settings.stripe_price_pro_monthly
            elif item["code"] == "pro_yearly":
                stripe_price = settings.stripe_price_pro_yearly
            plan = Plan(
                code=item["code"],
                name=item["name"],
                description=item["description"],
                price_usd_cents=item["price_usd_cents"],
                price_pkr=item["price_pkr"],
                interval=item["interval"],
                limits=item["limits"],
                stripe_price_id=stripe_price,
                is_active=True,
            )
            db.add(plan)
            plans.append(plan)
        else:
            plans.append(existing)
    db.flush()
    return plans


def ensure_default_scoring_config(db: Session) -> ScoringConfig:
    cfg = db.scalar(select(ScoringConfig).order_by(ScoringConfig.updated_at.desc()))
    if cfg is None:
        cfg = ScoringConfig(keyword_weight=0.50, formatting_weight=0.25, completeness_weight=0.25)
        db.add(cfg)
        db.flush()
    return cfg


def _validate_strong_admin_password(password: str) -> None:
    if (
        len(password) < 12
        or not re.search(r"[A-Z]", password)
        or not re.search(r"[a-z]", password)
        or not re.search(r"\d", password)
        or not re.search(r"[^A-Za-z0-9]", password)
    ):
        raise ValueError(
            "ADMIN_PASSWORD must be >= 12 chars with uppercase, lowercase, digit, and symbol."
        )


def seed_admin_from_env(db: Session) -> User | None:
    settings = get_settings()
    if not settings.admin_email or not settings.admin_password:
        return None
    email = settings.admin_email.strip().lower()
    _validate_strong_admin_password(settings.admin_password)
    existing = db.scalar(select(User).where(func.lower(User.email) == email))
    if existing:
        if existing.role != "admin":
            existing.role = "admin"
            db.flush()
        return existing
    admin = User(
        email=email,
        full_name="Platform Administrator",
        password_hash=hash_password(settings.admin_password),
        role="admin",
        consent_at=utcnow(),
    )
    db.add(admin)
    db.flush()
    return admin


def main() -> int:
    parser = argparse.ArgumentParser(description="ResumeFit management CLI")
    parser.add_argument("command", choices=["seed-defaults", "seed-admin"])
    args = parser.parse_args()

    with get_sessionmaker()() as db:
        ensure_default_plans(db)
        ensure_default_scoring_config(db)
        if args.command == "seed-admin":
            admin = seed_admin_from_env(db)
            if admin is None:
                print("Set ADMIN_EMAIL and ADMIN_PASSWORD environment variables first.", file=sys.stderr)
                return 1
            print(f"Seeded admin account: {admin.email}")
        elif args.command == "seed-defaults":
            seed_admin_from_env(db)
            print("Seeded default plans and scoring config.")
        db.commit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
