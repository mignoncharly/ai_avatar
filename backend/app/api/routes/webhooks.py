import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.advanced import WebhookCreate, WebhookCreateResponse, WebhookDeliveryRead, WebhookRead
from app.services.webhook_service import WebhookService

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.get("", response_model=list[WebhookRead])
def list_webhooks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[WebhookRead]:
    return WebhookService(db).list_for_user(current_user)


@router.post("", response_model=WebhookCreateResponse, status_code=201)
def create_webhook(
    payload: WebhookCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WebhookCreateResponse:
    webhook, secret = WebhookService(db).create(current_user, str(payload.target_url), payload.events)
    return WebhookCreateResponse(webhook=webhook, signing_secret=secret)


@router.get("/deliveries", response_model=list[WebhookDeliveryRead])
def list_webhook_deliveries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WebhookDeliveryRead]:
    return WebhookService(db).list_deliveries_for_user(current_user)


@router.get("/{webhook_id}/deliveries", response_model=list[WebhookDeliveryRead])
def list_webhook_deliveries_for_webhook(
    webhook_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WebhookDeliveryRead]:
    return WebhookService(db).list_deliveries_for_user(current_user, webhook_id=webhook_id)


@router.post("/{webhook_id}/rotate", response_model=WebhookCreateResponse)
def rotate_webhook_secret(
    webhook_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WebhookCreateResponse:
    webhook, secret = WebhookService(db).rotate_secret(current_user, webhook_id)
    return WebhookCreateResponse(webhook=webhook, signing_secret=secret)


@router.delete("/{webhook_id}", status_code=204)
def delete_webhook(
    webhook_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    WebhookService(db).delete(current_user, webhook_id)
