import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job_event import JobEvent


class JobEventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        job_id: uuid.UUID,
        event_type: str,
        message: str | None = None,
        metadata: dict | None = None,
    ) -> JobEvent:
        event = JobEvent(
            job_id=job_id,
            event_type=event_type,
            message=message,
            metadata_json=metadata,
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def list_for_job(self, job_id: uuid.UUID) -> list[JobEvent]:
        statement = select(JobEvent).where(JobEvent.job_id == job_id).order_by(JobEvent.created_at.asc())
        return list(self.db.execute(statement).scalars().all())
