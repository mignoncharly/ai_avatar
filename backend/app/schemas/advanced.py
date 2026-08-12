import uuid
from datetime import datetime

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field


class ScriptTemplateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    template: str = Field(min_length=3, max_length=5000)
    language: str | None = Field(default=None, max_length=50)
    is_public: bool = False


class ScriptTemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    template: str | None = Field(default=None, min_length=3, max_length=5000)
    language: str | None = Field(default=None, max_length=50)
    is_public: bool | None = None


class ScriptTemplateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID | None
    name: str
    description: str | None
    template: str
    language: str | None
    is_public: bool
    created_at: datetime


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class TeamMemberCreate(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    role: str = Field(pattern="^(admin|editor|viewer)$")


class TeamMemberUpdate(BaseModel):
    role: str = Field(pattern="^(admin|editor|viewer)$")


class TeamMemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    team_id: uuid.UUID
    user_id: uuid.UUID
    role: str
    created_at: datetime


class TeamRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    owner_user_id: uuid.UUID
    plan: str
    created_at: datetime
    members: list[TeamMemberRead] = []


class WebhookCreate(BaseModel):
    target_url: AnyHttpUrl
    events: list[str] = Field(min_length=1, max_length=20)


class WebhookRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    target_url: str
    secret_fingerprint: str
    previous_secret_fingerprint: str | None = None
    previous_secret_expires_at: datetime | None = None
    events: list[str]
    enabled: bool
    created_at: datetime


class WebhookCreateResponse(BaseModel):
    webhook: WebhookRead
    signing_secret: str


class WebhookDeliveryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    webhook_subscription_id: uuid.UUID
    user_id: uuid.UUID
    event_type: str
    payload: dict
    status: str
    attempt_count: int
    response_status_code: int | None
    next_retry_at: datetime | None
    last_attempt_at: datetime | None
    dead_letter_reason: str | None
    created_at: datetime
    updated_at: datetime


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class ApiKeyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    prefix: str
    fingerprint: str
    enabled: bool
    last_used_at: datetime | None
    created_at: datetime


class ApiKeyCreateResponse(BaseModel):
    api_key: ApiKeyRead
    token: str


class ApiKeyUsageEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    api_key_id: uuid.UUID
    user_id: uuid.UUID
    endpoint: str
    units: int
    created_at: datetime
