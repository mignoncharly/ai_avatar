import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.avatar import Avatar


class AvatarRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        user_id: uuid.UUID,
        dataset_id: uuid.UUID,
        name: str,
        consent_video_storage_key: str | None = None,
    ) -> Avatar:
        avatar = Avatar(
            user_id=user_id,
            dataset_id=dataset_id,
            name=name,
            consent_video_storage_key=consent_video_storage_key,
            status="processing",
        )
        self.db.add(avatar)
        self.db.commit()
        self.db.refresh(avatar)
        return avatar

    def list_for_user(self, user_id: uuid.UUID) -> list[Avatar]:
        statement = select(Avatar).where(Avatar.user_id == user_id).order_by(Avatar.created_at.desc())
        return list(self.db.execute(statement).scalars().all())

    def count_for_user(self, user_id: uuid.UUID) -> int:
        statement = select(func.count()).select_from(Avatar).where(Avatar.user_id == user_id)
        return int(self.db.execute(statement).scalar_one())

    def get_for_user(self, avatar_id: uuid.UUID, user_id: uuid.UUID) -> Avatar | None:
        statement = select(Avatar).where(Avatar.id == avatar_id, Avatar.user_id == user_id)
        return self.db.execute(statement).scalar_one_or_none()

    def get_by_id(self, avatar_id: uuid.UUID) -> Avatar | None:
        return self.db.get(Avatar, avatar_id)

    def mark_processing(self, avatar: Avatar) -> Avatar:
        avatar.status = "processing"
        avatar.failure_reason = None
        self.db.add(avatar)
        self.db.commit()
        self.db.refresh(avatar)
        return avatar

    def set_voice_id(self, avatar: Avatar, voice_id: str) -> Avatar:
        avatar.elevenlabs_voice_id = voice_id
        self.db.add(avatar)
        self.db.commit()
        self.db.refresh(avatar)
        return avatar

    def set_heygen_avatar_id(self, avatar: Avatar, heygen_avatar_id: str) -> Avatar:
        avatar.heygen_avatar_id = heygen_avatar_id
        self.db.add(avatar)
        self.db.commit()
        self.db.refresh(avatar)
        return avatar

    def update_provider_state(self, avatar: Avatar, operation: str, state: dict) -> Avatar:
        provider_state = dict(avatar.provider_state or {})
        operation_state = dict(provider_state.get(operation) or {})
        operation_state.update(state)
        provider_state[operation] = operation_state
        avatar.provider_state = provider_state
        self.db.add(avatar)
        self.db.commit()
        self.db.refresh(avatar)
        return avatar

    def mark_ready(self, avatar: Avatar) -> Avatar:
        avatar.status = "ready"
        avatar.failure_reason = None
        self.db.add(avatar)
        self.db.commit()
        self.db.refresh(avatar)
        return avatar

    def mark_failed(self, avatar: Avatar, reason: str) -> Avatar:
        avatar.status = "failed"
        avatar.failure_reason = reason[:2000]
        self.db.add(avatar)
        self.db.commit()
        self.db.refresh(avatar)
        return avatar

    def delete(self, avatar: Avatar) -> None:
        self.db.delete(avatar)
        self.db.commit()
