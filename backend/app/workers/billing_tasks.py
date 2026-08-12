from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.repositories.billing_repository import BillingUserRepository
from app.services.billing_service import BillingService


@celery_app.task(name="app.workers.billing_tasks.process_stripe_event")
def process_stripe_event(payload: dict) -> bool:
    with SessionLocal() as db:
        received, _ = BillingService(db).process_stripe_event(payload)
        return received


@celery_app.task(name="app.workers.billing_tasks.apply_monthly_plan_credits")
def apply_monthly_plan_credits(user_id: str, plan_code: str) -> bool:
    with SessionLocal() as db:
        import uuid

        user = BillingUserRepository(db).get_by_id(uuid.UUID(user_id))
        if user is None:
            return False
        BillingService(db).apply_monthly_plan_credits(user, plan_code, "manual_monthly_credit")
        return True


@celery_app.task(name="app.workers.billing_tasks.reconcile_subscription_status")
def reconcile_subscription_status() -> bool:
    with SessionLocal() as db:
        BillingService(db).reconcile_expired_trials()
    return True
