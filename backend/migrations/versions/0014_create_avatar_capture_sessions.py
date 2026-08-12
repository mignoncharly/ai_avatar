"""create avatar capture sessions

Revision ID: 0014_avatar_capture
Revises: 0013_supabase_storage
Create Date: 2026-04-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0014_avatar_capture"
down_revision: Union[str, None] = "0013_supabase_storage"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "avatar_capture_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("storage_key", sa.Text(), nullable=True),
        sa.Column("filename", sa.String(length=255), nullable=True),
        sa.Column("content_type", sa.String(length=120), nullable=True),
        sa.Column("size_bytes", sa.Integer(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("idx_avatar_capture_sessions_user", "avatar_capture_sessions", ["user_id"], unique=False)
    op.create_index("idx_avatar_capture_sessions_status", "avatar_capture_sessions", ["status"], unique=False)
    op.create_index("idx_avatar_capture_sessions_expires_at", "avatar_capture_sessions", ["expires_at"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_avatar_capture_sessions_expires_at", table_name="avatar_capture_sessions")
    op.drop_index("idx_avatar_capture_sessions_status", table_name="avatar_capture_sessions")
    op.drop_index("idx_avatar_capture_sessions_user", table_name="avatar_capture_sessions")
    op.drop_table("avatar_capture_sessions")
