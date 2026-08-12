import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.video import Video


class VideoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        user_id: uuid.UUID,
        avatar_id: uuid.UUID,
        input_type: str,
        script: str,
        credits_used: int,
        topic: str | None = None,
    ) -> Video:
        video = Video(
            user_id=user_id,
            avatar_id=avatar_id,
            input_type=input_type,
            topic=topic,
            script=script,
            credits_used=credits_used,
            status="processing",
        )
        self.db.add(video)
        self.db.commit()
        self.db.refresh(video)
        return video

    def list_for_user(
        self,
        user_id: uuid.UUID,
        status: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Video]:
        statement = select(Video).where(Video.user_id == user_id)
        if status:
            statement = statement.where(Video.status == status)
        statement = statement.order_by(Video.created_at.desc()).offset(offset)
        if limit is not None:
            statement = statement.limit(limit)
        return list(self.db.execute(statement).scalars().all())

    def count_for_user_since(self, user_id: uuid.UUID, since: datetime) -> int:
        statement = select(func.count()).select_from(Video).where(Video.user_id == user_id, Video.created_at >= since)
        return int(self.db.execute(statement).scalar_one())

    def get_for_user(self, video_id: uuid.UUID, user_id: uuid.UUID) -> Video | None:
        statement = select(Video).where(Video.id == video_id, Video.user_id == user_id)
        return self.db.execute(statement).scalar_one_or_none()

    def get_by_id(self, video_id: uuid.UUID) -> Video | None:
        return self.db.get(Video, video_id)

    def list_for_user_with_provider_status(self, status: str, limit: int = 100) -> list[Video]:
        statement = (
            select(Video)
            .where(Video.status == status, Video.heygen_video_id.is_not(None))
            .order_by(Video.updated_at.asc())
            .limit(limit)
        )
        return list(self.db.execute(statement).scalars().all())

    def update_script(self, video: Video, script: str) -> Video:
        video.script = script
        self.db.add(video)
        self.db.commit()
        self.db.refresh(video)
        return video

    def set_audio(self, video: Video, audio_url: str, audio_storage_key: str) -> Video:
        video.audio_url = audio_url
        video.audio_storage_key = audio_storage_key
        self.db.add(video)
        self.db.commit()
        self.db.refresh(video)
        return video

    def update_provider_state(self, video: Video, operation: str, state: dict) -> Video:
        provider_state = dict(video.provider_state or {})
        operation_state = dict(provider_state.get(operation) or {})
        operation_state.update(state)
        provider_state[operation] = operation_state
        video.provider_state = provider_state
        self.db.add(video)
        self.db.commit()
        self.db.refresh(video)
        return video

    def set_heygen_video_id(self, video: Video, heygen_video_id: str) -> Video:
        video.heygen_video_id = heygen_video_id
        self.db.add(video)
        self.db.commit()
        self.db.refresh(video)
        return video

    def mark_done(self, video: Video, video_url: str, video_storage_key: str) -> Video:
        video.status = "done"
        video.video_url = video_url
        video.video_storage_key = video_storage_key
        video.failure_reason = None
        self.db.add(video)
        self.db.commit()
        self.db.refresh(video)
        return video

    def mark_failed(self, video: Video, reason: str) -> Video:
        video.status = "failed"
        video.failure_reason = reason[:2000]
        self.db.add(video)
        self.db.commit()
        self.db.refresh(video)
        return video

    def mark_processing(self, video: Video) -> Video:
        video.status = "processing"
        video.failure_reason = None
        self.db.add(video)
        self.db.commit()
        self.db.refresh(video)
        return video
