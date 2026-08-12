import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.errors import AppError
from app.middleware.rate_limit import enforce_rate_limit
from app.models.api_key import ApiKey
from app.models.api_key_usage_event import ApiKeyUsageEvent
from app.models.user import User
from app.models.user import utc_now
from app.security.policies import ensure_pro_feature
from app.services.billing_service import BillingService


@dataclass(frozen=True)
class ApiKeyPrincipal:
    api_key: ApiKey
    user: User


class ApiKeyService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(self, user: User) -> list[ApiKey]:
        statement = select(ApiKey).where(ApiKey.user_id == user.id).order_by(ApiKey.created_at.desc())
        return list(self.db.execute(statement).scalars().all())

    def list_usage_for_user(self, user: User, limit: int = 100) -> list[ApiKeyUsageEvent]:
        statement = (
            select(ApiKeyUsageEvent)
            .where(ApiKeyUsageEvent.user_id == user.id)
            .order_by(ApiKeyUsageEvent.created_at.desc())
            .limit(limit)
        )
        return list(self.db.execute(statement).scalars().all())

    def create(self, user: User, name: str) -> tuple[ApiKey, str]:
        user = BillingService(self.db).reconcile_user_entitlement(user)
        ensure_pro_feature(user, "API key access")
        token = f"avp_{secrets.token_urlsafe(32)}"
        key_hash = self.hash_token(token)
        api_key = ApiKey(
            user_id=user.id,
            name=name,
            key_hash=key_hash,
            prefix=token[:12],
            fingerprint=key_hash[:16],
            enabled=True,
        )
        self.db.add(api_key)
        self.db.commit()
        self.db.refresh(api_key)
        return api_key, token

    def delete(self, user: User, key_id: uuid.UUID) -> None:
        key = self.db.get(ApiKey, key_id)
        if key and key.user_id == user.id:
            self.db.delete(key)
            self.db.commit()

    def authenticate(self, token: str) -> User:
        return self.authenticate_principal(token).user

    def authenticate_principal(self, token: str) -> ApiKeyPrincipal:
        statement = select(ApiKey).where(ApiKey.key_hash == self.hash_token(token), ApiKey.enabled.is_(True))
        api_key = self.db.execute(statement).scalar_one_or_none()
        if api_key is None:
            raise AppError("INVALID_API_KEY", "API key is invalid.", 401)
        user = self.db.get(User, api_key.user_id)
        if user is None:
            raise AppError("API_KEY_PLAN_FORBIDDEN", "API key access requires Pro.", 403)
        user = BillingService(self.db).reconcile_user_entitlement(user)
        try:
            ensure_pro_feature(user, "API key access")
        except AppError as exc:
            if exc.code == "SUBSCRIPTION_REQUIRED":
                raise AppError("API_KEY_SUBSCRIPTION_REQUIRED", "API key access requires an active Pro subscription.", 402)
            raise AppError("API_KEY_PLAN_FORBIDDEN", "API key access requires Pro.", 403)
        return ApiKeyPrincipal(api_key=api_key, user=user)

    def authorize_public_request(self, token: str, endpoint: str, units: int = 1) -> ApiKeyPrincipal:
        principal = self.authenticate_principal(token)
        self._enforce_public_rate_limits(principal)
        self._enforce_monthly_quota(principal, units)
        return principal

    def record_usage(self, principal: ApiKeyPrincipal, endpoint: str, units: int = 1) -> None:
        principal.api_key.last_used_at = utc_now()
        self.db.add(
            ApiKeyUsageEvent(
                api_key_id=principal.api_key.id,
                user_id=principal.user.id,
                endpoint=endpoint,
                units=units,
            )
        )
        self.db.add(principal.api_key)
        self.db.commit()

    @staticmethod
    def hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def _enforce_public_rate_limits(self, principal: ApiKeyPrincipal) -> None:
        enforce_rate_limit(
            f"public_api_key:{principal.api_key.id}",
            settings.public_api_key_rate_limit_per_minute,
            60,
        )
        enforce_rate_limit(
            f"public_api_user:{principal.user.id}",
            settings.public_api_user_rate_limit_per_minute,
            60,
        )

    def _enforce_monthly_quota(self, principal: ApiKeyPrincipal, units: int) -> None:
        monthly_quota = _monthly_quota_for_plan(principal.user.plan)
        if monthly_quota <= 0:
            raise AppError("API_KEY_QUOTA_EXCEEDED", "Monthly API key quota has been exceeded.", 429)

        month_start = _current_month_start()
        used_units = self.db.execute(
            select(func.coalesce(func.sum(ApiKeyUsageEvent.units), 0)).where(
                ApiKeyUsageEvent.user_id == principal.user.id,
                ApiKeyUsageEvent.created_at >= month_start,
            )
        ).scalar_one()
        if int(used_units) + units > monthly_quota:
            raise AppError("API_KEY_QUOTA_EXCEEDED", "Monthly API key quota has been exceeded.", 429)


def _monthly_quota_for_plan(plan: str) -> int:
    if plan == "pro":
        return settings.pro_api_key_monthly_quota
    return 0


def _current_month_start() -> datetime:
    now = datetime.now(timezone.utc)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
