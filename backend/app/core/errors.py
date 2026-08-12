from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from app.core.i18n import locale_from_accept_language, translate_error
from app.services.error_tracking_service import ErrorTrackingService


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.headers = headers


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    locale = locale_from_accept_language(request.headers.get("accept-language"))
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": translate_error(exc.code, exc.message, locale),
                "request_id": request_id,
            }
        },
        headers=exc.headers,
    )


async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    detail = exc.detail if isinstance(exc.detail, str) else "Request failed."
    code = "UNAUTHORIZED" if exc.status_code == 401 else "HTTP_ERROR"
    locale = locale_from_accept_language(request.headers.get("accept-language"))
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": code, "message": translate_error(code, detail, locale), "request_id": request_id}},
        headers=exc.headers,
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    locale = locale_from_accept_language(request.headers.get("accept-language"))
    ErrorTrackingService.capture_exception(
        exc,
        request_id=request_id,
        metadata={"path": request.url.path, "method": request.method},
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": translate_error("INTERNAL_SERVER_ERROR", "Internal server error.", locale),
                "request_id": request_id,
            }
        },
    )
