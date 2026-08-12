"""create job events

Revision ID: 0009_create_job_events
Revises: 0008_deploy_indexes
Create Date: 2026-04-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0009_create_job_events"
down_revision: Union[str, None] = "0008_deploy_indexes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "job_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=100), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_job_events_job_created", "job_events", ["job_id", "created_at"], unique=False)
    op.create_index("idx_job_events_event_type", "job_events", ["event_type"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_job_events_event_type", table_name="job_events")
    op.drop_index("idx_job_events_job_created", table_name="job_events")
    op.drop_table("job_events")
