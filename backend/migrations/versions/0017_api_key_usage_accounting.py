"""api key usage accounting

Revision ID: 0017_api_key_usage_accounting
Revises: 0016_encrypt_webhook_secrets
Create Date: 2026-04-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0017_api_key_usage"
down_revision: Union[str, None] = "0016_encrypt_webhook_secrets"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("api_keys", sa.Column("fingerprint", sa.String(length=16), nullable=False, server_default=""))
    op.add_column("api_keys", sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True))
    op.execute("UPDATE api_keys SET fingerprint = substr(key_hash, 1, 16) WHERE fingerprint = ''")
    with op.batch_alter_table("api_keys") as batch_op:
        batch_op.alter_column("fingerprint", server_default=None)
    op.create_table(
        "api_key_usage_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("api_key_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("endpoint", sa.String(length=120), nullable=False),
        sa.Column("units", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["api_key_id"], ["api_keys.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_api_key_usage_events_key", "api_key_usage_events", ["api_key_id"], unique=False)
    op.create_index("idx_api_key_usage_events_user", "api_key_usage_events", ["user_id"], unique=False)
    op.create_index("idx_api_key_usage_events_created", "api_key_usage_events", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_api_key_usage_events_created", table_name="api_key_usage_events")
    op.drop_index("idx_api_key_usage_events_user", table_name="api_key_usage_events")
    op.drop_index("idx_api_key_usage_events_key", table_name="api_key_usage_events")
    op.drop_table("api_key_usage_events")
    op.drop_column("api_keys", "last_used_at")
    op.drop_column("api_keys", "fingerprint")
