import requests
import logging

from app.core.errors import AppError

logger = logging.getLogger(__name__)


class ProviderError(AppError):
    def __init__(self, provider: str, message: str, status_code: int = 502) -> None:
        super().__init__(
            code=f"{provider.upper()}_ERROR",
            message=message,
            status_code=status_code,
        )


def raise_for_provider_response(provider: str, response: requests.Response) -> None:
    if response.ok:
        return
    safe_status = 503 if response.status_code in {408, 429} or response.status_code >= 500 else 502
    logger.warning(
        "provider request failed",
        extra={
            "provider": provider,
            "status_code": response.status_code,
            "provider_response": response.text[:1000],
            "provider_url": response.url,
        },
    )
    raise ProviderError(provider, f"{provider} request failed with status {response.status_code}.", safe_status)
