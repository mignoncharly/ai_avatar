import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.user import User
from app.repositories.avatar_repository import AvatarRepository
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.job_repository import JobRepository
from app.security.policies import ensure_active_entitlement, ensure_plan_allows_avatar
from app.security.ownership import ensure_owner
from app.schemas.avatar import (
    AvatarConsentUploadUrlRequest,
    AvatarConsentUploadUrlResponse,
    AvatarCreateRequest,
    AvatarQueuedResponse,
    AvatarRead,
)
from app.services.storage_service import UPLOAD_URL_EXPIRES_SECONDS, StorageService
from app.services.billing_service import BillingService
from app.workers.avatar_tasks import create_avatar_pipeline

router = APIRouter(prefix="/avatars", tags=["avatars"])


@router.post("/consent-upload-url", response_model=AvatarConsentUploadUrlResponse)
def create_consent_upload_url(
    payload: AvatarConsentUploadUrlRequest,
    current_user: User = Depends(get_current_user),
) -> AvatarConsentUploadUrlResponse:
    storage = StorageService()
    storage_key = storage.create_avatar_consent_key(current_user.id, payload.filename)
    upload_url = storage.create_signed_upload_url(
        storage_key=storage_key,
        content_type=payload.content_type,
        size_bytes=payload.size_bytes,
        file_type="consent_video",
    )
    return AvatarConsentUploadUrlResponse(
        upload_url=upload_url,
        headers={"Content-Type": payload.content_type},
        storage_key=storage_key,
        expires_in_seconds=UPLOAD_URL_EXPIRES_SECONDS,
    )


@router.post("", response_model=AvatarQueuedResponse, status_code=201)
def create_avatar(
    payload: AvatarCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AvatarQueuedResponse:
    dataset = ensure_owner(DatasetRepository(db).get_by_id(payload.dataset_id), current_user.id, "dataset")
    if dataset.validation_status != "valid":
        raise AppError("DATASET_NOT_VALID", "Dataset must pass validation before creating an avatar.", 409)

    storage_key = payload.consent_video_storage_key
    if storage_key:
        expected_prefix = f"user/{current_user.id}/avatar-consents/"
        if not storage_key.startswith(expected_prefix):
            raise AppError("CONSENT_VIDEO_FORBIDDEN", "Consent video does not belong to this user.", 403)
    elif not payload.consent_video_url:
        raise AppError("CONSENT_VIDEO_REQUIRED", "Upload or record a consent video before creating an avatar.", 422)

    billing = BillingService(db)
    current_user = billing.reconcile_user_entitlement(current_user)
    plans = {plan.code: plan for plan in billing.list_plans()}
    avatar_repository = AvatarRepository(db)
    ensure_plan_allows_avatar(current_user, avatar_repository.count_for_user(current_user.id), plans.get(current_user.plan))

    if storage_key:
        StorageService().verify_object_exists(storage_key)

    avatar = avatar_repository.create(
        current_user.id,
        dataset.id,
        payload.name,
        consent_video_storage_key=storage_key,
    )
    queued = _enqueue_avatar_pipeline(avatar.id, payload.consent_video_url, db)
    db.refresh(avatar)
    return AvatarQueuedResponse(avatar=avatar, queued=queued)


@router.get("", response_model=list[AvatarRead])
def list_avatars(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AvatarRead]:
    return AvatarRepository(db).list_for_user(current_user.id)


@router.get("/{avatar_id}", response_model=AvatarRead)
def get_avatar(
    avatar_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AvatarRead:
    avatar = ensure_owner(AvatarRepository(db).get_by_id(avatar_id), current_user.id, "avatar")
    return avatar


@router.post("/{avatar_id}/retry", response_model=AvatarQueuedResponse)
def retry_avatar(
    avatar_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AvatarQueuedResponse:
    repository = AvatarRepository(db)
    avatar = ensure_owner(repository.get_by_id(avatar_id), current_user.id, "avatar")
    if avatar.status != "failed":
        raise AppError("AVATAR_RETRY_NOT_ALLOWED", "Only failed avatars can be retried.", 409)

    current_user = BillingService(db).reconcile_user_entitlement(current_user)
    ensure_active_entitlement(current_user, "Avatar retry")
    repository.mark_processing(avatar)
    queued = _enqueue_avatar_pipeline(avatar.id, None, db)
    db.refresh(avatar)
    return AvatarQueuedResponse(avatar=avatar, queued=queued)


@router.delete("/{avatar_id}", status_code=204)
def delete_avatar(
    avatar_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    repository = AvatarRepository(db)
    avatar = ensure_owner(repository.get_by_id(avatar_id), current_user.id, "avatar")
    repository.delete(avatar)


def _enqueue_avatar_pipeline(avatar_id: uuid.UUID, consent_video_url: str | None, db: Session) -> bool:
    repository = AvatarRepository(db)
    avatar = repository.get_by_id(avatar_id)
    if avatar is None:
        raise AppError("AVATAR_NOT_FOUND", "Avatar was not found.", 404)

    try:
        job = JobRepository(db).create(
            user_id=avatar.user_id,
            job_type="avatar",
            resource_type="avatar",
            resource_id=avatar.id,
            payload={"avatar_id": str(avatar.id), "dataset_id": str(avatar.dataset_id)},
        )
        create_avatar_pipeline.delay(str(avatar_id), consent_video_url, str(job.id))
        return True
    except Exception as exc:
        if "job" in locals():
            JobRepository(db).mark_failed(job, f"Avatar creation could not be queued: {exc}")
        repository.mark_failed(avatar, f"Avatar creation could not be queued: {exc}")
        return False
