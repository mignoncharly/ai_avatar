import hashlib
import hmac
import json
import secrets
import time
import uuid
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.errors import AppError
from app.middleware.rate_limit import enforce_rate_limit
from app.models.user import User
from app.models.user import utc_now
from app.models.webhook_delivery import WebhookDelivery
from app.models.webhook_subscription import WebhookSubscription
from app.security.secret_box import decrypt_secret, encrypt_secret, secret_fingerprint
from app.security.webhook_targets import validate_webhook_target_url

MAX_DELIVERY_ATTEMPTS = 3
RETRY_DELAYS = (timedelta(minutes=1), timedelta(minutes=5), timedelta(minutes=30))


class WebhookService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(self, user: User) -> list[WebhookSubscription]:
        statement = select(WebhookSubscription).where(WebhookSubscription.user_id == user.id).order_by(WebhookSubscription.created_at.desc())
        return list(self.db.execute(statement).scalars().all())

    def list_deliveries_for_user(
        self,
        user: User,
        webhook_id: uuid.UUID | None = None,
        limit: int = 100,
    ) -> list[WebhookDelivery]:
        statement = select(WebhookDelivery).where(WebhookDelivery.user_id == user.id)
        if webhook_id is not None:
            statement = statement.where(WebhookDelivery.webhook_subscription_id == webhook_id)
        statement = statement.order_by(WebhookDelivery.created_at.desc()).limit(limit)
        return list(self.db.execute(statement).scalars().all())

    def create(self, user: User, target_url: str, events: list[str]) -> tuple[WebhookSubscription, str]:
        validate_webhook_target_url(target_url)
        secret = f"whsec_{secrets.token_urlsafe(32)}"
        subscription = WebhookSubscription(
            user_id=user.id,
            target_url=target_url,
            secret_ciphertext=encrypt_secret(secret),
            secret_fingerprint=secret_fingerprint(secret),
            events=events,
            enabled=True,
        )
        self.db.add(subscription)
        self.db.commit()
        self.db.refresh(subscription)
        return subscription, secret

    def rotate_secret(self, user: User, webhook_id: uuid.UUID) -> tuple[WebhookSubscription, str]:
        subscription = self.db.get(WebhookSubscription, webhook_id)
        if subscription is None or subscription.user_id != user.id:
            raise AppError("WEBHOOK_NOT_FOUND", "Webhook was not found.", 404)
        if not subscription.secret_ciphertext:
            raise AppError("WEBHOOK_SECRET_UNAVAILABLE", "Webhook secret cannot be rotated.", 409)

        new_secret = f"whsec_{secrets.token_urlsafe(32)}"
        subscription.previous_secret_ciphertext = subscription.secret_ciphertext
        subscription.previous_secret_fingerprint = subscription.secret_fingerprint
        subscription.previous_secret_expires_at = utc_now() + timedelta(hours=settings.webhook_secret_rotation_overlap_hours)
        subscription.secret_ciphertext = encrypt_secret(new_secret)
        subscription.secret_fingerprint = secret_fingerprint(new_secret)
        self.db.add(subscription)
        self.db.commit()
        self.db.refresh(subscription)
        return subscription, new_secret

    def delete(self, user: User, webhook_id: uuid.UUID) -> None:
        subscription = self.db.get(WebhookSubscription, webhook_id)
        if subscription is None:
            return
        if subscription.user_id != user.id:
            return
        self.db.delete(subscription)
        self.db.commit()

    def dispatch(self, user_id: uuid.UUID, event_type: str, payload: dict) -> int:
        statement = select(WebhookSubscription).where(
            WebhookSubscription.user_id == user_id,
            WebhookSubscription.enabled.is_(True),
        )
        delivered = 0
        delivery_ids: list[uuid.UUID] = []
        for subscription in self.db.execute(statement).scalars().all():
            if event_type not in subscription.events:
                continue
            try:
                validate_webhook_target_url(subscription.target_url)
            except AppError as exc:
                if exc.code == "WEBHOOK_URL_FORBIDDEN":
                    subscription.enabled = False
                    self.db.add(subscription)
                    self.db.commit()
                    continue
                raise
            if not subscription.secret_ciphertext:
                subscription.enabled = False
                self.db.add(subscription)
                self.db.commit()
                continue
            delivery_ids.append(self._create_delivery(subscription, event_type, payload).id)
        for delivery_id in delivery_ids:
            try:
                enforce_rate_limit(f"webhook_delivery:user:{user_id}", settings.webhook_delivery_rate_limit_per_minute, 60)
            except AppError as exc:
                if exc.code == "RATE_LIMIT_EXCEEDED":
                    break
                raise
            if self.deliver(delivery_id):
                delivered += 1
        return delivered

    def deliver(self, delivery_id: uuid.UUID) -> bool:
        delivery = self.db.get(WebhookDelivery, delivery_id)
        if delivery is None or delivery.status == "succeeded":
            return False
        subscription = self.db.get(WebhookSubscription, delivery.webhook_subscription_id)
        if subscription is None or not subscription.enabled:
            self._mark_delivery_dead(delivery, "Webhook subscription is disabled or missing.")
            return False
        if not subscription.secret_ciphertext:
            subscription.enabled = False
            self.db.add(subscription)
            self._mark_delivery_dead(delivery, "Webhook signing secret is unavailable.")
            return False
        try:
            validate_webhook_target_url(subscription.target_url)
        except AppError as exc:
            if exc.code == "WEBHOOK_URL_FORBIDDEN":
                subscription.enabled = False
                self.db.add(subscription)
                self._mark_delivery_dead(delivery, "Webhook target is no longer allowed.")
                return False
            raise

        body = json.dumps({"event": delivery.event_type, "payload": delivery.payload}, default=str).encode("utf-8")
        timestamp = str(int(time.time()))
        current_secret = decrypt_secret(subscription.secret_ciphertext)
        headers = {
            "Content-Type": "application/json",
            "X-Avatar-Pipeline-Timestamp": timestamp,
            "X-Avatar-Pipeline-Signature": _sign_webhook_body(current_secret, timestamp, body),
        }
        previous_secret = self._active_previous_secret(subscription)
        if previous_secret:
            headers["X-Avatar-Pipeline-Previous-Signature"] = _sign_webhook_body(previous_secret, timestamp, body)

        delivery.status = "running"
        delivery.attempt_count += 1
        delivery.last_attempt_at = utc_now()
        delivery.next_retry_at = None
        delivery.dead_letter_reason = None
        self.db.add(delivery)
        self.db.commit()

        try:
            delivery.response_status_code = _post_webhook(subscription.target_url, body, headers)
        except httpx.HTTPStatusError as exc:
            delivery.response_status_code = exc.response.status_code
            self._mark_delivery_retry_or_dead(delivery, f"Webhook target returned HTTP {exc.response.status_code}.")
            return False
        except AppError as exc:
            self._mark_delivery_retry_or_dead(delivery, exc.message)
            return False
        except Exception as exc:
            self._mark_delivery_retry_or_dead(delivery, exc.__class__.__name__)
            return False

        delivery.status = "succeeded"
        delivery.next_retry_at = None
        delivery.dead_letter_reason = None
        self.db.add(delivery)
        self.db.commit()
        return True

    def retry_due_deliveries(self, limit: int = 100) -> int:
        now = utc_now()
        statement = (
            select(WebhookDelivery)
            .where(
                WebhookDelivery.status.in_(["queued", "retrying"]),
                or_(WebhookDelivery.next_retry_at.is_(None), WebhookDelivery.next_retry_at <= now),
            )
            .order_by(WebhookDelivery.created_at.asc())
            .limit(limit)
        )
        delivered = 0
        for delivery in self.db.execute(statement).scalars().all():
            try:
                enforce_rate_limit(
                    f"webhook_delivery:user:{delivery.user_id}",
                    settings.webhook_delivery_rate_limit_per_minute,
                    60,
                )
            except AppError as exc:
                if exc.code == "RATE_LIMIT_EXCEEDED":
                    continue
                raise
            if self.deliver(delivery.id):
                delivered += 1
        return delivered

    def _create_delivery(self, subscription: WebhookSubscription, event_type: str, payload: dict) -> WebhookDelivery:
        delivery = WebhookDelivery(
            webhook_subscription_id=subscription.id,
            user_id=subscription.user_id,
            event_type=event_type,
            payload=payload,
            status="queued",
            attempt_count=0,
        )
        self.db.add(delivery)
        self.db.commit()
        self.db.refresh(delivery)
        return delivery

    def _mark_delivery_retry_or_dead(self, delivery: WebhookDelivery, reason: str) -> None:
        if delivery.attempt_count >= MAX_DELIVERY_ATTEMPTS:
            self._mark_delivery_dead(delivery, reason)
            return
        delay = RETRY_DELAYS[min(delivery.attempt_count - 1, len(RETRY_DELAYS) - 1)]
        delivery.status = "retrying"
        delivery.next_retry_at = utc_now() + delay
        delivery.dead_letter_reason = reason[:2000]
        self.db.add(delivery)
        self.db.commit()

    def _mark_delivery_dead(self, delivery: WebhookDelivery, reason: str) -> None:
        delivery.status = "dead_letter"
        delivery.next_retry_at = None
        delivery.dead_letter_reason = reason[:2000]
        self.db.add(delivery)
        self.db.commit()

    def _active_previous_secret(self, subscription: WebhookSubscription) -> str | None:
        if not subscription.previous_secret_ciphertext or not subscription.previous_secret_expires_at:
            return None
        expires_at = _as_aware_utc(subscription.previous_secret_expires_at)
        if expires_at <= utc_now():
            subscription.previous_secret_ciphertext = None
            subscription.previous_secret_fingerprint = None
            subscription.previous_secret_expires_at = None
            self.db.add(subscription)
            self.db.commit()
            return None
        return decrypt_secret(subscription.previous_secret_ciphertext)


def _sign_webhook_body(secret: str, timestamp: str, body: bytes) -> str:
    return hmac.new(secret.encode("utf-8"), f"{timestamp}.".encode("utf-8") + body, hashlib.sha256).hexdigest()


def _post_webhook(target_url: str, body: bytes, headers: dict[str, str]) -> int:
    with httpx.stream(
        "POST",
        target_url,
        content=body,
        headers=headers,
        timeout=10.0,
        follow_redirects=False,
    ) as response:
        _enforce_max_response_size(response)
        response.raise_for_status()
        return response.status_code


def _enforce_max_response_size(response: httpx.Response) -> None:
    content_length = response.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > settings.webhook_max_response_bytes:
                raise AppError("WEBHOOK_RESPONSE_TOO_LARGE", "Webhook target response is too large.", 502)
        except ValueError:
            pass

    total_size = 0
    for chunk in response.iter_bytes():
        total_size += len(chunk)
        if total_size > settings.webhook_max_response_bytes:
            raise AppError("WEBHOOK_RESPONSE_TOO_LARGE", "Webhook target response is too large.", 502)


def _as_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
