import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.billing_event import BillingEvent
from app.models.plan import Plan
from app.models.user import User


class PlanRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_plans(self) -> list[Plan]:
        statement = select(Plan).order_by(Plan.monthly_price_cents.asc(), Plan.name.asc())
        return list(self.db.execute(statement).scalars().all())

    def get_by_code(self, code: str) -> Plan | None:
        statement = select(Plan).where(Plan.code == code)
        return self.db.execute(statement).scalar_one_or_none()

    def get_by_price_id(self, stripe_price_id: str) -> Plan | None:
        statement = select(Plan).where(Plan.stripe_price_id == stripe_price_id)
        return self.db.execute(statement).scalar_one_or_none()

    def upsert_defaults(self, plans: list[dict]) -> list[Plan]:
        existing_by_code = {plan.code: plan for plan in self.list_plans()}
        for plan_data in plans:
            plan = existing_by_code.get(plan_data["code"])
            if plan is None:
                plan = Plan(**plan_data)
                self.db.add(plan)
            else:
                for key, value in plan_data.items():
                    setattr(plan, key, value)
                self.db.add(plan)
        self.db.commit()
        return self.list_plans()


class BillingEventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_stripe_event_id(self, stripe_event_id: str) -> BillingEvent | None:
        statement = select(BillingEvent).where(BillingEvent.stripe_event_id == stripe_event_id)
        return self.db.execute(statement).scalar_one_or_none()

    def create(self, stripe_event_id: str, event_type: str, payload: dict) -> BillingEvent:
        event = BillingEvent(stripe_event_id=stripe_event_id, type=event_type, payload=payload)
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def mark_processed(self, event: BillingEvent) -> BillingEvent:
        event.processed_at = datetime.now(timezone.utc)
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event


class BillingUserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self.db.get(User, user_id)

    def get_by_stripe_customer_id(self, stripe_customer_id: str) -> User | None:
        statement = select(User).where(User.stripe_customer_id == stripe_customer_id)
        return self.db.execute(statement).scalar_one_or_none()

    def list_trialing_users(self) -> list[User]:
        statement = select(User).where(User.subscription_status == "trialing")
        return list(self.db.execute(statement).scalars().all())

    def update_billing_state(
        self,
        user: User,
        plan: str | None = None,
        subscription_status: str | None = None,
        stripe_customer_id: str | None = None,
        stripe_subscription_id: str | None = None,
        trial_started_at: datetime | None = None,
        trial_ends_at: datetime | None = None,
        trial_used_at: datetime | None = None,
        clear_stripe_subscription_id: bool = False,
        clear_trial_window: bool = False,
    ) -> User:
        if plan is not None:
            user.plan = plan
        if subscription_status is not None:
            user.subscription_status = subscription_status
        if stripe_customer_id is not None:
            user.stripe_customer_id = stripe_customer_id
        if stripe_subscription_id is not None:
            user.stripe_subscription_id = stripe_subscription_id
        if clear_stripe_subscription_id:
            user.stripe_subscription_id = None
        if clear_trial_window:
            user.trial_started_at = None
            user.trial_ends_at = None
        if trial_started_at is not None:
            user.trial_started_at = trial_started_at
        if trial_ends_at is not None:
            user.trial_ends_at = trial_ends_at
        if trial_used_at is not None:
            user.trial_used_at = trial_used_at
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
