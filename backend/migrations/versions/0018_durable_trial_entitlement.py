"""durable trial entitlement

Revision ID: 0018_durable_trial_entitlement
Revises: 0017_api_key_usage
Create Date: 2026-04-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0018_durable_trial_entitlement"
down_revision: Union[str, None] = "0017_api_key_usage"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("stripe_subscription_id", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("trial_started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("trial_ends_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("trial_used_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("idx_users_stripe_subscription_id", "users", ["stripe_subscription_id"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_users_stripe_subscription_id", table_name="users")
    op.drop_column("users", "trial_used_at")
    op.drop_column("users", "trial_ends_at")
    op.drop_column("users", "trial_started_at")
    op.drop_column("users", "stripe_subscription_id")
