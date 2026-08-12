"""create datasets table

Revision ID: 0002_create_datasets
Revises: 0001_create_users
Create Date: 2026-04-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_create_datasets"
down_revision: Union[str, None] = "0001_create_users"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "datasets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("video_url", sa.Text(), nullable=False),
        sa.Column("audio_url", sa.Text(), nullable=False),
        sa.Column("video_storage_key", sa.Text(), nullable=False),
        sa.Column("audio_storage_key", sa.Text(), nullable=False),
        sa.Column("validation_status", sa.String(length=50), nullable=False),
        sa.Column("validation_report", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_datasets_user_id", "datasets", ["user_id"], unique=False)
    op.create_index("idx_datasets_validation_status", "datasets", ["validation_status"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_datasets_validation_status", table_name="datasets")
    op.drop_index("idx_datasets_user_id", table_name="datasets")
    op.drop_table("datasets")
