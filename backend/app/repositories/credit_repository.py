import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.credit_transaction import CreditTransaction
from app.models.user import User


class CreditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(self, user_id: uuid.UUID, limit: int = 50, offset: int = 0) -> list[CreditTransaction]:
        statement = (
            select(CreditTransaction)
            .where(CreditTransaction.user_id == user_id)
            .order_by(CreditTransaction.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.execute(statement).scalars().all())

    def get_by_payment_intent(self, payment_intent_id: str) -> CreditTransaction | None:
        statement = select(CreditTransaction).where(
            CreditTransaction.stripe_payment_intent_id == payment_intent_id
        )
        return self.db.execute(statement).scalar_one_or_none()

    def add_credits(
        self,
        user: User,
        amount: int,
        source: str,
        resource_type: str | None = None,
        resource_id: uuid.UUID | None = None,
        stripe_payment_intent_id: str | None = None,
        metadata: dict | None = None,
    ) -> CreditTransaction:
        if amount <= 0:
            raise ValueError("Credit additions must be positive.")
        if stripe_payment_intent_id and self.get_by_payment_intent(stripe_payment_intent_id):
            return self.get_by_payment_intent(stripe_payment_intent_id)  # type: ignore[return-value]

        self.db.refresh(user)
        user.credits_balance += amount
        transaction = CreditTransaction(
            user_id=user.id,
            type="credit",
            amount=amount,
            balance_after=user.credits_balance,
            source=source,
            resource_type=resource_type,
            resource_id=resource_id,
            stripe_payment_intent_id=stripe_payment_intent_id,
            metadata_json=metadata,
        )
        self.db.add(user)
        self.db.add(transaction)
        self.db.commit()
        self.db.refresh(transaction)
        return transaction

    def deduct_credits(
        self,
        user: User,
        amount: int,
        source: str,
        resource_type: str | None = None,
        resource_id: uuid.UUID | None = None,
        metadata: dict | None = None,
    ) -> CreditTransaction:
        if amount <= 0:
            raise ValueError("Credit deductions must be positive.")
        self.db.refresh(user)
        user.credits_balance -= amount
        transaction = CreditTransaction(
            user_id=user.id,
            type="debit",
            amount=-amount,
            balance_after=user.credits_balance,
            source=source,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata_json=metadata,
        )
        self.db.add(user)
        self.db.add(transaction)
        self.db.commit()
        self.db.refresh(transaction)
        return transaction
