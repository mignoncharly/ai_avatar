import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.avatar_capture import (
    AvatarCaptureCompleteRequest,
    AvatarCaptureSessionCreateResponse,
    AvatarCaptureSessionRead,
    AvatarCaptureUploadUrlRequest,
    AvatarCaptureUploadUrlResponse,
    PublicAvatarCaptureSessionRead,
)
from app.services.avatar_capture_service import AvatarCaptureService
from app.services.storage_service import UPLOAD_URL_EXPIRES_SECONDS

router = APIRouter(prefix="/avatar-capture-sessions", tags=["avatar-capture-sessions"])


@router.post("", response_model=AvatarCaptureSessionCreateResponse, status_code=201)
def create_capture_session(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AvatarCaptureSessionCreateResponse:
    session, token, capture_url = AvatarCaptureService(db).create(current_user)
    return AvatarCaptureSessionCreateResponse(
        id=session.id,
        token=token,
        capture_url=capture_url,
        status=session.status,
        expires_at=session.expires_at,
    )


@router.get("/{session_id}", response_model=AvatarCaptureSessionRead)
def get_capture_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AvatarCaptureSessionRead:
    return AvatarCaptureService(db).get_for_user(session_id, current_user)


@router.get("/public/{token}", response_model=PublicAvatarCaptureSessionRead)
def get_public_capture_session(token: str, db: Session = Depends(get_db)) -> PublicAvatarCaptureSessionRead:
    session = AvatarCaptureService(db).get_by_token(token)
    return PublicAvatarCaptureSessionRead(status=session.status, expires_at=session.expires_at)


@router.post("/public/{token}/upload-url", response_model=AvatarCaptureUploadUrlResponse)
def create_public_capture_upload_url(
    token: str,
    payload: AvatarCaptureUploadUrlRequest,
    db: Session = Depends(get_db),
) -> AvatarCaptureUploadUrlResponse:
    session, upload_url = AvatarCaptureService(db).create_upload_url(
        token=token,
        filename=payload.filename,
        content_type=payload.content_type,
        size_bytes=payload.size_bytes,
    )
    return AvatarCaptureUploadUrlResponse(
        upload_url=upload_url,
        headers={"Content-Type": payload.content_type},
        storage_key=session.storage_key or "",
        expires_in_seconds=UPLOAD_URL_EXPIRES_SECONDS,
    )


@router.post("/public/{token}/complete", response_model=PublicAvatarCaptureSessionRead)
def complete_public_capture_upload(
    token: str,
    payload: AvatarCaptureCompleteRequest,
    db: Session = Depends(get_db),
) -> PublicAvatarCaptureSessionRead:
    session = AvatarCaptureService(db).complete_upload(token, payload.storage_key)
    return PublicAvatarCaptureSessionRead(status=session.status, expires_at=session.expires_at)
