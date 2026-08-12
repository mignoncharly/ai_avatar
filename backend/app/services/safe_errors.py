import logging

from app.core.errors import AppError

PROVIDER_OR_STORAGE_CODES = {
    "ELEVENLABS_ERROR",
    "HEYGEN_ERROR",
    "OPENAI_ERROR",
    "SUPABASE_STORAGE_ERROR",
    "SUPABASE_SIGNED_UPLOAD_URL_FAILED",
    "SUPABASE_SIGNED_URL_FAILED",
    "SUPABASE_STORAGE_NOT_CONFIGURED",
}


def safe_failure_message(exc: Exception, fallback: str) -> str:
    if isinstance(exc, AppError) and exc.code not in PROVIDER_OR_STORAGE_CODES:
        return exc.message
    return fallback


def log_external_exception(logger: logging.Logger, message: str, exc: Exception, **metadata: object) -> None:
    logger.exception(message, extra={key: value for key, value in metadata.items() if value is not None}, exc_info=exc)
