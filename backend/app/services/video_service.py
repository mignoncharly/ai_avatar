import requests

from app.config import settings
from app.core.errors import AppError
from app.services.provider_clients import ProviderError, raise_for_provider_response
from app.services.provider_rate_limit_service import ProviderRateLimitService

HEYGEN_BASE_URL = "https://api.heygen.com"


class VideoService:
    def create_digital_twin(
        self,
        avatar_name: str,
        training_footage_url: str,
        video_consent_url: str,
        callback_id: str,
    ) -> str:
        if not settings.heygen_api_key:
            raise AppError("HEYGEN_NOT_CONFIGURED", "HeyGen API key is not configured.", 503)

        ProviderRateLimitService().acquire("heygen")
        response = requests.post(
            f"{HEYGEN_BASE_URL}/v2/video_avatar",
            headers={"x-api-key": settings.heygen_api_key, "content-type": "application/json"},
            json={
                "training_footage_url": training_footage_url,
                "video_consent_url": video_consent_url,
                "avatar_name": avatar_name,
                "callback_id": callback_id,
            },
            timeout=settings.external_api_timeout_seconds,
        )
        raise_for_provider_response("heygen", response)
        return self._extract_avatar_id(response.json())

    def get_digital_twin_status(self, heygen_avatar_id: str) -> str:
        if not settings.heygen_api_key:
            raise AppError("HEYGEN_NOT_CONFIGURED", "HeyGen API key is not configured.", 503)

        ProviderRateLimitService().acquire("heygen")
        response = requests.get(
            f"{HEYGEN_BASE_URL}/v2/video_avatar/{heygen_avatar_id}",
            headers={"x-api-key": settings.heygen_api_key},
            timeout=settings.external_api_timeout_seconds,
        )
        raise_for_provider_response("heygen", response)
        payload = response.json()
        raw_status = self._extract_value(payload, "status") or "in_progress"
        status = str(raw_status).lower()
        if status == "complete":
            return "ready"
        if status == "failed":
            return "failed"
        return "processing"

    def create_avatar_video(self, avatar_id: str, audio_url: str, title: str) -> str:
        if not settings.heygen_api_key:
            raise AppError("HEYGEN_NOT_CONFIGURED", "HeyGen API key is not configured.", 503)

        ProviderRateLimitService().acquire("heygen")
        response = requests.post(
            f"{HEYGEN_BASE_URL}/v2/videos",
            headers={"x-api-key": settings.heygen_api_key, "content-type": "application/json"},
            json={
                "avatar_id": avatar_id,
                "audio_url": audio_url,
                "title": title,
                "resolution": "1080p",
                "aspect_ratio": "16:9",
            },
            timeout=settings.external_api_timeout_seconds,
        )
        raise_for_provider_response("heygen", response)
        video_id = self._extract_value(response.json(), "video_id")
        if not video_id:
            raise ProviderError("heygen", "HeyGen response did not include a video_id.")
        return str(video_id)

    def get_avatar_video_status(self, heygen_video_id: str) -> dict[str, str | None]:
        if not settings.heygen_api_key:
            raise AppError("HEYGEN_NOT_CONFIGURED", "HeyGen API key is not configured.", 503)

        ProviderRateLimitService().acquire("heygen")
        response = requests.get(
            f"{HEYGEN_BASE_URL}/v2/videos/{heygen_video_id}",
            headers={"x-api-key": settings.heygen_api_key},
            timeout=settings.external_api_timeout_seconds,
        )
        raise_for_provider_response("heygen", response)
        payload = response.json()
        raw_status = str(self._extract_value(payload, "status") or "processing").lower()
        if raw_status in {"completed", "complete", "done"}:
            status = "done"
        elif raw_status == "failed":
            status = "failed"
        else:
            status = "processing"
        video_url = self._extract_value(payload, "video_url") or self._extract_value(payload, "url")
        error = self._extract_value(payload, "error") or self._extract_value(payload, "message")
        return {"status": status, "video_url": str(video_url) if video_url else None, "error": str(error) if error else None}

    def download_url(self, url: str) -> bytes:
        ProviderRateLimitService().acquire("heygen")
        response = requests.get(url, timeout=settings.external_api_timeout_seconds)
        raise_for_provider_response("heygen", response)
        return response.content

    def _extract_avatar_id(self, payload: dict) -> str:
        value = self._extract_value(payload, "avatar_id")
        if not value:
            raise ProviderError("heygen", "HeyGen response did not include an avatar_id.")
        return str(value)

    def _extract_value(self, payload: dict, key: str):
        if key in payload:
            return payload[key]
        for container_key in ("data", "result"):
            nested = payload.get(container_key)
            if isinstance(nested, dict):
                value = self._extract_value(nested, key)
                if value:
                    return value
        return None
