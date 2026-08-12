from functools import lru_cache

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Avatar Pipeline"
    app_env: str = Field(default="development", alias="APP_ENV")
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    log_format: str = Field(default="text", alias="LOG_FORMAT")
    frontend_url: AnyHttpUrl | str = Field(default="http://localhost:3000", alias="FRONTEND_URL")
    cors_origins: str | list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    backend_public_url: AnyHttpUrl | str = Field(default="http://localhost:8000", alias="BACKEND_PUBLIC_URL")

    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-5.4-mini", alias="OPENAI_MODEL")
    elevenlabs_api_key: str = Field(default="", alias="ELEVENLABS_API_KEY")
    heygen_api_key: str = Field(default="", alias="HEYGEN_API_KEY")
    heygen_default_consent_video_url: str = Field(default="", alias="HEYGEN_DEFAULT_CONSENT_VIDEO_URL")

    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    redis_timeout_seconds: float = Field(default=0.25, alias="REDIS_TIMEOUT_SECONDS")
    database_url: str = Field(
        default="postgresql+psycopg2://postgres:postgres@localhost:5432/ai_avatar_pipeline",
        alias="DATABASE_URL",
    )
    db_pool_size: int = Field(default=5, alias="DB_POOL_SIZE")
    db_max_overflow: int = Field(default=10, alias="DB_MAX_OVERFLOW")
    db_pool_timeout_seconds: int = Field(default=30, alias="DB_POOL_TIMEOUT_SECONDS")

    supabase_url: str = Field(default="", alias="SUPABASE_URL")
    supabase_service_role_key: str = Field(default="", alias="SUPABASE_SERVICE_ROLE_KEY")
    supabase_storage_bucket: str = Field(default="", alias="SUPABASE_STORAGE_BUCKET")

    jwt_secret_key: str = Field(default="change-me-in-production", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=60, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(default=30, alias="REFRESH_TOKEN_EXPIRE_DAYS")
    auth_cookie_domain: str = Field(default="", alias="AUTH_COOKIE_DOMAIN")
    stripe_secret_key: str = Field(default="", alias="STRIPE_SECRET_KEY")
    stripe_webhook_secret: str = Field(default="", alias="STRIPE_WEBHOOK_SECRET")
    stripe_starter_price_id: str = Field(default="", alias="STRIPE_STARTER_PRICE_ID")
    stripe_creator_price_id: str = Field(default="", alias="STRIPE_CREATOR_PRICE_ID")
    stripe_pro_price_id: str = Field(default="", alias="STRIPE_PRO_PRICE_ID")
    stripe_customer_portal_return_url: str = Field(default="", alias="STRIPE_CUSTOMER_PORTAL_RETURN_URL")
    rate_limit_enabled: bool = Field(default=True, alias="RATE_LIMIT_ENABLED")
    auth_rate_limit_rps: int = Field(default=20, alias="AUTH_RATE_LIMIT_RPS")
    login_lockout_max_attempts: int = Field(default=5, alias="LOGIN_LOCKOUT_MAX_ATTEMPTS")
    login_lockout_minutes: int = Field(default=15, alias="LOGIN_LOCKOUT_MINUTES")
    password_reset_token_minutes: int = Field(default=30, alias="PASSWORD_RESET_TOKEN_MINUTES")
    email_verification_token_hours: int = Field(default=24, alias="EMAIL_VERIFICATION_TOKEN_HOURS")
    email_delivery_enabled: bool = Field(default=False, alias="EMAIL_DELIVERY_ENABLED")
    email_provider: str = Field(default="brevo", alias="EMAIL_PROVIDER")
    email_from_address: str = Field(default="", alias="EMAIL_FROM_ADDRESS")
    email_from_name: str = Field(default="ItsMe", alias="EMAIL_FROM_NAME")
    email_reply_to_address: str = Field(default="", alias="EMAIL_REPLY_TO_ADDRESS")
    email_security_contact: str = Field(default="", alias="EMAIL_SECURITY_CONTACT")
    email_timeout_seconds: float = Field(default=10.0, alias="EMAIL_TIMEOUT_SECONDS")
    brevo_api_key: str = Field(default="", alias="BREVO_API_KEY")
    brevo_api_url: AnyHttpUrl | str = Field(
        default="https://api.brevo.com/v3/smtp/email",
        alias="BREVO_API_URL",
    )
    brevo_marketing_enabled: bool = Field(default=False, alias="BREVO_MARKETING_ENABLED")
    brevo_marketing_list_id: str = Field(default="", alias="BREVO_MARKETING_LIST_ID")
    free_rate_limit_rps: int = Field(default=10, alias="FREE_RATE_LIMIT_RPS")
    starter_rate_limit_rps: int = Field(default=1, alias="STARTER_RATE_LIMIT_RPS")
    creator_rate_limit_rps: int = Field(default=5, alias="CREATOR_RATE_LIMIT_RPS")
    pro_rate_limit_rps: int = Field(default=20, alias="PRO_RATE_LIMIT_RPS")
    external_api_timeout_seconds: float = Field(default=30.0, alias="EXTERNAL_API_TIMEOUT_SECONDS")
    webhook_delivery_rate_limit_per_minute: int = Field(default=120, alias="WEBHOOK_DELIVERY_RATE_LIMIT_PER_MINUTE")
    webhook_max_response_bytes: int = Field(default=65536, alias="WEBHOOK_MAX_RESPONSE_BYTES")
    public_api_key_rate_limit_per_minute: int = Field(default=60, alias="PUBLIC_API_KEY_RATE_LIMIT_PER_MINUTE")
    public_api_user_rate_limit_per_minute: int = Field(default=120, alias="PUBLIC_API_USER_RATE_LIMIT_PER_MINUTE")
    pro_api_key_monthly_quota: int = Field(default=10000, alias="PRO_API_KEY_MONTHLY_QUOTA")
    metrics_enabled: bool = Field(default=False, alias="METRICS_ENABLED")
    metrics_token: str = Field(default="", alias="METRICS_TOKEN")
    error_tracking_dsn: str = Field(default="", alias="ERROR_TRACKING_DSN")
    release_version: str = Field(default="local", alias="RELEASE_VERSION")
    worker_default_concurrency: int = Field(default=2, alias="WORKER_DEFAULT_CONCURRENCY")
    worker_avatar_concurrency: int = Field(default=1, alias="WORKER_AVATAR_CONCURRENCY")
    worker_voice_concurrency: int = Field(default=1, alias="WORKER_VOICE_CONCURRENCY")
    worker_video_concurrency: int = Field(default=1, alias="WORKER_VIDEO_CONCURRENCY")
    worker_billing_concurrency: int = Field(default=1, alias="WORKER_BILLING_CONCURRENCY")
    worker_maintenance_concurrency: int = Field(default=1, alias="WORKER_MAINTENANCE_CONCURRENCY")
    openai_rate_limit_per_minute: int = Field(default=60, alias="OPENAI_RATE_LIMIT_PER_MINUTE")
    elevenlabs_rate_limit_per_minute: int = Field(default=60, alias="ELEVENLABS_RATE_LIMIT_PER_MINUTE")
    heygen_rate_limit_per_minute: int = Field(default=60, alias="HEYGEN_RATE_LIMIT_PER_MINUTE")
    stuck_job_after_minutes: int = Field(default=60, alias="STUCK_JOB_AFTER_MINUTES")
    internal_api_token: str = Field(default="", alias="INTERNAL_API_TOKEN")
    internal_allowed_cidrs: str = Field(default="", alias="INTERNAL_ALLOWED_CIDRS")
    webhook_secret_encryption_key: str = Field(default="", alias="WEBHOOK_SECRET_ENCRYPTION_KEY")
    webhook_secret_rotation_overlap_hours: int = Field(default=168, alias="WEBHOOK_SECRET_ROTATION_OVERLAP_HOURS")
    csp_report_only: bool = Field(default=True, alias="CSP_REPORT_ONLY")
    csp_report_max_bytes: int = Field(default=65536, alias="CSP_REPORT_MAX_BYTES")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
