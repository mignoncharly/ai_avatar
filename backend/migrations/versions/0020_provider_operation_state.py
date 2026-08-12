"""provider operation state

Revision ID: 0020_provider_operation_state
Revises: 0019_account_protections
Create Date: 2026-04-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0020_provider_operation_state"
down_revision: Union[str, None] = "0019_account_protections"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("avatars", sa.Column("provider_state", sa.JSON(), nullable=True))
    op.add_column("videos", sa.Column("provider_state", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("videos", "provider_state")
    op.drop_column("avatars", "provider_state")
