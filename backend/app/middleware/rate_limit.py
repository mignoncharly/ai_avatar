import time
from collections import defaultdict, deque

from fastapi import Depends, Request
from redis.exceptions import RedisError

from app.config import settings
from app.core.errors import AppError
from app.models.user import User
from app.services.redis_service import get_redis_client

_memory_windows: dict[str, deque[float]] = defaultdict(deque)
_redis_retry_after = 0.0


PLAN_RATE_LIMITS = {
    "free": lambda: settings.free_rate_limit_rps,
    "starter": lambda: settings.starter_rate_limit_rps,
    "creator": lambda: settings.creator_rate_limit_rps,
    "pro": lambda: settings.pro_rate_limit_rps,
}


def enforce_rate_limit(key: str, limit: int, window_seconds: int = 1) -> None:
    global _redis_retry_after
    if not settings.rate_limit_enabled:
        return
    if limit <= 0:
        raise AppError("RATE_LIMIT_EXCEEDED", "Too many requests. Please slow down.", 429)

    redis_key = f"rate_limit:{key}:{int(time.time() // window_seconds)}"
    if time.monotonic() >= _redis_retry_after:
        try:
            redis_client = get_redis_client()
            count = redis_client.incr(redis_key)
            if count == 1:
                redis_client.expire(redis_key, window_seconds + 1)
            if count > limit:
                raise AppError("RATE_LIMIT_EXCEEDED", "Too many requests. Please slow down.", 429)
            return
        except AppError:
            raise
        except (RedisError, OSError, ConnectionError):
            _redis_retry_after = time.monotonic() + 5

    _enforce_memory_rate_limit(key, limit, window_seconds)


def rate_limit_user(request: Request, user: User) -> None:
    limit_factory = PLAN_RATE_LIMITS.get(user.plan, PLAN_RATE_LIMITS["free"])
    enforce_rate_limit(f"user:{user.id}", limit_factory())


def rate_limit_auth_endpoint(request: Request) -> None:
    client_host = request.client.host if request.client else "unknown"
    enforce_rate_limit(f"auth:{client_host}", settings.auth_rate_limit_rps)


def rate_limited_auth_dependency(request: Request) -> None:
    rate_limit_auth_endpoint(request)


def _enforce_memory_rate_limit(key: str, limit: int, window_seconds: int) -> None:
    now = time.monotonic()
    window = _memory_windows[key]
    while window and now - window[0] >= window_seconds:
        window.popleft()
    if len(window) >= limit:
        raise AppError("RATE_LIMIT_EXCEEDED", "Too many requests. Please slow down.", 429)
    window.append(now)


def reset_memory_rate_limits(skip_redis_seconds: float = 0.0) -> None:
    global _redis_retry_after
    _memory_windows.clear()
    _redis_retry_after = time.monotonic() + skip_redis_seconds if skip_redis_seconds else 0.0
