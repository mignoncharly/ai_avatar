import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AvatarCaptureSessionCreateResponse(BaseModel):
    id: uuid.UUID
    token: str
    capture_url: str
    status: str
    expires_at: datetime


class AvatarCaptureSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: str
    storage_key: str | None
    filename: str | None
    content_type: str | None
    size_bytes: int | None
    expires_at: datetime
    created_at: datetime
    updated_at: datetime


class PublicAvatarCaptureSessionRead(BaseModel):
    status: str
    expires_at: datetime


class AvatarCaptureUploadUrlRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=3, max_length=120)
    size_bytes: int = Field(gt=0)


class AvatarCaptureUploadUrlResponse(BaseModel):
    upload_url: str
    method: Literal["PUT"] = "PUT"
    headers: dict[str, str]
    storage_key: str
    expires_in_seconds: int


class AvatarCaptureCompleteRequest(BaseModel):
    storage_key: str = Field(min_length=1, max_length=1024)
