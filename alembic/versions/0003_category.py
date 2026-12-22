"""Категория подписки."""
import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "subscriptions",
        sa.Column("category", sa.String(32), nullable=False, server_default="Другое"),
    )


def downgrade() -> None:
    op.drop_column("subscriptions", "category")
