import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    code: str
    name: str
    description: str
    price_usd_cents: int
    price_pkr: int
    interval: str
    limits: dict


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    plan_code: str
    plan_name: str
    provider: str
    status: str
    cancel_at_period_end: bool
    current_period_start: datetime
    current_period_end: datetime


class UsageOut(BaseModel):
    period_ym: str
    analyses_used: int
    analyses_limit: int
    ai_rewrites_used: int
    ai_rewrites_limit: int
    saved_resumes_used: int
    saved_resumes_limit: int
    plan_code: str
    plan_name: str
    limits: dict


class CheckoutRequest(BaseModel):
    plan_code: Literal["pro_monthly", "pro_yearly"]
    provider: Literal["stripe", "local_sandbox"] = "stripe"
    currency: Literal["USD", "PKR"] = "USD"


class CheckoutResponse(BaseModel):
    provider: str
    checkout_url: str
    session_id: str
    test_mode_notice: str = "Test mode: no real money is charged."


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    plan_id: uuid.UUID
    provider: str
    amount_cents: int
    currency: str
    status: str
    invoice_number: str
    is_test_mode: bool
    created_at: datetime
