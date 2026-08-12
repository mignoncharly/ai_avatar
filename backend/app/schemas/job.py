import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    type: str
    status: str
    resource_type: str | None
    resource_id: uuid.UUID | None
    payload: dict
    result: dict | None
    progress_step: str | None
    attempts: int
    failure_reason: str | None
    created_at: datetime
    updated_at: datetime


class JobEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    event_type: str
    message: str | None
    metadata_json: dict | None
    created_at: datetime
