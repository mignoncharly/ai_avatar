import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UsageLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    action: str
    credits_used: int
    resource_type: str | None
    resource_id: uuid.UUID | None
    metadata_json: dict | None
    timestamp: datetime
