import re
import tempfile
import uuid
import logging
from pathlib import Path
from urllib.parse import quote

import requests

from app.config import settings
from app.core.errors import AppError
from app.services.metrics_service import increment_event

logger = logging.getLogger(__name__)

VIDEO_CONTENT_TYPES = {"video/mp4", "video/quicktime", "video/webm"}
AUDIO_CONTENT_TYPES = {"audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/mp4", "audio/aac"}
MAX_VIDEO_UPLOAD_BYTES = 8 * 1024 * 1024 * 1024
MAX_AUDIO_UPLOAD_BYTES = 2 * 1024 * 1024 * 1024
MAX_CONSENT_VIDEO_UPLOAD_BYTES = 500 * 1024 * 1024
UPLOAD_URL_EXPIRES_SECONDS = 900


class StorageService:
    def __init__(self) -> None:
        self.bucket = settings.supabase_storage_bucket

    def create_dataset_keys(
        self,
        user_id: uuid.UUID,
        dataset_id: uuid.UUID,
        video_filename: str,
        audio_filename: str,
    ) -> tuple[str, str]:
        video_ext = self._safe_extension(video_filename, default=".mp4")
        audio_ext = self._safe_extension(audio_filename, default=".wav")
        base_path = f"user/{user_id}/datasets/{dataset_id}"
        return (
            f"{base_path}/video/original{video_ext}",
            f"{base_path}/audio/original{audio_ext}",
        )

    def create_signed_upload_url(
        self,
        storage_key: str,
        content_type: str,
        size_bytes: int,
        file_type: str,
    ) -> str:
        self.validate_upload_metadata(content_type, size_bytes, file_type)
        self._ensure_configured()
        response = requests.post(
            self._storage_url(f"/object/upload/sign/{self._encoded_bucket()}/{self._encoded_key(storage_key)}"),
            headers={**self._headers(), "Content-Type": "application/json", "x-upsert": "true"},
            json={"expiresIn": UPLOAD_URL_EXPIRES_SECONDS},
            timeout=settings.external_api_timeout_seconds,
        )
        self._raise_for_storage_response(response)
        payload = response.json()
        signed_url = payload.get("signedURL") or payload.get("signedUrl") or payload.get("url")
        if not signed_url:
            raise AppError("SUPABASE_SIGNED_UPLOAD_URL_FAILED", "Supabase did not return a signed upload URL.", 502)
        return self._absolute_storage_url(str(signed_url))

    def create_signed_download_url(self, storage_key: str, expires_in_seconds: int = 3600) -> str:
        self._ensure_configured()
        response = requests.post(
            self._storage_url(f"/object/sign/{self._encoded_bucket()}/{self._encoded_key(storage_key)}"),
            headers=self._headers(),
            json={"expiresIn": expires_in_seconds},
            timeout=settings.external_api_timeout_seconds,
        )
        self._raise_for_storage_response(response)
        payload = response.json()
        signed_url = payload.get("signedURL") or payload.get("signedUrl")
        if not signed_url:
            raise AppError("SUPABASE_SIGNED_URL_FAILED", "Supabase did not return a signed download URL.", 502)
        if str(signed_url).startswith("http"):
            return str(signed_url)
        signed_path = str(signed_url)
        if not signed_path.startswith("/"):
            signed_path = f"/{signed_path}"
        if signed_path.startswith("/storage/v1/"):
            return f"{settings.supabase_url.rstrip('/')}{signed_path}"
        return f"{settings.supabase_url.rstrip('/')}/storage/v1{signed_path}"

    def upload_bytes(self, storage_key: str, content: bytes, content_type: str) -> str:
        self._ensure_configured()
        response = requests.put(
            self._storage_url(f"/object/{self._encoded_bucket()}/{self._encoded_key(storage_key)}"),
            headers={**self._headers(), "Content-Type": content_type, "x-upsert": "true"},
            data=content,
            timeout=settings.external_api_timeout_seconds,
        )
        self._raise_for_storage_response(response)
        return f"supabase://{self.bucket}/{storage_key}"

    def create_video_audio_key(self, user_id: uuid.UUID, video_id: uuid.UUID) -> str:
        return f"user/{user_id}/audio/{video_id}/voice.mp3"

    def create_final_video_key(self, user_id: uuid.UUID, video_id: uuid.UUID) -> str:
        return f"user/{user_id}/videos/{video_id}/final.mp4"

    def create_avatar_consent_key(self, user_id: uuid.UUID, filename: str) -> str:
        extension = self._safe_extension(filename, default=".mp4")
        return f"user/{user_id}/avatar-consents/{uuid.uuid4()}/consent{extension}"

    def download_to_temp_file(self, storage_key: str, suffix: str) -> Path:
        self._ensure_configured()
        response = requests.get(
            self._storage_url(f"/object/{self._encoded_bucket()}/{self._encoded_key(storage_key)}"),
            headers=self._headers(),
            timeout=settings.external_api_timeout_seconds,
        )
        self._raise_for_storage_response(response)
        handle = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        temp_path = Path(handle.name)
        handle.write(response.content)
        handle.close()
        return temp_path

    def verify_object_exists(self, storage_key: str) -> None:
        self._ensure_configured()
        response = requests.head(
            self._storage_url(f"/object/{self._encoded_bucket()}/{self._encoded_key(storage_key)}"),
            headers=self._headers(),
            timeout=settings.external_api_timeout_seconds,
        )
        if response.status_code == 404:
            raise AppError("STORAGE_OBJECT_NOT_FOUND", "Uploaded file was not found in storage.", 400)
        if response.status_code in {405, 501}:
            response = requests.get(
                self._storage_url(f"/object/{self._encoded_bucket()}/{self._encoded_key(storage_key)}"),
                headers={**self._headers(), "Range": "bytes=0-0"},
                timeout=settings.external_api_timeout_seconds,
            )
            if response.status_code == 404:
                raise AppError("STORAGE_OBJECT_NOT_FOUND", "Uploaded file was not found in storage.", 400)
        self._raise_for_storage_response(response)

    def validate_upload_metadata(self, content_type: str, size_bytes: int, file_type: str) -> None:
        normalized_type = content_type.lower()
        if file_type == "video":
            if normalized_type not in VIDEO_CONTENT_TYPES:
                raise AppError("INVALID_VIDEO_TYPE", "Upload a supported video file.", 422)
            if size_bytes > MAX_VIDEO_UPLOAD_BYTES:
                raise AppError("VIDEO_TOO_LARGE", "Video upload exceeds the allowed size.", 422)
            return

        if file_type == "consent_video":
            if normalized_type not in VIDEO_CONTENT_TYPES:
                raise AppError("INVALID_CONSENT_VIDEO_TYPE", "Upload a supported consent video file.", 422)
            if size_bytes > MAX_CONSENT_VIDEO_UPLOAD_BYTES:
                raise AppError("CONSENT_VIDEO_TOO_LARGE", "Consent video upload exceeds the allowed size.", 422)
            return

        if file_type == "audio":
            if normalized_type not in AUDIO_CONTENT_TYPES:
                raise AppError("INVALID_AUDIO_TYPE", "Upload a supported audio file.", 422)
            if size_bytes > MAX_AUDIO_UPLOAD_BYTES:
                raise AppError("AUDIO_TOO_LARGE", "Audio upload exceeds the allowed size.", 422)
            return

        raise AppError("INVALID_FILE_TYPE", "Unsupported dataset file type.", 422)

    def _headers(self) -> dict[str, str]:
        return {
            "apikey": settings.supabase_service_role_key,
            "Authorization": f"Bearer {settings.supabase_service_role_key}",
        }

    def _storage_url(self, path: str) -> str:
        return f"{settings.supabase_url.rstrip('/')}/storage/v1{path}"

    def _absolute_storage_url(self, signed_url: str) -> str:
        if signed_url.startswith("http"):
            return signed_url
        signed_path = signed_url if signed_url.startswith("/") else f"/{signed_url}"
        if signed_path.startswith("/storage/v1/"):
            return f"{settings.supabase_url.rstrip('/')}{signed_path}"
        return f"{settings.supabase_url.rstrip('/')}/storage/v1{signed_path}"

    def _encoded_bucket(self) -> str:
        return quote(self.bucket, safe="")

    @staticmethod
    def _encoded_key(storage_key: str) -> str:
        return quote(storage_key, safe="/")

    def _ensure_configured(self) -> None:
        if not settings.supabase_url or not settings.supabase_service_role_key or not self.bucket:
            raise AppError("SUPABASE_STORAGE_NOT_CONFIGURED", "Supabase storage is not configured.", 503)

    @staticmethod
    def _raise_for_storage_response(response: requests.Response) -> None:
        if response.ok:
            return
        try:
            payload = response.json()
        except ValueError:
            payload = {"message": response.text[:500]}
        increment_event("storage_failure", status_code=response.status_code)
        logger.warning(
            "supabase storage request failed",
            extra={
                "status_code": response.status_code,
                "storage_error": payload,
                "storage_url": response.url,
            },
        )
        raise AppError(
            "SUPABASE_STORAGE_ERROR",
            "Storage request failed. Please retry or contact support.",
            502,
        )

    @staticmethod
    def _safe_extension(filename: str, default: str) -> str:
        suffix = Path(filename).suffix.lower()
        if not suffix or not re.fullmatch(r"\.[a-z0-9]{1,8}", suffix):
            return default
        return suffix
