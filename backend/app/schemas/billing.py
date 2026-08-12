import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class PlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    monthly_price_cents: int
    included_video_count: int | None
    included_voice_minutes: int | None
    included_avatar_count: int | None
    max_resolution: str
    watermark_enabled: bool
    rate_limit_rps: int
    stripe_price_id: str | None
    created_at: datetime


class CreditTransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    type: str
    amount: int
    balance_after: int
    source: str
    resource_type: str | None
    resource_id: uuid.UUID | None
    stripe_payment_intent_id: str | None
    metadata_json: dict | None
    created_at: datetime


class BillingSummary(BaseModel):
    plan: str
    subscription_status: str
    credits_balance: int
    stripe_customer_id: str | None
    stripe_subscription_id: str | None
    trial_started_at: datetime | None
    trial_ends_at: datetime | None
    trial_used_at: datetime | None
    current_plan: PlanRead | None
    monthly_credit_allowance: int
    trial_eligible: bool
    trial_days: int
    credit_transactions: list[CreditTransactionRead]


class CheckoutSessionRequest(BaseModel):
    plan_code: str
    success_url: str | None = None
    cancel_url: str | None = None


class CreditCheckoutRequest(BaseModel):
    pack_code: str


class CheckoutSessionResponse(BaseModel):
    checkout_url: str


class CustomerPortalResponse(BaseModel):
    portal_url: str


class BillingWebhookResponse(BaseModel):
    received: bool
    duplicate: bool = False
