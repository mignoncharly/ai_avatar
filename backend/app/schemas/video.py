import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class VideoCreateRequest(BaseModel):
    avatar_id: uuid.UUID
    input_type: Literal["topic", "script"]
    topic: str | None = Field(default=None, min_length=3, max_length=500)
    script: str | None = Field(default=None, min_length=10, max_length=5000)

    @model_validator(mode="after")
    def validate_input(self) -> "VideoCreateRequest":
        if self.input_type == "topic" and not self.topic:
            raise ValueError("topic is required when input_type is topic.")
        if self.input_type == "script" and not self.script:
            raise ValueError("script is required when input_type is script.")
        return self


class VideoEstimateRequest(BaseModel):
    input_type: Literal["topic", "script"]
    topic: str | None = Field(default=None, max_length=500)
    script: str | None = Field(default=None, max_length=5000)


class VideoEstimateResponse(BaseModel):
    estimated_credits: int


class VideoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    avatar_id: uuid.UUID
    input_type: str
    topic: str | None
    script: str
    audio_url: str | None
    audio_storage_key: str | None
    video_url: str | None
    video_storage_key: str | None
    heygen_video_id: str | None
    status: str
    credits_used: int
    failure_reason: str | None
    created_at: datetime
    updated_at: datetime


class VideoQueuedResponse(BaseModel):
    video: VideoRead
    queued: bool


class DownloadUrlResponse(BaseModel):
    download_url: str
    expires_in_seconds: int
