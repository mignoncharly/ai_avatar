from urllib.parse import urlparse

from fastapi import Response

from app.config import settings

ACCESS_COOKIE_NAME = "ai_avatar_access"
REFRESH_COOKIE_NAME = "ai_avatar_refresh"
CSRF_COOKIE_NAME = "ai_avatar_csrf"


def set_auth_cookies(response: Response, access_token: str, refresh_token: str, csrf_token: str) -> None:
    response.set_cookie(
        ACCESS_COOKIE_NAME,
        access_token,
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,
        secure=_secure_cookies(),
        samesite="lax",
        domain=_cookie_domain(),
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE_NAME,
        refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        httponly=True,
        secure=_secure_cookies(),
        samesite="lax",
        domain=_cookie_domain(),
        path="/api/v1/auth",
    )
    response.set_cookie(
        CSRF_COOKIE_NAME,
        csrf_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        httponly=False,
        secure=_secure_cookies(),
        samesite="lax",
        domain=_cookie_domain(),
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    for name, path in (
        (ACCESS_COOKIE_NAME, "/"),
        (REFRESH_COOKIE_NAME, "/api/v1/auth"),
        (CSRF_COOKIE_NAME, "/"),
    ):
        response.delete_cookie(name, domain=_cookie_domain(), path=path)


def _secure_cookies() -> bool:
    return settings.app_env == "production" or str(settings.frontend_url).startswith("https://")


def _cookie_domain() -> str | None:
    if settings.auth_cookie_domain:
        return settings.auth_cookie_domain
    if settings.app_env != "production":
        return None

    frontend_host = urlparse(str(settings.frontend_url)).hostname
    backend_host = urlparse(str(settings.backend_public_url)).hostname
    if not frontend_host or not backend_host or frontend_host == backend_host:
        return None

    labels = frontend_host.split(".")
    if len(labels) < 2:
        return None
    candidate = ".".join(labels[-2:])
    if backend_host == candidate or backend_host.endswith(f".{candidate}"):
        return f".{candidate}"
    return None
