import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job import Job
from app.models.job_event import JobEvent
from app.services.metrics_service import increment_event


class JobRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        user_id: uuid.UUID,
        job_type: str,
        resource_type: str | None = None,
        resource_id: uuid.UUID | None = None,
        payload: dict | None = None,
    ) -> Job:
        job = Job(
            user_id=user_id,
            type=job_type,
            status="queued",
            resource_type=resource_type,
            resource_id=resource_id,
            payload=payload or {},
            attempts=0,
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        self._create_event(job, "queued", "Job queued.", {"resource_type": resource_type})
        return job

    def list_for_user(self, user_id: uuid.UUID, limit: int = 50) -> list[Job]:
        statement = (
            select(Job)
            .where(Job.user_id == user_id)
            .order_by(Job.created_at.desc())
            .limit(limit)
        )
        return list(self.db.execute(statement).scalars().all())

    def get_for_user(self, job_id: uuid.UUID, user_id: uuid.UUID) -> Job | None:
        statement = select(Job).where(Job.id == job_id, Job.user_id == user_id)
        return self.db.execute(statement).scalar_one_or_none()

    def get_by_id(self, job_id: uuid.UUID) -> Job | None:
        return self.db.get(Job, job_id)

    def list_stuck(self, older_than_minutes: int = 60, limit: int = 100) -> list[Job]:
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=older_than_minutes)
        statement = (
            select(Job)
            .where(Job.status.in_(["queued", "running"]), Job.updated_at < cutoff)
            .order_by(Job.updated_at.asc())
            .limit(limit)
        )
        return list(self.db.execute(statement).scalars().all())

    def acquire_for_execution(self, job: Job, progress_step: str | None = None) -> bool:
        self.db.refresh(job)
        if job.status in {"running", "succeeded"}:
            self._create_event(job, "duplicate_skip", "Duplicate worker delivery skipped.")
            return False
        self.mark_running(job, progress_step)
        return True

    def mark_running(self, job: Job, progress_step: str | None = None) -> Job:
        job.status = "running"
        job.attempts += 1
        job.progress_step = progress_step
        job.failure_reason = None
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        self._create_event(job, "running", progress_step or "Job started.")
        return job

    def mark_queued(self, job: Job, progress_step: str | None = None) -> Job:
        job.status = "queued"
        job.progress_step = progress_step
        job.failure_reason = None
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        self._create_event(job, "queued", progress_step or "Job queued.")
        return job

    def update_progress(self, job: Job, progress_step: str) -> Job:
        job.progress_step = progress_step
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        self._create_event(job, "progress", progress_step)
        return job

    def mark_succeeded(self, job: Job, result: dict | None = None, progress_step: str | None = "done") -> Job:
        job.status = "succeeded"
        job.result = result
        job.progress_step = progress_step
        job.failure_reason = None
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        self._create_event(job, "succeeded", progress_step or "Job completed.", result)
        return job

    def mark_failed(self, job: Job, reason: str, result: dict | None = None) -> Job:
        increment_event("job_failed", job_type=job.type, resource_type=job.resource_type or "none")
        job.status = "failed"
        job.failure_reason = reason[:2000]
        job.result = result
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        self._create_event(job, "failed", job.failure_reason, result)
        return job

    def _create_event(
        self,
        job: Job,
        event_type: str,
        message: str | None = None,
        metadata: dict | None = None,
    ) -> None:
        event = JobEvent(
            job_id=job.id,
            event_type=event_type,
            message=message,
            metadata_json=metadata,
        )
        self.db.add(event)
        self.db.commit()
