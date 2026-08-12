import logging
import uuid

from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.repositories.job_repository import JobRepository
from app.services.avatar_orchestrator import AvatarOrchestrator

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.workers.avatar_tasks.create_avatar_pipeline",
    autoretry_for=(ConnectionError, TimeoutError),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=3,
)
def create_avatar_pipeline(avatar_id: str, consent_video_url: str | None = None, job_id: str | None = None) -> str:
    parsed_avatar_id = uuid.UUID(avatar_id)
    with SessionLocal() as db:
        job_repository = JobRepository(db)
        job = job_repository.get_by_id(uuid.UUID(job_id)) if job_id else None
        if job:
            if not job_repository.acquire_for_execution(job, "creating voice"):
                return "duplicate_skipped"

        def update_progress(step: str) -> None:
            if job:
                job_repository.update_progress(job, step)

        avatar = AvatarOrchestrator(db, progress_callback=update_progress).run_avatar_creation(parsed_avatar_id, consent_video_url)
        if job:
            result = {
                "avatar_id": str(avatar.id),
                "status": avatar.status,
                "elevenlabs_voice_id": avatar.elevenlabs_voice_id,
                "heygen_avatar_id": avatar.heygen_avatar_id,
            }
            if avatar.status == "failed":
                job_repository.mark_failed(job, avatar.failure_reason or "Avatar creation failed.", result)
            else:
                job_repository.mark_succeeded(job, result, avatar.status)
            logger.info(
                "avatar worker completed",
                extra={
                    "job_id": str(job.id),
                    "resource_id": str(avatar.id),
                    "resource_type": "avatar",
                    "task_name": "create_avatar_pipeline",
                    "status_code": avatar.status,
                },
            )
        return avatar.status
