from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.billing import (
    BillingSummary,
    BillingWebhookResponse,
    CheckoutSessionRequest,
    CheckoutSessionResponse,
    CreditCheckoutRequest,
    CustomerPortalResponse,
    PlanRead,
)
from app.services.audit_service import AuditService
from app.services.billing_service import BillingService
from app.services.metrics_service import increment_event
from app.services.stripe_service import StripeService
from app.core.errors import AppError

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/plans", response_model=list[PlanRead])
def list_plans(db: Session = Depends(get_db)) -> list[PlanRead]:
    return BillingService(db).list_plans()


@router.get("/summary", response_model=BillingSummary)
def billing_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingSummary:
    return BillingService(db).billing_summary(current_user)


@router.post("/checkout/subscription", response_model=CheckoutSessionResponse)
def create_subscription_checkout(
    payload: CheckoutSessionRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CheckoutSessionResponse:
    checkout_url = BillingService(db).create_subscription_checkout(
        current_user,
        payload.plan_code,
        success_url=payload.success_url,
        cancel_url=payload.cancel_url,
    )
    AuditService(db).record(
        "billing.checkout.subscription",
        request,
        user=current_user,
        metadata={"plan_code": payload.plan_code},
    )
    return CheckoutSessionResponse(checkout_url=checkout_url)


@router.post("/checkout/credits", response_model=CheckoutSessionResponse)
def create_credit_checkout(
    payload: CreditCheckoutRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CheckoutSessionResponse:
    checkout_url = BillingService(db).create_credit_checkout(current_user, payload.pack_code)
    AuditService(db).record(
        "billing.checkout.credits",
        request,
        user=current_user,
        metadata={"pack_code": payload.pack_code},
    )
    return CheckoutSessionResponse(checkout_url=checkout_url)


@router.post("/customer-portal", response_model=CustomerPortalResponse)
def create_customer_portal(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CustomerPortalResponse:
    portal_url = BillingService(db).create_customer_portal(current_user)
    AuditService(db).record("billing.customer_portal", request, user=current_user)
    return CustomerPortalResponse(portal_url=portal_url)


@router.post("/webhook/stripe", response_model=BillingWebhookResponse)
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
    db: Session = Depends(get_db),
) -> BillingWebhookResponse:
    raw_payload = await request.body()
    try:
        event = StripeService().verify_webhook_payload(raw_payload, stripe_signature)
        received, duplicate = BillingService(db).process_stripe_event(event)
    except AppError as exc:
        increment_event("stripe_webhook_failure", code=exc.code)
        raise
    AuditService(db).record(
        "billing.webhook.stripe",
        request,
        metadata={"stripe_event_id": event.get("id"), "type": event.get("type"), "duplicate": duplicate},
    )
    return BillingWebhookResponse(received=received, duplicate=duplicate)
