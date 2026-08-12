import logging

import httpx

from app.config import settings

logger = logging.getLogger("app.error_tracking")


class ErrorTrackingService:
    @staticmethod
    def capture_exception(exc: Exception, request_id: str | None = None, metadata: dict | None = None) -> None:
        if not settings.error_tracking_dsn:
            logger.exception("unhandled exception", exc_info=exc, extra={"request_id": request_id})
            return

        try:
            httpx.post(
                settings.error_tracking_dsn,
                json={
                    "message": str(exc),
                    "type": exc.__class__.__name__,
                    "request_id": request_id,
                    "release": settings.release_version,
                    "metadata": metadata or {},
                },
                timeout=3.0,
            )
        except Exception:
            logger.exception("failed to send error tracking payload", extra={"request_id": request_id})
