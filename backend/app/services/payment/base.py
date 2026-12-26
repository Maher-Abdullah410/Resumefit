"""Pluggable PaymentProvider interface for Stripe Test Mode and local Pakistan gateways."""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class CheckoutResult:
    provider: str
    checkout_url: str
    provider_session_id: str


@dataclass
class VerifiedEvent:
    event_id: str
    event_type: str
    provider: str
    data: dict


@dataclass
class RefundResult:
    provider_refund_id: str
    status: str


class PaymentProvider(ABC):
    name: str

    @abstractmethod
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
        raise NotImplementedError

    @abstractmethod
    def verify_webhook(self, payload: bytes, signature: str | None) -> VerifiedEvent:
        raise NotImplementedError

    @abstractmethod
    def refund_payment(self, provider_payment_id: str, amount_cents: int | None = None) -> RefundResult:
        raise NotImplementedError
