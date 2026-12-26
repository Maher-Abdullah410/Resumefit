"""Local Pakistan Gateway Sandbox (Safepay/Easypaisa/JazzCash test simulator)."""
import hashlib
import hmac
import json
import uuid
from urllib.parse import urlencode

from app.core.config import get_settings
from app.core.errors import AppError
from app.services.payment.base import CheckoutResult, PaymentProvider, RefundResult, VerifiedEvent


class LocalSandboxProvider(PaymentProvider):
    name = "local_sandbox"

    def _secret(self) -> bytes:
        return get_settings().local_gateway_secret.encode("utf-8")

    def sign_payload(self, payload: bytes) -> str:
        return hmac.new(self._secret(), payload, hashlib.sha256).hexdigest()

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
        settings = get_settings()
        session_id = f"sp_test_{uuid.uuid4().hex[:16]}"
        params = urlencode({
            "session_id": session_id,
            "plan": plan_code,
            "plan_name": plan_name,
            "amount": amount_cents,
            "currency": currency,
            "idempotency_key": idempotency_key,
            "success_url": success_url,
            "cancel_url": cancel_url,
        })
        base = settings.frontend_url.rstrip("/")
        return CheckoutResult(
            provider=self.name,
            checkout_url=f"{base}/checkout/local-sandbox?{params}",
            provider_session_id=session_id,
        )

    def verify_webhook(self, payload: bytes, signature: str | None) -> VerifiedEvent:
        if not signature:
            raise AppError(400, "INVALID_SIGNATURE", "Missing X-Local-Signature header.")
        expected = self.sign_payload(payload)
        if not hmac.compare_digest(expected, signature.strip()):
            raise AppError(400, "INVALID_SIGNATURE", "Local gateway webhook signature mismatch.")
        try:
            body = json.loads(payload.decode("utf-8"))
        except Exception as exc:
            raise AppError(400, "INVALID_PAYLOAD", "Malformed webhook JSON.") from exc
        event_id = str(body.get("event_id") or "").strip()
        event_type = str(body.get("event_type") or "").strip()
        if not event_id or not event_type:
            raise AppError(400, "INVALID_PAYLOAD", "Missing event_id or event_type.")
        return VerifiedEvent(
            event_id=event_id,
            event_type=event_type,
            provider=self.name,
            data=dict(body.get("data") or {}),
        )

    def refund_payment(self, provider_payment_id: str, amount_cents: int | None = None) -> RefundResult:
        return RefundResult(
            provider_refund_id=f"re_local_{uuid.uuid4().hex[:12]}",
            status="succeeded",
        )
