"""add avatar consent video key

Revision ID: 0012_avatar_consent
Revises: 0011_remove_enterprise
Create Date: 2026-04-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0012_avatar_consent"
down_revision: Union[str, None] = "0011_remove_enterprise"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("avatars", sa.Column("consent_video_storage_key", sa.String(length=1024), nullable=True))


def downgrade() -> None:
    op.drop_column("avatars", "consent_video_storage_key")
