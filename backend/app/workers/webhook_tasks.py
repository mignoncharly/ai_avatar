import logging
import uuid

from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.services.webhook_service import WebhookService

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.workers.webhook_tasks.dispatch_event",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=3,
)
def dispatch_event(user_id: str, event_type: str, payload: dict) -> int:
    with SessionLocal() as db:
        delivered = WebhookService(db).dispatch(uuid.UUID(user_id), event_type, payload)
        logger.info(
            "webhook dispatch completed",
            extra={"resource_id": user_id, "resource_type": "user", "task_name": "dispatch_event", "status_code": delivered},
        )
        return delivered


@celery_app.task(name="app.workers.webhook_tasks.retry_failed_delivery")
def retry_failed_delivery() -> int:
    with SessionLocal() as db:
        delivered = WebhookService(db).retry_due_deliveries()
        logger.info("webhook retry completed", extra={"task_name": "retry_failed_delivery", "status_code": delivered})
        return delivered
