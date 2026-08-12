from dataclasses import dataclass

from sqlalchemy import text

from app.config import settings
from app.db.session import SessionLocal
from app.services.redis_service import get_redis_client


@dataclass(frozen=True)
class StartupCheckResult:
    name: str
    ok: bool
    message: str


PRODUCTION_REQUIRED_SETTINGS = {
    "JWT_SECRET_KEY": lambda: settings.jwt_secret_key and settings.jwt_secret_key != "change-me-in-production",
    "DATABASE_URL": lambda: settings.database_url,
    "REDIS_URL": lambda: settings.redis_url,
    "SUPABASE_URL": lambda: settings.supabase_url,
    "SUPABASE_SERVICE_ROLE_KEY": lambda: settings.supabase_service_role_key,
    "SUPABASE_STORAGE_BUCKET": lambda: settings.supabase_storage_bucket,
    "OPENAI_API_KEY": lambda: settings.openai_api_key,
    "ELEVENLABS_API_KEY": lambda: settings.elevenlabs_api_key,
    "HEYGEN_API_KEY": lambda: settings.heygen_api_key,
    "STRIPE_SECRET_KEY": lambda: settings.stripe_secret_key,
    "STRIPE_WEBHOOK_SECRET": lambda: settings.stripe_webhook_secret,
    "STRIPE_STARTER_PRICE_ID": lambda: settings.stripe_starter_price_id,
    "STRIPE_CREATOR_PRICE_ID": lambda: settings.stripe_creator_price_id,
    "STRIPE_PRO_PRICE_ID": lambda: settings.stripe_pro_price_id,
    "WEBHOOK_SECRET_ENCRYPTION_KEY": lambda: settings.webhook_secret_encryption_key,
    "INTERNAL_API_TOKEN": lambda: settings.internal_api_token,
    "INTERNAL_ALLOWED_CIDRS": lambda: settings.internal_allowed_cidrs,
}


PRODUCTION_CONDITIONAL_SETTINGS = {
    "METRICS_TOKEN": lambda: not settings.metrics_enabled or settings.metrics_token,
    "EMAIL_DELIVERY_ENABLED": lambda: settings.email_delivery_enabled,
    "BREVO_API_KEY": lambda: settings.email_provider.lower() != "brevo" or settings.brevo_api_key,
    "EMAIL_FROM_ADDRESS": lambda: settings.email_from_address,
}


def run_startup_checks() -> list[StartupCheckResult]:
    checks = [
        check_database(),
        check_redis(),
        check_production_settings(),
    ]
    return checks


def check_database() -> StartupCheckResult:
    try:
        with SessionLocal() as session:
            session.execute(text("SELECT 1"))
        return StartupCheckResult("database", True, "database reachable")
    except Exception as exc:
        return StartupCheckResult("database", False, str(exc))


def check_redis() -> StartupCheckResult:
    try:
        ok = bool(get_redis_client().ping())
        return StartupCheckResult("redis", ok, "redis reachable" if ok else "redis ping failed")
    except Exception as exc:
        return StartupCheckResult("redis", False, str(exc))


def check_production_settings() -> StartupCheckResult:
    if settings.app_env != "production":
        return StartupCheckResult("production_settings", True, "not production")
    missing = [name for name, is_configured in PRODUCTION_REQUIRED_SETTINGS.items() if not is_configured()]
    missing.extend(name for name, is_configured in PRODUCTION_CONDITIONAL_SETTINGS.items() if not is_configured())
    if missing:
        return StartupCheckResult("production_settings", False, f"missing: {', '.join(missing)}")
    if settings.email_provider.lower() != "brevo":
        return StartupCheckResult("production_settings", False, "EMAIL_PROVIDER must be brevo")
    if not str(settings.frontend_url).startswith("https://") or not str(settings.backend_public_url).startswith("https://"):
        return StartupCheckResult("production_settings", False, "production URLs must use HTTPS")
    return StartupCheckResult("production_settings", True, "production settings configured")
