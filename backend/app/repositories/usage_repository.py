import uuid

from sqlalchemy.orm import Session

from app.models.usage_log import UsageLog


class UsageRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        user_id: uuid.UUID,
        action: str,
        credits_used: int,
        resource_type: str | None = None,
        resource_id: uuid.UUID | None = None,
        metadata: dict | None = None,
    ) -> UsageLog:
        usage_log = UsageLog(
            user_id=user_id,
            action=action,
            credits_used=credits_used,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata_json=metadata,
        )
        self.db.add(usage_log)
        self.db.commit()
        self.db.refresh(usage_log)
        return usage_log
