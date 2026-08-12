import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.user import User
from app.repositories.avatar_repository import AvatarRepository
from app.repositories.job_repository import JobRepository
from app.repositories.video_repository import VideoRepository
from app.schemas.video import (
    DownloadUrlResponse,
    VideoCreateRequest,
    VideoEstimateRequest,
    VideoEstimateResponse,
    VideoQueuedResponse,
    VideoRead,
)
from app.security.policies import ensure_active_entitlement, ensure_plan_allows_video
from app.services.credit_service import CreditService
from app.services.billing_service import BillingService
from app.services.storage_service import StorageService
from app.security.ownership import ensure_owner
from app.workers.video_tasks import generate_video_pipeline

router = APIRouter(prefix="/videos", tags=["videos"])


@router.post("", response_model=VideoQueuedResponse, status_code=201)
def create_video(
    payload: VideoCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VideoQueuedResponse:
    avatar = ensure_owner(AvatarRepository(db).get_by_id(payload.avatar_id), current_user.id, "avatar")
    if avatar.status != "ready":
        raise AppError("AVATAR_NOT_READY", "Avatar must be ready before generating videos.", 409)
    if not avatar.elevenlabs_voice_id or not avatar.heygen_avatar_id:
        raise AppError("AVATAR_PROVIDER_IDS_MISSING", "Avatar provider IDs are not ready.", 409)

    billing = BillingService(db)
    current_user = billing.reconcile_user_entitlement(current_user)
    plans = {plan.code: plan for plan in billing.list_plans()}
    video_repository = VideoRepository(db)
    ensure_plan_allows_video(
        current_user,
        video_repository.count_for_user_since(current_user.id, _current_month_start()),
        plans.get(current_user.plan),
    )

    input_text = payload.script if payload.input_type == "script" else payload.topic
    credits = CreditService(db).estimate_video_credits(input_text or "", payload.input_type)
    CreditService(db).require_credits(current_user, credits)

    video = video_repository.create(
        user_id=current_user.id,
        avatar_id=avatar.id,
        input_type=payload.input_type,
        topic=payload.topic,
        script=payload.script or "",
        credits_used=credits,
    )
    queued = _enqueue_video(video.id, db)
    db.refresh(video)
    return VideoQueuedResponse(video=video, queued=queued)


@router.post("/estimate-credits", response_model=VideoEstimateResponse)
def estimate_credits(payload: VideoEstimateRequest) -> VideoEstimateResponse:
    input_text = payload.script if payload.input_type == "script" else payload.topic
    return VideoEstimateResponse(
        estimated_credits=CreditService.estimate_video_credits(input_text or "", payload.input_type)
    )


@router.get("", response_model=list[VideoRead])
def list_videos(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[VideoRead]:
    return VideoRepository(db).list_for_user(current_user.id)


@router.get("/{video_id}", response_model=VideoRead)
def get_video(
    video_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VideoRead:
    video = ensure_owner(VideoRepository(db).get_by_id(video_id), current_user.id, "video")
    return video


@router.get("/{video_id}/download-url", response_model=DownloadUrlResponse)
def get_download_url(
    video_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DownloadUrlResponse:
    video = ensure_owner(VideoRepository(db).get_by_id(video_id), current_user.id, "video")
    if video.status != "done" or not video.video_storage_key:
        raise AppError("VIDEO_NOT_READY", "Video is not ready for download.", 409)

    expires = 900
    return DownloadUrlResponse(
        download_url=StorageService().create_signed_download_url(video.video_storage_key, expires),
        expires_in_seconds=expires,
    )


@router.post("/{video_id}/retry", response_model=VideoQueuedResponse)
def retry_video(
    video_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VideoQueuedResponse:
    repository = VideoRepository(db)
    video = ensure_owner(repository.get_by_id(video_id), current_user.id, "video")
    if video.status != "failed":
        raise AppError("VIDEO_RETRY_NOT_ALLOWED", "Only failed videos can be retried.", 409)

    current_user = BillingService(db).reconcile_user_entitlement(current_user)
    ensure_active_entitlement(current_user, "Video retry")
    CreditService(db).require_credits(current_user, video.credits_used)
    repository.mark_processing(video)
    queued = _enqueue_video(video.id, db)
    db.refresh(video)
    return VideoQueuedResponse(video=video, queued=queued)


def _enqueue_video(video_id: uuid.UUID, db: Session) -> bool:
    video = VideoRepository(db).get_by_id(video_id)
    if video is None:
        raise AppError("VIDEO_NOT_FOUND", "Video was not found.", 404)

    try:
        job = JobRepository(db).create(
            user_id=video.user_id,
            job_type="video",
            resource_type="video",
            resource_id=video.id,
            payload={"video_id": str(video.id), "avatar_id": str(video.avatar_id)},
        )
        generate_video_pipeline.delay(str(video_id), str(job.id))
        return True
    except Exception as exc:
        if "job" in locals():
            JobRepository(db).mark_failed(job, f"Video generation could not be queued: {exc}")
        VideoRepository(db).mark_failed(video, f"Video generation could not be queued: {exc}")
        return False


def _current_month_start() -> datetime:
    now = datetime.now(timezone.utc)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
