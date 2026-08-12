import uuid
import logging
from pathlib import Path
from typing import Callable

from sqlalchemy.orm import Session

from app.config import settings
from app.core.errors import AppError
from app.models.avatar import Avatar
from app.repositories.avatar_repository import AvatarRepository
from app.services.storage_service import StorageService
from app.services.video_service import VideoService
from app.services.voice_service import VoiceService
from app.services.safe_errors import log_external_exception, safe_failure_message

logger = logging.getLogger(__name__)
AVATAR_FAILURE_MESSAGE = "Avatar creation failed while processing provider or storage resources."


class AvatarOrchestrator:
    def __init__(
        self,
        db: Session,
        storage: StorageService | None = None,
        voice_service: VoiceService | None = None,
        video_service: VideoService | None = None,
        progress_callback: Callable[[str], None] | None = None,
    ) -> None:
        self.db = db
        self.avatars = AvatarRepository(db)
        self.storage = storage or StorageService()
        self.voice_service = voice_service or VoiceService()
        self.video_service = video_service or VideoService()
        self.progress_callback = progress_callback

    def run_avatar_creation(self, avatar_id: uuid.UUID, consent_video_url: str | None = None) -> Avatar:
        avatar = self.avatars.get_by_id(avatar_id)
        if avatar is None:
            raise ValueError(f"Avatar {avatar_id} was not found.")

        try:
            self.avatars.mark_processing(avatar)
            if not avatar.elevenlabs_voice_id:
                self._progress("creating voice")
                avatar = self.avatars.update_provider_state(
                    avatar,
                    "elevenlabs_voice_clone",
                    {"status": "started", "idempotency_key": _idempotency_key(avatar.id, "voice")},
                )
                audio_path = self.storage.download_to_temp_file(
                    avatar.dataset.audio_storage_key,
                    Path(avatar.dataset.audio_storage_key).suffix or ".wav",
                )
                try:
                    voice_id = self.voice_service.create_cloned_voice(avatar.name, audio_path)
                finally:
                    audio_path.unlink(missing_ok=True)
                avatar = self.avatars.set_voice_id(avatar, voice_id)
                avatar = self.avatars.update_provider_state(
                    avatar,
                    "elevenlabs_voice_clone",
                    {"status": "completed", "voice_id": voice_id},
                )
            else:
                self._progress("voice already created")
                avatar = self.avatars.update_provider_state(
                    avatar,
                    "elevenlabs_voice_clone",
                    {"status": "resumed", "voice_id": avatar.elevenlabs_voice_id},
                )

            if not avatar.heygen_avatar_id:
                self._progress("creating avatar")
                training_url = self.storage.create_signed_download_url(
                    avatar.dataset.video_storage_key,
                    expires_in_seconds=3600,
                )
                resolved_consent_url = consent_video_url
                if not resolved_consent_url and avatar.consent_video_storage_key:
                    resolved_consent_url = self.storage.create_signed_download_url(
                        avatar.consent_video_storage_key,
                        expires_in_seconds=3600,
                    )
                if not resolved_consent_url:
                    resolved_consent_url = settings.heygen_default_consent_video_url
                if not resolved_consent_url:
                    raise AppError(
                        "HEYGEN_CONSENT_REQUIRED",
                        "HeyGen Digital Twin creation requires a consent video.",
                        422,
                    )

                avatar = self.avatars.update_provider_state(
                    avatar,
                    "heygen_digital_twin",
                    {"status": "started", "idempotency_key": _idempotency_key(avatar.id, "digital_twin")},
                )
                heygen_avatar_id = self.video_service.create_digital_twin(
                    avatar_name=avatar.name,
                    training_footage_url=training_url,
                    video_consent_url=resolved_consent_url,
                    callback_id=str(avatar.id),
                )
                avatar = self.avatars.set_heygen_avatar_id(avatar, heygen_avatar_id)
                avatar = self.avatars.update_provider_state(
                    avatar,
                    "heygen_digital_twin",
                    {"status": "submitted", "heygen_avatar_id": heygen_avatar_id},
                )
            else:
                self._progress("avatar already submitted")
                avatar = self.avatars.update_provider_state(
                    avatar,
                    "heygen_digital_twin",
                    {"status": "resumed", "heygen_avatar_id": avatar.heygen_avatar_id},
                )

            self._progress("processing final avatar")
            heygen_avatar_id = avatar.heygen_avatar_id
            if not heygen_avatar_id:
                raise RuntimeError("Avatar does not have a HeyGen avatar ID.")
            status = self.video_service.get_digital_twin_status(heygen_avatar_id)
            if status == "ready":
                self.avatars.update_provider_state(avatar, "heygen_digital_twin", {"status": "ready"})
                return self.avatars.mark_ready(avatar)
            if status == "failed":
                self.avatars.update_provider_state(avatar, "heygen_digital_twin", {"status": "failed"})
                return self.avatars.mark_failed(avatar, "HeyGen Digital Twin generation failed.")
            return avatar
        except Exception as exc:
            log_external_exception(logger, "avatar provider pipeline failed", exc, avatar_id=str(avatar.id))
            return self.avatars.mark_failed(avatar, safe_failure_message(exc, AVATAR_FAILURE_MESSAGE))

    def _progress(self, step: str) -> None:
        if self.progress_callback:
            self.progress_callback(step)


def _idempotency_key(resource_id: uuid.UUID, operation: str) -> str:
    return f"avatar:{resource_id}:{operation}"
