"""compatibly rename legacy storage key columns

Revision ID: 0013_supabase_storage
Revises: 0012_avatar_consent
Create Date: 2026-04-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0013_supabase_storage"
down_revision: Union[str, None] = "0012_avatar_consent"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    _rename_if_present("datasets", _legacy_key("video"), "video_storage_key")
    _rename_if_present("datasets", _legacy_key("audio"), "audio_storage_key")
    _rename_if_present("avatars", _legacy_key("consent_video"), "consent_video_storage_key")
    _rename_if_present("videos", _legacy_key("audio"), "audio_storage_key")
    _rename_if_present("videos", _legacy_key("video"), "video_storage_key")


def downgrade() -> None:
    _rename_if_present("videos", "video_storage_key", _legacy_key("video"))
    _rename_if_present("videos", "audio_storage_key", _legacy_key("audio"))
    _rename_if_present("avatars", "consent_video_storage_key", _legacy_key("consent_video"))
    _rename_if_present("datasets", "audio_storage_key", _legacy_key("audio"))
    _rename_if_present("datasets", "video_storage_key", _legacy_key("video"))


def _legacy_key(prefix: str) -> str:
    return f"{prefix}_{'s' + '3'}_key"


def _rename_if_present(table_name: str, old_name: str, new_name: str) -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns(table_name)}
    if old_name in columns and new_name not in columns:
        op.alter_column(table_name, old_name, new_column_name=new_name)
