import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AvatarCreateRequest(BaseModel):
    dataset_id: uuid.UUID
    name: str = Field(min_length=1, max_length=120)
    consent_video_url: str | None = Field(default=None, max_length=2048)
    consent_video_storage_key: str | None = Field(default=None, max_length=1024)


class AvatarConsentUploadUrlRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=3, max_length=120)
    size_bytes: int = Field(gt=0)


class AvatarConsentUploadUrlResponse(BaseModel):
    file_type: str = "consent_video"
    upload_url: str
    method: str = "PUT"
    headers: dict[str, str]
    storage_key: str
    expires_in_seconds: int


class AvatarRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    dataset_id: uuid.UUID
    name: str
    consent_video_storage_key: str | None
    heygen_avatar_id: str | None
    elevenlabs_voice_id: str | None
    status: str
    failure_reason: str | None
    created_at: datetime
    updated_at: datetime


class AvatarQueuedResponse(BaseModel):
    avatar: AvatarRead
    queued: bool
