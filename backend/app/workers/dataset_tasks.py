import logging
import uuid

from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.repositories.job_repository import JobRepository
from app.services.dataset_validation_service import DatasetValidationService

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.dataset_tasks.validate_dataset_task")
def validate_dataset_task(dataset_id: str, job_id: str | None = None) -> str:
    parsed_dataset_id = uuid.UUID(dataset_id)
    with SessionLocal() as db:
        job_repository = JobRepository(db)
        job = job_repository.get_by_id(uuid.UUID(job_id)) if job_id else None
        if job:
            if not job_repository.acquire_for_execution(job, "analyzing dataset"):
                return "duplicate_skipped"
        dataset = DatasetValidationService(db).validate_by_id(parsed_dataset_id)
        if job:
            result = {"dataset_id": str(dataset.id), "validation_status": dataset.validation_status}
            if dataset.validation_status in {"failed"}:
                job_repository.mark_failed(job, dataset.validation_report.get("message", "Dataset validation failed."), result)
            else:
                job_repository.mark_succeeded(job, result, dataset.validation_status)
            logger.info(
                "dataset worker completed",
                extra={
                    "job_id": str(job.id),
                    "resource_id": str(dataset.id),
                    "resource_type": "dataset",
                    "task_name": "validate_dataset_task",
                    "status_code": dataset.validation_status,
                },
            )
        return dataset.validation_status
