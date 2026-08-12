"""create billing tables

Revision ID: 0006_create_billing_tables
Revises: 0005_create_jobs
Create Date: 2026-04-25
"""

from typing import Sequence, Union
import uuid
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa

revision: str = "0006_create_billing_tables"
down_revision: Union[str, None] = "0005_create_jobs"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    seeded_at = datetime.now(timezone.utc)
    op.create_table(
        "plans",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("monthly_price_cents", sa.Integer(), nullable=False),
        sa.Column("included_video_count", sa.Integer(), nullable=True),
        sa.Column("included_voice_minutes", sa.Integer(), nullable=True),
        sa.Column("included_avatar_count", sa.Integer(), nullable=True),
        sa.Column("max_resolution", sa.String(length=50), nullable=False),
        sa.Column("watermark_enabled", sa.Boolean(), nullable=False),
        sa.Column("rate_limit_rps", sa.Integer(), nullable=False),
        sa.Column("stripe_price_id", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("idx_plans_code", "plans", ["code"], unique=False)

    op.create_table(
        "billing_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("stripe_event_id", sa.String(length=255), nullable=False),
        sa.Column("type", sa.String(length=100), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("stripe_event_id"),
    )
    op.create_index("idx_billing_events_stripe_event_id", "billing_events", ["stripe_event_id"], unique=False)

    op.create_table(
        "credit_transactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("type", sa.String(length=50), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("balance_after", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column("resource_type", sa.String(length=50), nullable=True),
        sa.Column("resource_id", sa.Uuid(), nullable=True),
        sa.Column("stripe_payment_intent_id", sa.String(length=255), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_credit_transactions_user_id", "credit_transactions", ["user_id"], unique=False)
    op.create_index("idx_credit_transactions_created_at", "credit_transactions", ["created_at"], unique=False)

    op.bulk_insert(
        sa.table(
            "plans",
            sa.column("id", sa.Uuid()),
            sa.column("code", sa.String()),
            sa.column("name", sa.String()),
            sa.column("monthly_price_cents", sa.Integer()),
            sa.column("included_video_count", sa.Integer()),
            sa.column("included_voice_minutes", sa.Integer()),
            sa.column("included_avatar_count", sa.Integer()),
            sa.column("max_resolution", sa.String()),
            sa.column("watermark_enabled", sa.Boolean()),
            sa.column("rate_limit_rps", sa.Integer()),
            sa.column("stripe_price_id", sa.String()),
            sa.column("created_at", sa.DateTime(timezone=True)),
        ),
        [
            {
                "id": uuid.UUID("00000000-0000-0000-0000-000000000101"),
                "code": "free",
                "name": "Free",
                "monthly_price_cents": 0,
                "included_video_count": 0,
                "included_voice_minutes": 0,
                "included_avatar_count": 1,
                "max_resolution": "720p",
                "watermark_enabled": True,
                "rate_limit_rps": 1,
                "stripe_price_id": None,
                "created_at": seeded_at,
            },
            {
                "id": uuid.UUID("00000000-0000-0000-0000-000000000102"),
                "code": "starter",
                "name": "Starter",
                "monthly_price_cents": 1900,
                "included_video_count": 10,
                "included_voice_minutes": 30,
                "included_avatar_count": 2,
                "max_resolution": "720p",
                "watermark_enabled": True,
                "rate_limit_rps": 2,
                "stripe_price_id": None,
                "created_at": seeded_at,
            },
            {
                "id": uuid.UUID("00000000-0000-0000-0000-000000000103"),
                "code": "creator",
                "name": "Creator",
                "monthly_price_cents": 4900,
                "included_video_count": 40,
                "included_voice_minutes": 120,
                "included_avatar_count": 5,
                "max_resolution": "1080p",
                "watermark_enabled": False,
                "rate_limit_rps": 5,
                "stripe_price_id": None,
                "created_at": seeded_at,
            },
            {
                "id": uuid.UUID("00000000-0000-0000-0000-000000000104"),
                "code": "pro",
                "name": "Pro",
                "monthly_price_cents": 14900,
                "included_video_count": 150,
                "included_voice_minutes": 500,
                "included_avatar_count": 15,
                "max_resolution": "1080p",
                "watermark_enabled": False,
                "rate_limit_rps": 10,
                "stripe_price_id": None,
                "created_at": seeded_at,
            },
        ],
    )


def downgrade() -> None:
    op.drop_index("idx_credit_transactions_created_at", table_name="credit_transactions")
    op.drop_index("idx_credit_transactions_user_id", table_name="credit_transactions")
    op.drop_table("credit_transactions")
    op.drop_index("idx_billing_events_stripe_event_id", table_name="billing_events")
    op.drop_table("billing_events")
    op.drop_index("idx_plans_code", table_name="plans")
    op.drop_table("plans")
