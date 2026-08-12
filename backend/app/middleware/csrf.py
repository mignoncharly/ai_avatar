import hmac

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from app.security.cookies import ACCESS_COOKIE_NAME, CSRF_COOKIE_NAME

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
EXEMPT_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/auth/password-reset/request",
    "/api/v1/auth/password-reset/confirm",
    "/api/v1/auth/signup",
    "/api/v1/auth/refresh",
    "/api/v1/auth/email-verification/confirm",
    "/api/v1/billing/webhook/stripe",
    "/api/v1/security/csp-report",
}


class CsrfProtectionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if self._requires_csrf(request):
            csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
            csrf_header = request.headers.get("x-csrf-token")
            if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": {
                            "code": "CSRF_TOKEN_MISSING",
                            "message": "CSRF token is missing or invalid.",
                            "request_id": request.headers.get("X-Request-ID"),
                        }
                    },
                )
        return await call_next(request)

    @staticmethod
    def _requires_csrf(request: Request) -> bool:
        if request.method.upper() not in UNSAFE_METHODS:
            return False
        if request.url.path in EXEMPT_PATHS:
            return False
        if not request.url.path.startswith("/api/v1/"):
            return False
        if request.headers.get("authorization", "").lower().startswith("bearer "):
            return False
        return bool(request.cookies.get(ACCESS_COOKIE_NAME))
