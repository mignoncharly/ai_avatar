import time
from collections import defaultdict, deque

from redis.exceptions import RedisError

from app.config import settings
from app.core.errors import AppError
from app.services.metrics_service import increment_event
from app.services.redis_service import get_redis_client

_provider_windows: dict[str, deque[float]] = defaultdict(deque)


PROVIDER_LIMITS = {
    "openai": lambda: settings.openai_rate_limit_per_minute,
    "elevenlabs": lambda: settings.elevenlabs_rate_limit_per_minute,
    "heygen": lambda: settings.heygen_rate_limit_per_minute,
}


class ProviderRateLimitService:
    def acquire(self, provider: str) -> None:
        limit_factory = PROVIDER_LIMITS.get(provider)
        if limit_factory is None:
            return
        limit = limit_factory()
        if limit <= 0:
            increment_event("provider_throttled", provider=provider)
            raise AppError("PROVIDER_RATE_LIMIT_EXCEEDED", f"{provider} provider is throttled.", 429)

        redis_key = f"provider_rate:{provider}:{int(time.time() // 60)}"
        try:
            redis_client = get_redis_client()
            count = redis_client.incr(redis_key)
            if count == 1:
                redis_client.expire(redis_key, 61)
            if count > limit:
                increment_event("provider_throttled", provider=provider)
                raise AppError("PROVIDER_RATE_LIMIT_EXCEEDED", f"{provider} provider is throttled.", 429)
            return
        except AppError:
            raise
        except (RedisError, OSError, ConnectionError):
            self._acquire_memory(provider, limit)

    def _acquire_memory(self, provider: str, limit: int) -> None:
        now = time.monotonic()
        window = _provider_windows[provider]
        while window and now - window[0] >= 60:
            window.popleft()
        if len(window) >= limit:
            increment_event("provider_throttled", provider=provider)
            raise AppError("PROVIDER_RATE_LIMIT_EXCEEDED", f"{provider} provider is throttled.", 429)
        window.append(now)


def reset_provider_rate_limits() -> None:
    _provider_windows.clear()
