import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Plan(Base):
    __tablename__ = "plans"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    monthly_price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    included_video_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    included_voice_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    included_avatar_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_resolution: Mapped[str] = mapped_column(String(50), nullable=False)
    watermark_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    rate_limit_rps: Mapped[int] = mapped_column(Integer, nullable=False)
    stripe_price_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
