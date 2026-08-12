import time
import uuid
import logging
from typing import Callable

from sqlalchemy.orm import Session

from app.models.video import Video
from app.repositories.usage_repository import UsageRepository
from app.repositories.video_repository import VideoRepository
from app.services.credit_service import CreditService
from app.services.llm_service import LLMService
from app.services.storage_service import StorageService
from app.services.video_service import VideoService
from app.services.voice_service import VoiceService
from app.services.safe_errors import log_external_exception, safe_failure_message

logger = logging.getLogger(__name__)
VIDEO_FAILURE_MESSAGE = "Video generation failed while processing provider or storage resources."


class VideoOrchestrator:
    def __init__(
        self,
        db: Session,
        llm_service: LLMService | None = None,
        voice_service: VoiceService | None = None,
        video_service: VideoService | None = None,
        storage: StorageService | None = None,
        progress_callback: Callable[[str], None] | None = None,
    ) -> None:
        self.db = db
        self.videos = VideoRepository(db)
        self.usage = UsageRepository(db)
        self.credits = CreditService(db)
        self.llm_service = llm_service or LLMService()
        self.voice_service = voice_service or VoiceService()
        self.video_service = video_service or VideoService()
        self.storage = storage or StorageService()
        self.progress_callback = progress_callback

    def run_video_generation(self, video_id: uuid.UUID) -> Video:
        video = self.videos.get_by_id(video_id)
        if video is None:
            raise ValueError(f"Video {video_id} was not found.")

        try:
            if video.status == "done" and video.video_storage_key:
                return video
            self.videos.mark_processing(video)

            if video.input_type == "topic" and not video.script:
                self._progress("generating script")
                video = self.videos.update_provider_state(
                    video,
                    "script_generation",
                    {"status": "started", "idempotency_key": _idempotency_key(video.id, "script")},
                )
                script = self.llm_service.generate_script_from_topic(video.topic or "")
                video = self.videos.update_script(video, script)
                video = self.videos.update_provider_state(video, "script_generation", {"status": "completed"})

            if not video.avatar.elevenlabs_voice_id:
                raise RuntimeError("Avatar does not have an ElevenLabs voice ID.")
            if not video.avatar.heygen_avatar_id:
                raise RuntimeError("Avatar does not have a HeyGen avatar ID.")

            if video.audio_storage_key:
                self._progress("voice already generated")
                signed_audio_url = self.storage.create_signed_download_url(video.audio_storage_key, expires_in_seconds=3600)
                video = self.videos.update_provider_state(
                    video,
                    "speech_audio",
                    {"status": "resumed", "audio_storage_key": video.audio_storage_key},
                )
            else:
                self._progress("generating voice")
                video = self.videos.update_provider_state(
                    video,
                    "speech_audio",
                    {"status": "started", "idempotency_key": _idempotency_key(video.id, "speech")},
                )
                audio_bytes = self.voice_service.generate_speech_audio(video.avatar.elevenlabs_voice_id, video.script)
                audio_key = self.storage.create_video_audio_key(video.user_id, video.id)
                audio_url = self.storage.upload_bytes(audio_key, audio_bytes, "audio/mpeg")
                signed_audio_url = self.storage.create_signed_download_url(audio_key, expires_in_seconds=3600)
                video = self.videos.set_audio(video, audio_url, audio_key)
                video = self.videos.update_provider_state(
                    video,
                    "speech_audio",
                    {"status": "completed", "audio_storage_key": audio_key},
                )

            if video.heygen_video_id:
                self._progress("video already submitted")
                heygen_video_id = video.heygen_video_id
                video = self.videos.update_provider_state(
                    video,
                    "heygen_video",
                    {"status": "resumed", "heygen_video_id": heygen_video_id},
                )
            else:
                self._progress("generating video")
                video = self.videos.update_provider_state(
                    video,
                    "heygen_video",
                    {"status": "started", "idempotency_key": _idempotency_key(video.id, "heygen_video")},
                )
                heygen_video_id = self.video_service.create_avatar_video(
                    avatar_id=video.avatar.heygen_avatar_id or "",
                    audio_url=signed_audio_url,
                    title=f"Video {video.id}",
                )
                video = self.videos.set_heygen_video_id(video, heygen_video_id)
                video = self.videos.update_provider_state(
                    video,
                    "heygen_video",
                    {"status": "submitted", "heygen_video_id": heygen_video_id},
                )

            final_url = self._wait_for_heygen_video(heygen_video_id)
            self._progress("processing final video")
            if video.video_storage_key:
                stored_url = video.video_url or self.storage.create_signed_download_url(video.video_storage_key, expires_in_seconds=3600)
                video_key = video.video_storage_key
                video = self.videos.update_provider_state(
                    video,
                    "final_video_storage",
                    {"status": "resumed", "video_storage_key": video_key},
                )
            else:
                video = self.videos.update_provider_state(
                    video,
                    "final_video_storage",
                    {"status": "started", "idempotency_key": _idempotency_key(video.id, "final_video")},
                )
                final_bytes = self.video_service.download_url(final_url)
                video_key = self.storage.create_final_video_key(video.user_id, video.id)
                stored_url = self.storage.upload_bytes(video_key, final_bytes, "video/mp4")
                video = self.videos.update_provider_state(
                    video,
                    "final_video_storage",
                    {"status": "completed", "video_storage_key": video_key},
                )
            done_video = self.videos.mark_done(video, stored_url, video_key)

            self._record_completion_once(done_video, heygen_video_id)
            return done_video
        except Exception as exc:
            log_external_exception(logger, "video provider pipeline failed", exc, video_id=str(video.id))
            return self.videos.mark_failed(video, safe_failure_message(exc, VIDEO_FAILURE_MESSAGE))

    def _progress(self, step: str) -> None:
        if self.progress_callback:
            self.progress_callback(step)

    def _wait_for_heygen_video(self, heygen_video_id: str) -> str:
        for _ in range(60):
            result = self.video_service.get_avatar_video_status(heygen_video_id)
            if result["status"] == "done" and result["video_url"]:
                return result["video_url"]
            if result["status"] == "failed":
                raise RuntimeError(result["error"] or "HeyGen video generation failed.")
            time.sleep(10)
        raise TimeoutError("HeyGen video generation did not complete before timeout.")

    def _record_completion_once(self, video: Video, heygen_video_id: str) -> None:
        state = dict(video.provider_state or {})
        completion = dict(state.get("completion_accounting") or {})
        if completion.get("status") == "completed":
            return
        self.credits.deduct_credits(
            video.user,
            video.credits_used,
            resource_type="video",
            resource_id=video.id,
            metadata={"heygen_video_id": heygen_video_id},
        )
        self.usage.create(
            user_id=video.user_id,
            action="generate_video",
            credits_used=video.credits_used,
            resource_type="video",
            resource_id=video.id,
            metadata={"heygen_video_id": heygen_video_id},
        )
        self.videos.update_provider_state(video, "completion_accounting", {"status": "completed"})


def _idempotency_key(resource_id: uuid.UUID, operation: str) -> str:
    return f"video:{resource_id}:{operation}"
