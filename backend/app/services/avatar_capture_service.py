import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.errors import AppError
from app.models.avatar_capture_session import AvatarCaptureSession
from app.models.user import User
from app.services.storage_service import UPLOAD_URL_EXPIRES_SECONDS, StorageService

CAPTURE_SESSION_EXPIRES_MINUTES = 30


class AvatarCaptureService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, user: User) -> tuple[AvatarCaptureSession, str, str]:
        token = secrets.token_urlsafe(32)
        session = AvatarCaptureSession(
            user_id=user.id,
            token_hash=self.hash_token(token),
            status="pending",
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=CAPTURE_SESSION_EXPIRES_MINUTES),
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        capture_url = self.build_capture_url(token)
        return session, token, capture_url

    def get_for_user(self, session_id: uuid.UUID, user: User) -> AvatarCaptureSession:
        session = self.db.get(AvatarCaptureSession, session_id)
        if session is None or session.user_id != user.id:
            raise AppError("CAPTURE_SESSION_NOT_FOUND", "Capture session was not found.", 404)
        self.refresh_expiry_status(session)
        return session

    def get_by_token(self, token: str) -> AvatarCaptureSession:
        statement = select(AvatarCaptureSession).where(AvatarCaptureSession.token_hash == self.hash_token(token))
        session = self.db.execute(statement).scalar_one_or_none()
        if session is None:
            raise AppError("CAPTURE_SESSION_NOT_FOUND", "Capture session was not found.", 404)
        self.refresh_expiry_status(session)
        if session.status == "expired":
            raise AppError("CAPTURE_SESSION_EXPIRED", "Capture link has expired. Start a new phone recording.", 410)
        return session

    def create_upload_url(
        self,
        token: str,
        filename: str,
        content_type: str,
        size_bytes: int,
    ) -> tuple[AvatarCaptureSession, str]:
        session = self.get_by_token(token)
        extension = StorageService._safe_extension(filename, default=".webm")
        storage_key = f"user/{session.user_id}/avatar-phone-captures/{session.id}/source{extension}"
        upload_url = StorageService().create_signed_upload_url(
            storage_key=storage_key,
            content_type=content_type,
            size_bytes=size_bytes,
            file_type="video",
        )
        session.status = "uploading"
        session.storage_key = storage_key
        session.filename = filename
        session.content_type = content_type
        session.size_bytes = size_bytes
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session, upload_url

    def complete_upload(self, token: str, storage_key: str) -> AvatarCaptureSession:
        session = self.get_by_token(token)
        if session.storage_key != storage_key:
            raise AppError("CAPTURE_STORAGE_KEY_MISMATCH", "Uploaded source video does not match this session.", 400)
        StorageService().verify_object_exists(storage_key)
        session.status = "uploaded"
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def refresh_expiry_status(self, session: AvatarCaptureSession) -> None:
        expires_at = session.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if session.status not in {"uploaded", "expired"} and expires_at < datetime.now(timezone.utc):
            session.status = "expired"
            self.db.add(session)
            self.db.commit()
            self.db.refresh(session)

    @staticmethod
    def hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @staticmethod
    def build_capture_url(token: str) -> str:
        frontend_url = str(settings.frontend_url).rstrip("/")
        return f"{frontend_url}/en/avatar-capture/{token}"
