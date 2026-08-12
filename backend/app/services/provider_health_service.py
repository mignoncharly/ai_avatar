from app.config import settings


class ProviderHealthService:
    def snapshot(self) -> dict[str, dict[str, object]]:
        return {
            "openai": {
                "configured": bool(settings.openai_api_key),
                "rate_limit_per_minute": settings.openai_rate_limit_per_minute,
            },
            "elevenlabs": {
                "configured": bool(settings.elevenlabs_api_key),
                "rate_limit_per_minute": settings.elevenlabs_rate_limit_per_minute,
            },
            "heygen": {
                "configured": bool(settings.heygen_api_key),
                "rate_limit_per_minute": settings.heygen_rate_limit_per_minute,
            },
            "stripe": {
                "configured": bool(settings.stripe_secret_key and settings.stripe_webhook_secret),
            },
            "supabase_storage": {
                "configured": bool(
                    settings.supabase_url
                    and settings.supabase_service_role_key
                    and settings.supabase_storage_bucket
                ),
            },
        }
