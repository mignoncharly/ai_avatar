import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.user import User
from app.repositories.avatar_repository import AvatarRepository
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.job_event_repository import JobEventRepository
from app.repositories.job_repository import JobRepository
from app.repositories.video_repository import VideoRepository
from app.schemas.job import JobEventRead, JobRead
from app.security.ownership import ensure_owner
from app.services.credit_service import CreditService
from app.workers.avatar_tasks import create_avatar_pipeline
from app.workers.dataset_tasks import validate_dataset_task
from app.workers.video_tasks import generate_video_pipeline

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobRead])
def list_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[JobRead]:
    return JobRepository(db).list_for_user(current_user.id)


@router.get("/{job_id}", response_model=JobRead)
def get_job(
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobRead:
    job = ensure_owner(JobRepository(db).get_by_id(job_id), current_user.id, "job")
    return job


@router.get("/{job_id}/events", response_model=list[JobEventRead])
def get_job_events(
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[JobEventRead]:
    job = ensure_owner(JobRepository(db).get_by_id(job_id), current_user.id, "job")
    return JobEventRepository(db).list_for_job(job.id)


@router.post("/{job_id}/retry", response_model=JobRead)
def retry_job(
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobRead:
    repository = JobRepository(db)
    job = ensure_owner(repository.get_by_id(job_id), current_user.id, "job")
    if job.status != "failed":
        raise AppError("JOB_RETRY_NOT_ALLOWED", "Only failed jobs can be retried.", 409)

    repository.mark_queued(job, "retrying")

    try:
        if job.type == "dataset_validation" and job.resource_id:
            dataset = DatasetRepository(db).get_for_user(job.resource_id, current_user.id)
            if dataset is None:
                raise AppError("DATASET_NOT_FOUND", "Dataset was not found.", 404)
            DatasetRepository(db).update_validation(dataset, "queued", None)
            validate_dataset_task.delay(str(dataset.id), str(job.id))
        elif job.type == "avatar" and job.resource_id:
            avatar = AvatarRepository(db).get_for_user(job.resource_id, current_user.id)
            if avatar is None:
                raise AppError("AVATAR_NOT_FOUND", "Avatar was not found.", 404)
            if avatar.status != "failed":
                raise AppError("AVATAR_RETRY_NOT_ALLOWED", "Only failed avatars can be retried.", 409)
            AvatarRepository(db).mark_processing(avatar)
            create_avatar_pipeline.delay(str(avatar.id), None, str(job.id))
        elif job.type == "video" and job.resource_id:
            video = VideoRepository(db).get_for_user(job.resource_id, current_user.id)
            if video is None:
                raise AppError("VIDEO_NOT_FOUND", "Video was not found.", 404)
            if video.status != "failed":
                raise AppError("VIDEO_RETRY_NOT_ALLOWED", "Only failed videos can be retried.", 409)
            CreditService(db).require_credits(current_user, video.credits_used)
            VideoRepository(db).mark_processing(video)
            generate_video_pipeline.delay(str(video.id), str(job.id))
        else:
            raise AppError("JOB_RETRY_NOT_SUPPORTED", "This job cannot be retried.", 409)
    except Exception as exc:
        repository.mark_failed(job, f"Job retry could not be queued: {exc}")
        raise

    db.refresh(job)
    return job
