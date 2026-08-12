import math
import uuid

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.user import User
from app.repositories.credit_repository import CreditRepository


class CreditService:
    def __init__(self, db: Session | None) -> None:
        self.db = db

    @staticmethod
    def estimate_video_credits(script_or_topic: str, input_type: str) -> int:
        text_length = max(len(script_or_topic.strip()), 1)
        estimated_minutes = max(1, math.ceil(text_length / 900))
        base_video_credits = 3 if input_type == "script" else 4
        return base_video_credits + estimated_minutes

    def require_credits(self, user: User, credits: int) -> None:
        if user.credits_balance < credits:
            raise AppError("INSUFFICIENT_CREDITS", "You do not have enough credits for this action.", 402)

    def deduct_credits(
        self,
        user: User,
        credits: int,
        resource_type: str | None = None,
        resource_id: uuid.UUID | None = None,
        metadata: dict | None = None,
    ) -> User:
        if self.db is None:
            raise RuntimeError("Database session is required to deduct credits.")
        self.db.refresh(user)
        self.require_credits(user, credits)
        CreditRepository(self.db).deduct_credits(
            user=user,
            amount=credits,
            source="video_generation",
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata,
        )
        return user
