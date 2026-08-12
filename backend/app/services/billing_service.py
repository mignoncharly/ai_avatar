import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.core.errors import AppError
from app.models.plan import Plan
from app.models.user import User
from app.models.user import utc_now
from app.repositories.billing_repository import BillingEventRepository, BillingUserRepository, PlanRepository
from app.repositories.credit_repository import CreditRepository
from app.schemas.billing import BillingSummary
from app.services.stripe_service import StripeService


@dataclass(frozen=True)
class CreditPack:
    code: str
    name: str
    credits: int
    price_cents: int


CREDIT_PACKS = {
    "boost_25": CreditPack("boost_25", "Boost 25", 25, 900),
    "studio_100": CreditPack("studio_100", "Studio 100", 100, 2900),
    "scale_500": CreditPack("scale_500", "Scale 500", 500, 9900),
}

MONTHLY_CREDIT_ALLOWANCE = {
    "free": 0,
    "starter": 50,
    "creator": 200,
    "pro": 600,
}

CHECKOUT_PLAN_CODES = {"starter", "creator", "pro"}
TRIAL_PERIOD_DAYS = 7


class BillingService:
    def __init__(self, db: Session, stripe_service: StripeService | None = None) -> None:
        self.db = db
        self.plans = PlanRepository(db)
        self.events = BillingEventRepository(db)
        self.users = BillingUserRepository(db)
        self.credits = CreditRepository(db)
        self.stripe = stripe_service or StripeService()

    def list_plans(self) -> list[Plan]:
        return self.plans.upsert_defaults(self.default_plans())

    def billing_summary(self, user: User) -> BillingSummary:
        user = self.reconcile_user_entitlement(user)
        plans = {plan.code: plan for plan in self.list_plans()}
        return BillingSummary(
            plan=user.plan,
            subscription_status=user.subscription_status,
            credits_balance=user.credits_balance,
            stripe_customer_id=user.stripe_customer_id,
            stripe_subscription_id=user.stripe_subscription_id,
            trial_started_at=user.trial_started_at,
            trial_ends_at=user.trial_ends_at,
            trial_used_at=user.trial_used_at,
            current_plan=plans.get(user.plan),
            monthly_credit_allowance=MONTHLY_CREDIT_ALLOWANCE.get(user.plan, 0),
            trial_eligible=self.trial_eligible(user),
            trial_days=TRIAL_PERIOD_DAYS,
            credit_transactions=self.credits.list_for_user(user.id, limit=20),
        )

    @staticmethod
    def trial_eligible(user: User) -> bool:
        return (
            user.plan == "free"
            and user.subscription_status in {"inactive", "canceled"}
            and user.trial_used_at is None
            and user.stripe_subscription_id is None
            and user.stripe_customer_id is None
        )

    def reconcile_user_entitlement(self, user: User) -> User:
        if user.subscription_status != "trialing" or user.trial_ends_at is None:
            return user
        trial_ends_at = _as_aware_utc(user.trial_ends_at)
        if trial_ends_at > utc_now():
            return user
        return self.users.update_billing_state(
            user,
            plan="free",
            subscription_status="trial_expired",
            clear_stripe_subscription_id=True,
            clear_trial_window=True,
        )

    def reconcile_expired_trials(self) -> int:
        reconciled = 0
        for user in self.users.list_trialing_users():
            before_status = user.subscription_status
            updated = self.reconcile_user_entitlement(user)
            if before_status != updated.subscription_status:
                reconciled += 1
        return reconciled

    def create_subscription_checkout(
        self,
        user: User,
        plan_code: str,
        success_url: str | None = None,
        cancel_url: str | None = None,
    ) -> str:
        plan = self.plans.get_by_code(plan_code) or next(
            (candidate for candidate in self.list_plans() if candidate.code == plan_code),
            None,
        )
        if plan is None or plan.code not in CHECKOUT_PLAN_CODES:
            raise AppError("PLAN_NOT_CHECKOUT_ELIGIBLE", "This plan is not available through Checkout.", 422)
        if not plan.stripe_price_id:
            raise AppError("STRIPE_PRICE_NOT_CONFIGURED", "Stripe price ID is not configured for this plan.", 503)

        trial_enabled = self.trial_eligible(user)
        params = self._base_checkout_params(user, "subscription", success_url=success_url, cancel_url=cancel_url)
        params.extend(
            [
                ("mode", "subscription"),
                ("line_items[0][price]", plan.stripe_price_id),
                ("line_items[0][quantity]", "1"),
                ("metadata[purchase_type]", "subscription"),
                ("metadata[user_id]", str(user.id)),
                ("metadata[plan_code]", plan.code),
                ("metadata[trial_enabled]", "true" if trial_enabled else "false"),
                ("subscription_data[metadata][user_id]", str(user.id)),
                ("subscription_data[metadata][plan_code]", plan.code),
                ("subscription_data[metadata][trial_enabled]", "true" if trial_enabled else "false"),
            ]
        )
        if trial_enabled:
            params.append(("subscription_data[trial_period_days]", str(TRIAL_PERIOD_DAYS)))
        return self.stripe.create_checkout_session(params)

    def create_credit_checkout(self, user: User, pack_code: str) -> str:
        pack = CREDIT_PACKS.get(pack_code)
        if pack is None:
            raise AppError("CREDIT_PACK_NOT_FOUND", "Credit pack was not found.", 404)

        params = self._base_checkout_params(user, "credits")
        params.extend(
            [
                ("mode", "payment"),
                ("line_items[0][price_data][currency]", "usd"),
                ("line_items[0][price_data][product_data][name]", pack.name),
                ("line_items[0][price_data][unit_amount]", str(pack.price_cents)),
                ("line_items[0][quantity]", "1"),
                ("metadata[purchase_type]", "credits"),
                ("metadata[user_id]", str(user.id)),
                ("metadata[credit_pack_code]", pack.code),
                ("metadata[credits]", str(pack.credits)),
                ("payment_intent_data[metadata][user_id]", str(user.id)),
                ("payment_intent_data[metadata][credit_pack_code]", pack.code),
                ("payment_intent_data[metadata][credits]", str(pack.credits)),
            ]
        )
        return self.stripe.create_checkout_session(params)

    def create_customer_portal(self, user: User) -> str:
        if not user.stripe_customer_id:
            raise AppError("STRIPE_CUSTOMER_MISSING", "No Stripe customer exists for this user.", 409)
        return_url = settings.stripe_customer_portal_return_url or f"{settings.frontend_url}/dashboard/billing"
        return self.stripe.create_customer_portal_session(user.stripe_customer_id, str(return_url))

    def process_stripe_event(self, payload: dict) -> tuple[bool, bool]:
        stripe_event_id = payload.get("id")
        event_type = payload.get("type")
        if not isinstance(stripe_event_id, str) or not isinstance(event_type, str):
            raise AppError("STRIPE_EVENT_INVALID", "Stripe event is missing id or type.", 400)

        event = self.events.get_by_stripe_event_id(stripe_event_id)
        if event is not None and event.processed_at is not None:
            return True, True
        if event is None:
            event = self.events.create(stripe_event_id, event_type, payload)
        event_object = payload.get("data", {}).get("object", {})
        if not isinstance(event_object, dict):
            raise AppError("STRIPE_EVENT_INVALID", "Stripe event object is invalid.", 400)

        if event_type == "checkout.session.completed":
            self._process_checkout_completed(event_object)
        elif event_type in {"customer.subscription.created", "customer.subscription.updated"}:
            self._process_subscription_updated(event_object)
        elif event_type == "customer.subscription.deleted":
            self._process_subscription_deleted(event_object)
        elif event_type in {"invoice.payment_succeeded", "invoice.paid"}:
            self._process_invoice_paid(event_object)

        self.events.mark_processed(event)
        return True, False

    def apply_monthly_plan_credits(self, user: User, plan_code: str, source: str, payment_intent_id: str | None = None) -> None:
        allowance = MONTHLY_CREDIT_ALLOWANCE.get(plan_code, 0)
        if allowance > 0:
            self.credits.add_credits(
                user=user,
                amount=allowance,
                source=source,
                stripe_payment_intent_id=payment_intent_id,
                metadata={"plan_code": plan_code},
            )

    def _process_checkout_completed(self, session: dict) -> None:
        metadata = session.get("metadata") or {}
        user = self._user_from_metadata_or_customer(metadata, session.get("customer"))
        if user is None:
            return

        customer_id = session.get("customer")
        if isinstance(customer_id, str):
            self.users.update_billing_state(user, stripe_customer_id=customer_id)

        purchase_type = metadata.get("purchase_type")
        if purchase_type == "subscription":
            plan_code = metadata.get("plan_code")
            if isinstance(plan_code, str) and plan_code in CHECKOUT_PLAN_CODES:
                trial_enabled = metadata.get("trial_enabled") == "true"
                status = "trialing" if trial_enabled else "active"
                subscription_id = session.get("subscription")
                trial_started_at = _timestamp_to_datetime(session.get("trial_start")) if trial_enabled else None
                trial_ends_at = _timestamp_to_datetime(session.get("trial_end")) if trial_enabled else None
                if trial_enabled:
                    trial_started_at = trial_started_at or utc_now()
                    trial_ends_at = trial_ends_at or trial_started_at + timedelta(days=TRIAL_PERIOD_DAYS)
                self.users.update_billing_state(
                    user,
                    plan=plan_code,
                    subscription_status=status,
                    stripe_subscription_id=subscription_id if isinstance(subscription_id, str) else None,
                    trial_started_at=trial_started_at,
                    trial_ends_at=trial_ends_at,
                    trial_used_at=trial_started_at if trial_enabled else None,
                    clear_trial_window=not trial_enabled,
                )
                if trial_enabled:
                    trial_credit_id = session.get("subscription") or session.get("id")
                    self._apply_trial_credits_once(
                        user,
                        plan_code,
                        trial_credit_id if isinstance(trial_credit_id, str) else None,
                    )
        elif purchase_type == "credits":
            payment_status = session.get("payment_status")
            credits = int(metadata.get("credits") or 0)
            payment_intent_id = session.get("payment_intent") or session.get("id")
            if payment_status == "paid" and credits > 0 and isinstance(payment_intent_id, str):
                self.credits.add_credits(
                    user=user,
                    amount=credits,
                    source="stripe_checkout",
                    stripe_payment_intent_id=payment_intent_id,
                    metadata={"credit_pack_code": metadata.get("credit_pack_code")},
                )

    def _process_subscription_updated(self, subscription: dict) -> None:
        user = self._user_from_metadata_or_customer(subscription.get("metadata") or {}, subscription.get("customer"))
        if user is None:
            return

        plan_code = self._plan_code_from_subscription(subscription)
        status = subscription.get("status") if isinstance(subscription.get("status"), str) else "active"
        if plan_code not in CHECKOUT_PLAN_CODES:
            plan_code = user.plan if user.plan in MONTHLY_CREDIT_ALLOWANCE else "free"
        subscription_id = subscription.get("id")
        trial_started_at = _timestamp_to_datetime(subscription.get("trial_start")) if status == "trialing" else None
        trial_ends_at = _timestamp_to_datetime(subscription.get("trial_end")) if status == "trialing" else None
        self.users.update_billing_state(
            user,
            plan=plan_code or user.plan,
            subscription_status=status,
            stripe_subscription_id=subscription_id if isinstance(subscription_id, str) else None,
            trial_started_at=trial_started_at,
            trial_ends_at=trial_ends_at,
            trial_used_at=trial_started_at if status == "trialing" else None,
            clear_trial_window=status != "trialing",
        )
        if status == "trialing" and plan_code in CHECKOUT_PLAN_CODES:
            metadata = subscription.get("metadata") or {}
            if metadata.get("trial_enabled") == "true":
                subscription_id = subscription.get("id")
                self._apply_trial_credits_once(
                    user,
                    plan_code,
                    subscription_id if isinstance(subscription_id, str) else None,
                )

    def _process_subscription_deleted(self, subscription: dict) -> None:
        customer_id = subscription.get("customer")
        user = self.users.get_by_stripe_customer_id(customer_id) if isinstance(customer_id, str) else None
        if user is not None:
            self.users.update_billing_state(
                user,
                plan="free",
                subscription_status="canceled",
                clear_stripe_subscription_id=True,
                clear_trial_window=True,
            )

    def _process_invoice_paid(self, invoice: dict) -> None:
        customer_id = invoice.get("customer")
        user = self.users.get_by_stripe_customer_id(customer_id) if isinstance(customer_id, str) else None
        if user is None:
            return

        plan_code = self._plan_code_from_invoice(invoice) or user.plan
        if plan_code not in MONTHLY_CREDIT_ALLOWANCE:
            plan_code = "free"
        payment_intent_id = invoice.get("payment_intent") or invoice.get("id")
        subscription_id = invoice.get("subscription")
        self.users.update_billing_state(
            user,
            plan=plan_code,
            subscription_status="active",
            stripe_subscription_id=subscription_id if isinstance(subscription_id, str) else None,
            clear_trial_window=True,
        )
        self.apply_monthly_plan_credits(
            user=user,
            plan_code=plan_code,
            source="stripe_subscription",
            payment_intent_id=payment_intent_id if isinstance(payment_intent_id, str) else None,
        )

    def _user_from_metadata_or_customer(self, metadata: dict, customer_id: object) -> User | None:
        user_id = metadata.get("user_id")
        if isinstance(user_id, str):
            try:
                user = self.users.get_by_id(uuid.UUID(user_id))
                if user is not None:
                    return user
            except ValueError:
                pass
        if isinstance(customer_id, str):
            return self.users.get_by_stripe_customer_id(customer_id)
        return None

    def _plan_code_from_subscription(self, subscription: dict) -> str | None:
        metadata = subscription.get("metadata") or {}
        if isinstance(metadata.get("plan_code"), str):
            return metadata["plan_code"]
        items = subscription.get("items", {}).get("data", [])
        return self._plan_code_from_line_items(items)

    def _plan_code_from_invoice(self, invoice: dict) -> str | None:
        lines = invoice.get("lines", {}).get("data", [])
        return self._plan_code_from_line_items(lines)

    def _plan_code_from_line_items(self, items: list) -> str | None:
        for item in items:
            price_id = (item.get("price") or {}).get("id") if isinstance(item, dict) else None
            if isinstance(price_id, str):
                plan = self.plans.get_by_price_id(price_id)
                if plan is not None:
                    return plan.code
        return None

    def _base_checkout_params(
        self,
        user: User,
        success_marker: str,
        success_url: str | None = None,
        cancel_url: str | None = None,
    ) -> list[tuple[str, str]]:
        frontend_origin = str(settings.frontend_url).rstrip("/")
        default_success = f"{frontend_origin}/dashboard/billing?checkout={success_marker}&status=success"
        default_cancel = f"{frontend_origin}/dashboard/billing?checkout={success_marker}&status=cancelled"

        # Use custom URLs only if they belong to the configured frontend domain
        final_success = success_url if success_url and success_url.startswith(frontend_origin) else default_success
        final_cancel = cancel_url if cancel_url and cancel_url.startswith(frontend_origin) else default_cancel

        params = [
            ("success_url", final_success),
            ("cancel_url", final_cancel),
            ("client_reference_id", str(user.id)),
        ]
        if user.stripe_customer_id:
            params.append(("customer", user.stripe_customer_id))
        else:
            params.append(("customer_email", user.email))
        return params

    def _apply_trial_credits_once(self, user: User, plan_code: str, identifier: str | None) -> None:
        allowance = MONTHLY_CREDIT_ALLOWANCE.get(plan_code, 0)
        if allowance <= 0:
            return
        self.credits.add_credits(
            user=user,
            amount=allowance,
            source="stripe_trial",
            stripe_payment_intent_id=f"trial:{identifier}" if identifier else None,
            metadata={"plan_code": plan_code, "trial_days": TRIAL_PERIOD_DAYS},
        )

    @staticmethod
    def default_plans() -> list[dict]:
        return [
            {
                "code": "free",
                "name": "Free",
                "monthly_price_cents": 0,
                "included_video_count": 0,
                "included_voice_minutes": 0,
                "included_avatar_count": 1,
                "max_resolution": "720p",
                "watermark_enabled": True,
                "rate_limit_rps": 1,
                "stripe_price_id": None,
            },
            {
                "code": "starter",
                "name": "Starter",
                "monthly_price_cents": 1900,
                "included_video_count": 10,
                "included_voice_minutes": 30,
                "included_avatar_count": 2,
                "max_resolution": "720p",
                "watermark_enabled": True,
                "rate_limit_rps": 2,
                "stripe_price_id": settings.stripe_starter_price_id or None,
            },
            {
                "code": "creator",
                "name": "Creator",
                "monthly_price_cents": 4900,
                "included_video_count": 40,
                "included_voice_minutes": 120,
                "included_avatar_count": 5,
                "max_resolution": "1080p",
                "watermark_enabled": False,
                "rate_limit_rps": 5,
                "stripe_price_id": settings.stripe_creator_price_id or None,
            },
            {
                "code": "pro",
                "name": "Pro",
                "monthly_price_cents": 14900,
                "included_video_count": 150,
                "included_voice_minutes": 500,
                "included_avatar_count": 15,
                "max_resolution": "1080p",
                "watermark_enabled": False,
                "rate_limit_rps": 10,
                "stripe_price_id": settings.stripe_pro_price_id or None,
            },
        ]


def _timestamp_to_datetime(value: object) -> datetime | None:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    return None


def _as_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
