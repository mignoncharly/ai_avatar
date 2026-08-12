import uuid
import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.user import User
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.job_repository import JobRepository
from app.security.ownership import ensure_owner
from app.schemas.dataset import (
    DatasetCreateRequest,
    DatasetRead,
    DatasetUploadUrlRequest,
    DatasetUploadUrlResponse,
    DatasetValidationQueuedResponse,
)
from app.services.storage_service import UPLOAD_URL_EXPIRES_SECONDS, StorageService
from app.services.safe_errors import log_external_exception
from app.workers.dataset_tasks import validate_dataset_task

router = APIRouter(prefix="/datasets", tags=["datasets"])
logger = logging.getLogger(__name__)


@router.post("", response_model=DatasetRead, status_code=201)
def create_dataset(
    payload: DatasetCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetRead:
    storage = StorageService()
    dataset_id = uuid.uuid4()
    generated_video_key, audio_key = storage.create_dataset_keys(
        user_id=current_user.id,
        dataset_id=dataset_id,
        video_filename=payload.video_filename,
        audio_filename=payload.audio_filename,
    )
    video_key = payload.video_storage_key or generated_video_key
    if payload.video_storage_key:
        expected_prefix = f"user/{current_user.id}/avatar-phone-captures/"
        if not payload.video_storage_key.startswith(expected_prefix):
            raise AppError("VIDEO_STORAGE_KEY_FORBIDDEN", "Source video does not belong to this user.", 403)
    dataset = DatasetRepository(db).create(
        dataset_id=dataset_id,
        user_id=current_user.id,
        video_storage_key=video_key,
        audio_storage_key=audio_key,
        bucket=storage.bucket or "unconfigured",
    )
    return dataset


@router.get("", response_model=list[DatasetRead])
def list_datasets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DatasetRead]:
    return DatasetRepository(db).list_for_user(current_user.id)


@router.get("/{dataset_id}", response_model=DatasetRead)
def get_dataset(
    dataset_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetRead:
    dataset = ensure_owner(DatasetRepository(db).get_by_id(dataset_id), current_user.id, "dataset")
    return dataset


@router.post("/{dataset_id}/upload-url", response_model=DatasetUploadUrlResponse)
def create_upload_url(
    dataset_id: uuid.UUID,
    payload: DatasetUploadUrlRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetUploadUrlResponse:
    dataset = ensure_owner(DatasetRepository(db).get_by_id(dataset_id), current_user.id, "dataset")

    storage_key = dataset.video_storage_key if payload.file_type == "video" else dataset.audio_storage_key
    upload_url = StorageService().create_signed_upload_url(
        storage_key=storage_key,
        content_type=payload.content_type,
        size_bytes=payload.size_bytes,
        file_type=payload.file_type,
    )

    return DatasetUploadUrlResponse(
        file_type=payload.file_type,
        upload_url=upload_url,
        headers={"Content-Type": payload.content_type},
        storage_key=storage_key,
        expires_in_seconds=UPLOAD_URL_EXPIRES_SECONDS,
    )


@router.post("/{dataset_id}/complete-upload", response_model=DatasetValidationQueuedResponse)
def complete_upload(
    dataset_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetValidationQueuedResponse:
    return _queue_validation(dataset_id, current_user, db)


@router.post("/{dataset_id}/validate", response_model=DatasetValidationQueuedResponse)
def validate_dataset(
    dataset_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetValidationQueuedResponse:
    return _queue_validation(dataset_id, current_user, db)


def _queue_validation(dataset_id: uuid.UUID, current_user: User, db: Session) -> DatasetValidationQueuedResponse:
    repository = DatasetRepository(db)
    dataset = ensure_owner(repository.get_by_id(dataset_id), current_user.id, "dataset")
    storage = StorageService()
    storage.verify_object_exists(dataset.video_storage_key)
    storage.verify_object_exists(dataset.audio_storage_key)

    repository.update_validation(dataset, "queued", None)
    job = JobRepository(db).create(
        user_id=current_user.id,
        job_type="dataset_validation",
        resource_type="dataset",
        resource_id=dataset.id,
        payload={"dataset_id": str(dataset.id)},
    )
    try:
        validate_dataset_task.delay(str(dataset.id), str(job.id))
        queued = True
    except Exception as exc:
        log_external_exception(logger, "dataset validation could not be queued", exc, dataset_id=str(dataset.id), job_id=str(job.id))
        JobRepository(db).mark_failed(job, "Dataset validation could not be queued.")
        repository.update_validation(
            dataset,
            "pending",
            {"message": "Dataset upload was completed, but validation could not be queued."},
        )
        queued = False

    return DatasetValidationQueuedResponse(dataset=dataset, queued=queued)
