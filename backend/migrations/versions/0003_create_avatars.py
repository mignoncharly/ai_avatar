"""create avatars table

Revision ID: 0003_create_avatars
Revises: 0002_create_datasets
Create Date: 2026-04-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_create_avatars"
down_revision: Union[str, None] = "0002_create_datasets"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "avatars",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("dataset_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("heygen_avatar_id", sa.String(length=255), nullable=True),
        sa.Column("elevenlabs_voice_id", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_avatars_user_id", "avatars", ["user_id"], unique=False)
    op.create_index("idx_avatars_status", "avatars", ["status"], unique=False)
    op.create_index("idx_avatars_dataset_id", "avatars", ["dataset_id"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_avatars_dataset_id", table_name="avatars")
    op.drop_index("idx_avatars_status", table_name="avatars")
    op.drop_index("idx_avatars_user_id", table_name="avatars")
    op.drop_table("avatars")
