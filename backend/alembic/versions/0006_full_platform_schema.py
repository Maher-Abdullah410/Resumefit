"""Add Resume Builder, Payments, Admin, Audit, and Security tables and columns.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-14
"""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Users extensions (role, suspension, TOTP 2FA)
    op.add_column("users", sa.Column("role", sa.String(20), nullable=False, server_default="user"))
    op.add_column("users", sa.Column("is_suspended", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("users", sa.Column("totp_secret_enc", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("totp_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")))

    # 2. Password reset tokens
    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.CHAR(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])

    # 3. Photos & Resumes & Sections
    op.create_table(
        "photos",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mime_type", sa.String(64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("crop_shape", sa.String(16), nullable=False, server_default="circle"),
        sa.Column("encrypted_blob", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_photos_user_id", "photos", ["user_id"])

    op.create_table(
        "resumes",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False, server_default="Untitled Resume"),
        sa.Column("target_role", sa.String(120), nullable=False, server_default="Software Engineer"),
        sa.Column("template", sa.String(32), nullable=False, server_default="ats_safe"),
        sa.Column("include_photo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("photo_id", sa.Uuid(), sa.ForeignKey("photos.id", ondelete="SET NULL"), nullable=True),
        sa.Column("source", sa.String(20), nullable=False, server_default="builder"),
        sa.Column("encrypted_raw_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_resumes_user_updated", "resumes", ["user_id", "updated_at"])

    op.create_table(
        "resume_sections",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("resume_id", sa.Uuid(), sa.ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("personal_info", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("education", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("projects", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("experience", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("skills", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("optional_sections", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
    )

    # 4. Job descriptions & ResumeAnalyses extensions & GeneratedRewrites
    op.create_table(
        "job_descriptions",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False, server_default="Job Description"),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("extracted_skills", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("extracted_keywords", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("custom_keywords", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_job_descriptions_user_created", "job_descriptions", ["user_id", "created_at"])

    op.add_column("resume_analyses", sa.Column("resume_id", sa.Uuid(), sa.ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True))
    op.add_column("resume_analyses", sa.Column("job_description_id", sa.Uuid(), sa.ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True))
    op.add_column("resume_analyses", sa.Column("source", sa.String(20), nullable=False, server_default="uploaded"))
    op.add_column("resume_analyses", sa.Column("template_used", sa.String(32), nullable=True))
    op.add_column("resume_analyses", sa.Column("keyword_score", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("resume_analyses", sa.Column("formatting_score", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("resume_analyses", sa.Column("completeness_score", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("resume_analyses", sa.Column("deductions", sa.JSON(), nullable=False, server_default=sa.text("'[]'")))
    op.add_column("resume_analyses", sa.Column("cover_letter_draft", sa.Text(), nullable=True))
    op.add_column("resume_analyses", sa.Column("review_status", sa.String(20), nullable=False, server_default="unreviewed"))
    op.add_column("resume_analyses", sa.Column("admin_note", sa.Text(), nullable=True))
    op.add_column("resume_analyses", sa.Column("reviewed_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
    op.add_column("resume_analyses", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("idx_resume_analyses_score", "resume_analyses", ["ats_score"])
    op.create_index("idx_resume_analyses_review_status", "resume_analyses", ["review_status"])

    op.create_table(
        "generated_rewrites",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("analysis_id", sa.Uuid(), sa.ForeignKey("resume_analyses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("original_bullet", sa.Text(), nullable=False),
        sa.Column("rewritten_bullet", sa.Text(), nullable=False),
        sa.Column("edited_bullet", sa.Text(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("hallucination_flags", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_generated_rewrites_analysis_id", "generated_rewrites", ["analysis_id"])

    # 5. Billing: plans, subscriptions, payments, usage_counters, webhook_events
    op.create_table(
        "plans",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("description", sa.String(255), nullable=False, server_default=""),
        sa.Column("price_usd_cents", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("price_pkr", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("interval", sa.String(16), nullable=False, server_default="none"),
        sa.Column("limits", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("stripe_price_id", sa.String(120), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("plan_id", sa.Uuid(), sa.ForeignKey("plans.id"), nullable=False),
        sa.Column("provider", sa.String(32), nullable=False, server_default="stripe"),
        sa.Column("provider_subscription_id", sa.String(120), nullable=True),
        sa.Column("provider_customer_id", sa.String(120), nullable=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="active"),
        sa.Column("cancel_at_period_end", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("current_period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("current_period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("canceled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_subscriptions_user_status", "subscriptions", ["user_id", "status"])

    op.create_table(
        "payments",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("anonymized_user_ref", sa.String(64), nullable=True),
        sa.Column("subscription_id", sa.Uuid(), sa.ForeignKey("subscriptions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("plan_id", sa.Uuid(), sa.ForeignKey("plans.id"), nullable=False),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("provider_payment_id", sa.String(120), nullable=True),
        sa.Column("idempotency_key", sa.String(120), nullable=False, unique=True),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(8), nullable=False, server_default="USD"),
        sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column("proof_file_enc", sa.LargeBinary(), nullable=True),
        sa.Column("proof_mime_type", sa.String(64), nullable=True),
        sa.Column("invoice_number", sa.String(40), nullable=False, unique=True),
        sa.Column("is_test_mode", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("reviewed_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("review_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_payments_user_created", "payments", ["user_id", "created_at"])
    op.create_index("idx_payments_status", "payments", ["status"])

    op.create_table(
        "usage_counters",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("period_ym", sa.CHAR(7), nullable=False),
        sa.Column("analyses_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ai_rewrites_used", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("user_id", "period_ym", name="uq_usage_user_period"),
    )

    op.create_table(
        "webhook_events",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("event_id", sa.String(128), nullable=False, unique=True),
        sa.Column("event_type", sa.String(80), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("processed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # 6. Admin: audit_logs, scoring_configs, ai_call_logs
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("actor_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("actor_email_masked", sa.String(120), nullable=True),
        sa.Column("actor_role", sa.String(20), nullable=False, server_default="admin"),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("target_type", sa.String(40), nullable=False),
        sa.Column("target_id", sa.String(80), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("ip_address", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_audit_logs_created", "audit_logs", ["created_at"])
    op.create_index("idx_audit_logs_actor", "audit_logs", ["actor_id"])
    op.create_index("idx_audit_logs_action", "audit_logs", ["action"])

    op.create_table(
        "scoring_configs",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("keyword_weight", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("formatting_weight", sa.Float(), nullable=False, server_default="0.25"),
        sa.Column("completeness_weight", sa.Float(), nullable=False, server_default="0.25"),
        sa.Column("updated_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "ai_call_logs",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("operation", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("retries", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("flagged_hallucination", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("latency_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_ai_call_logs_created", "ai_call_logs", ["created_at"])


def downgrade() -> None:
    op.drop_index("idx_ai_call_logs_created", table_name="ai_call_logs")
    op.drop_table("ai_call_logs")
    op.drop_table("scoring_configs")
    op.drop_index("idx_audit_logs_action", table_name="audit_logs")
    op.drop_index("idx_audit_logs_actor", table_name="audit_logs")
    op.drop_index("idx_audit_logs_created", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_table("webhook_events")
    op.drop_table("usage_counters")
    op.drop_index("idx_payments_status", table_name="payments")
    op.drop_index("idx_payments_user_created", table_name="payments")
    op.drop_table("payments")
    op.drop_index("idx_subscriptions_user_status", table_name="subscriptions")
    op.drop_table("subscriptions")
    op.drop_table("plans")
    op.drop_index("idx_generated_rewrites_analysis_id", table_name="generated_rewrites")
    op.drop_table("generated_rewrites")
    op.drop_index("idx_resume_analyses_review_status", table_name="resume_analyses")
    op.drop_index("idx_resume_analyses_score", table_name="resume_analyses")
    op.drop_column("resume_analyses", "reviewed_at")
    op.drop_column("resume_analyses", "reviewed_by")
    op.drop_column("resume_analyses", "admin_note")
    op.drop_column("resume_analyses", "review_status")
    op.drop_column("resume_analyses", "cover_letter_draft")
    op.drop_column("resume_analyses", "deductions")
    op.drop_column("resume_analyses", "completeness_score")
    op.drop_column("resume_analyses", "formatting_score")
    op.drop_column("resume_analyses", "keyword_score")
    op.drop_column("resume_analyses", "template_used")
    op.drop_column("resume_analyses", "source")
    op.drop_column("resume_analyses", "job_description_id")
    op.drop_column("resume_analyses", "resume_id")
    op.drop_index("idx_job_descriptions_user_created", table_name="job_descriptions")
    op.drop_table("job_descriptions")
    op.drop_table("resume_sections")
    op.drop_index("idx_resumes_user_updated", table_name="resumes")
    op.drop_table("resumes")
    op.drop_index("idx_photos_user_id", table_name="photos")
    op.drop_table("photos")
    op.drop_index("idx_password_reset_tokens_user_id", table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")
    op.drop_column("users", "totp_enabled")
    op.drop_column("users", "totp_secret_enc")
    op.drop_column("users", "is_suspended")
    op.drop_column("users", "role")
