import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    email_verified_at: datetime | None
    plan: str
    credits_balance: int
    subscription_status: str
    stripe_customer_id: str | None
    stripe_subscription_id: str | None
    trial_started_at: datetime | None
    trial_ends_at: datetime | None
    trial_used_at: datetime | None
    created_at: datetime
