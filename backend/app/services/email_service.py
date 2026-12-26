"""Transactional email service (password reset, payment receipts, payment-failed notices)."""
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def send_email(to_email: str, subject: str, body_text: str) -> bool:
    """Send an email via configured SMTP, or log safely in dev/test when SMTP_HOST is unset."""
    settings = get_settings()
    if not settings.smtp_host:
        logger.info("DEV EMAIL [to=%s] subject=%r body=%s", to_email, subject, body_text)
        return True

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from
    msg["To"] = to_email
    msg.set_content(body_text)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_user and settings.smtp_password:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("Failed to send email to %s: %s", to_email, exc)
        return False


def send_password_reset_email(to_email: str, reset_token: str) -> bool:
    settings = get_settings()
    reset_link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={reset_token}"
    body = (
        "You requested a password reset for your ResumeFit account.\n\n"
        f"Reset link (valid for 30 minutes):\n{reset_link}\n\n"
        "If you did not request this, you can safely ignore this email."
    )
    return send_email(to_email, "ResumeFit — Password Reset", body)


def send_payment_receipt_email(to_email: str, plan_name: str, amount_label: str, invoice_number: str) -> bool:
    body = (
        f"Thank you for upgrading to {plan_name} (Test Mode — no real money charged).\n\n"
        f"Invoice: {invoice_number}\n"
        f"Amount: {amount_label}\n"
        "You can download your invoice PDF anytime from your ResumeFit Billing page."
    )
    return send_email(to_email, f"ResumeFit Receipt — {invoice_number}", body)


def send_payment_failed_email(to_email: str, plan_name: str) -> bool:
    body = (
        f"Your subscription payment for {plan_name} failed (Test Mode).\n\n"
        "Please visit your Billing page in ResumeFit to update your payment method."
    )
    return send_email(to_email, "ResumeFit — Payment Failed Notice", body)
