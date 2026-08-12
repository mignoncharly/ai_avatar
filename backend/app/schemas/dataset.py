import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


DatasetFileType = Literal["video", "audio"]


class DatasetCreateRequest(BaseModel):
    video_filename: str = Field(min_length=1, max_length=255)
    audio_filename: str = Field(min_length=1, max_length=255)
    video_storage_key: str | None = Field(default=None, max_length=1024)


class DatasetUploadUrlRequest(BaseModel):
    file_type: DatasetFileType
    content_type: str = Field(min_length=3, max_length=120)
    size_bytes: int = Field(gt=0)


class DatasetUploadUrlResponse(BaseModel):
    file_type: DatasetFileType
    upload_url: str
    method: Literal["PUT"] = "PUT"
    headers: dict[str, str]
    storage_key: str
    expires_in_seconds: int


class DatasetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    video_url: str
    audio_url: str
    video_storage_key: str
    audio_storage_key: str
    validation_status: str
    validation_report: dict | None
    created_at: datetime
    updated_at: datetime


class DatasetValidationQueuedResponse(BaseModel):
    dataset: DatasetRead
    queued: bool
