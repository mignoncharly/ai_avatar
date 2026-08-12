"""remove enterprise plan

Revision ID: 0011_remove_enterprise
Revises: 0010_advanced_saas_features
Create Date: 2026-04-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0011_remove_enterprise"
down_revision: Union[str, None] = "0010_advanced_saas_features"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(sa.text("UPDATE users SET plan = 'pro' WHERE plan = 'enterprise'"))
    op.execute(sa.text("UPDATE teams SET plan = 'pro' WHERE plan = 'enterprise'"))
    op.execute(sa.text("DELETE FROM plans WHERE code = 'enterprise'"))


def downgrade() -> None:
    pass
