"""encrypt webhook secrets

Revision ID: 0016_encrypt_webhook_secrets
Revises: 0015_auth_sessions
Create Date: 2026-04-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0016_encrypt_webhook_secrets"
down_revision: Union[str, None] = "0015_auth_sessions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("webhook_subscriptions", sa.Column("secret_ciphertext", sa.Text(), nullable=True))
    op.add_column("webhook_subscriptions", sa.Column("secret_fingerprint", sa.Text(), nullable=True))
    op.add_column("webhook_subscriptions", sa.Column("previous_secret_ciphertext", sa.Text(), nullable=True))
    op.add_column("webhook_subscriptions", sa.Column("previous_secret_fingerprint", sa.Text(), nullable=True))
    op.add_column("webhook_subscriptions", sa.Column("previous_secret_expires_at", sa.DateTime(timezone=True), nullable=True))
    op.execute("UPDATE webhook_subscriptions SET secret_fingerprint = secret_hash, enabled = false WHERE secret_fingerprint IS NULL")
    with op.batch_alter_table("webhook_subscriptions") as batch_op:
        batch_op.alter_column("secret_fingerprint", nullable=False)
        batch_op.drop_column("secret_hash")


def downgrade() -> None:
    op.add_column("webhook_subscriptions", sa.Column("secret_hash", sa.Text(), nullable=True))
    op.execute("UPDATE webhook_subscriptions SET secret_hash = secret_fingerprint WHERE secret_hash IS NULL")
    with op.batch_alter_table("webhook_subscriptions") as batch_op:
        batch_op.alter_column("secret_hash", nullable=False)
        batch_op.drop_column("previous_secret_expires_at")
        batch_op.drop_column("previous_secret_fingerprint")
        batch_op.drop_column("previous_secret_ciphertext")
        batch_op.drop_column("secret_fingerprint")
        batch_op.drop_column("secret_ciphertext")
