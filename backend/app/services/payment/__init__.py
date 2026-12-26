from app.core.errors import AppError
from app.services.payment.base import PaymentProvider
from app.services.payment.local_sandbox import LocalSandboxProvider
from app.services.payment.stripe_provider import StripePaymentProvider


def get_payment_provider(name: str) -> PaymentProvider:
    key = (name or "").strip().lower()
    if key == "stripe":
        return StripePaymentProvider()
    if key == "local_sandbox":
        return LocalSandboxProvider()
    raise AppError(400, "UNSUPPORTED_PROVIDER", f"Unsupported payment provider: {name}")
