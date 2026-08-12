"""add deployment query indexes

Revision ID: 0008_deploy_indexes
Revises: 0007_create_audit_logs
Create Date: 2026-04-25
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0008_deploy_indexes"
down_revision: Union[str, None] = "0007_create_audit_logs"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("idx_datasets_user_validation_created", "datasets", ["user_id", "validation_status", "created_at"], unique=False)
    op.create_index("idx_avatars_user_status_created", "avatars", ["user_id", "status", "created_at"], unique=False)
    op.create_index("idx_videos_user_status_created", "videos", ["user_id", "status", "created_at"], unique=False)
    op.create_index("idx_usage_logs_user_timestamp", "usage_logs", ["user_id", "timestamp"], unique=False)
    op.create_index("idx_jobs_user_status_created", "jobs", ["user_id", "status", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_jobs_user_status_created", table_name="jobs")
    op.drop_index("idx_usage_logs_user_timestamp", table_name="usage_logs")
    op.drop_index("idx_videos_user_status_created", table_name="videos")
    op.drop_index("idx_avatars_user_status_created", table_name="avatars")
    op.drop_index("idx_datasets_user_validation_created", table_name="datasets")
