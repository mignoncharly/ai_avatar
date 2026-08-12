import logging
import uuid

from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.repositories.job_repository import JobRepository
from app.services.video_orchestrator import VideoOrchestrator
from app.workers.webhook_tasks import dispatch_event

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.workers.video_tasks.generate_video_pipeline",
    autoretry_for=(ConnectionError, TimeoutError),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=3,
)
def generate_video_pipeline(video_id: str, job_id: str | None = None) -> str:
    parsed_video_id = uuid.UUID(video_id)
    with SessionLocal() as db:
        job_repository = JobRepository(db)
        job = job_repository.get_by_id(uuid.UUID(job_id)) if job_id else None
        if job:
            if not job_repository.acquire_for_execution(job, "starting video generation"):
                return "duplicate_skipped"

        def update_progress(step: str) -> None:
            if job:
                job_repository.update_progress(job, step)

        video = VideoOrchestrator(db, progress_callback=update_progress).run_video_generation(parsed_video_id)
        if job:
            result = {
                "video_id": str(video.id),
                "status": video.status,
                "heygen_video_id": video.heygen_video_id,
                "video_storage_key": video.video_storage_key,
            }
            if video.status == "failed":
                job_repository.mark_failed(job, video.failure_reason or "Video generation failed.", result)
            else:
                job_repository.mark_succeeded(job, result, video.status)
                if video.status == "done":
                    dispatch_event.delay(
                        str(video.user_id),
                        "video.completed",
                        {"video_id": str(video.id), "video_url": video.video_url, "heygen_video_id": video.heygen_video_id},
                    )
            logger.info(
                "video worker completed",
                extra={
                    "job_id": str(job.id),
                    "resource_id": str(video.id),
                    "resource_type": "video",
                    "task_name": "generate_video_pipeline",
                    "status_code": video.status,
                },
            )
        return video.status
