"""Stripe Checkout (Test Mode) implementation of PaymentProvider."""
import stripe

from app.core.config import get_settings
from app.core.errors import AppError
from app.services.payment.base import CheckoutResult, PaymentProvider, RefundResult, VerifiedEvent


class StripePaymentProvider(PaymentProvider):
    name = "stripe"

    def _configure_client(self) -> str:
        settings = get_settings()
        key = (settings.stripe_secret_key or "").strip()
        if not key:
            raise AppError(
                503,
                "STRIPE_NOT_CONFIGURED",
                "Stripe test mode key is not configured. Use Local Sandbox or configure STRIPE_SECRET_KEY.",
            )
        if not key.startswith("sk_test_") and not key.startswith("rk_test_"):
            raise AppError(400, "TEST_MODE_ONLY", "Only Stripe test-mode keys (sk_test_*) are permitted.")
        stripe.api_key = key
        return key

    def create_checkout_session(
        self,
        *,
        user_id: str,
        user_email: str,
        plan_code: str,
        plan_name: str,
        amount_cents: int,
        currency: str,
        interval: str,
        success_url: str,
        cancel_url: str,
        idempotency_key: str,
        stripe_price_id: str | None = None,
    ) -> CheckoutResult:
        self._configure_client()
        line_item = (
            {"price": stripe_price_id, "quantity": 1}
            if stripe_price_id
            else {
                "price_data": {
                    "currency": currency.lower(),
                    "product_data": {"name": f"ResumeFit {plan_name} (Test Mode)"},
                    "unit_amount": amount_cents,
                    "recurring": {"interval": "year" if interval == "year" else "month"},
                },
                "quantity": 1,
            }
        )
        session = stripe.checkout.Session.create(
            mode="subscription",
            customer_email=user_email,
            line_items=[line_item],
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={"user_id": user_id, "plan_code": plan_code, "idempotency_key": idempotency_key},
            idempotency_key=idempotency_key,
        )
        return CheckoutResult(
            provider=self.name,
            checkout_url=session.url,
            provider_session_id=session.id,
        )

    def verify_webhook(self, payload: bytes, signature: str | None) -> VerifiedEvent:
        settings = get_settings()
        secret = (settings.stripe_webhook_secret or "").strip()
        if not secret:
            raise AppError(503, "STRIPE_WEBHOOK_NOT_CONFIGURED", "STRIPE_WEBHOOK_SECRET is not configured.")
        if not signature:
            raise AppError(400, "INVALID_SIGNATURE", "Missing Stripe-Signature header.")
        try:
            event = stripe.Webhook.construct_event(payload=payload, sig_header=signature, secret=secret)
        except Exception as exc:
            raise AppError(400, "INVALID_SIGNATURE", f"Webhook signature verification failed: {exc}") from exc

        return VerifiedEvent(
            event_id=event["id"],
            event_type=event["type"],
            provider=self.name,
            data=dict(event.get("data", {}).get("object", {})),
        )

    def refund_payment(self, provider_payment_id: str, amount_cents: int | None = None) -> RefundResult:
        self._configure_client()
        kwargs = {"payment_intent": provider_payment_id}
        if amount_cents is not None:
            kwargs["amount"] = amount_cents
        refund = stripe.Refund.create(**kwargs)
        return RefundResult(provider_refund_id=refund.id, status=refund.status or "succeeded")
