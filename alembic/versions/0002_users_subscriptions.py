"""Пользователи, подписки и курсы валют."""
import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("login", sa.String(32), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            server_default=sa.func.now(), nullable=False,
        ),
    )
    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "user_id", sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("period_months", sa.SmallInteger(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("last_day", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("remind_days", sa.SmallInteger(), nullable=False, server_default="3"),
        sa.CheckConstraint("amount > 0", name="ck_subscriptions_amount"),
        sa.CheckConstraint("period_months IN (1, 3, 12)", name="ck_subscriptions_period"),
        sa.CheckConstraint("remind_days BETWEEN 0 AND 30", name="ck_subscriptions_remind"),
    )
    op.create_index("ix_subscriptions_user_id", "subscriptions", ["user_id"])
    op.create_table(
        "rates",
        sa.Column(
            "user_id", sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True,
        ),
        sa.Column("code", sa.String(3), primary_key=True),
        sa.Column("rate", sa.Numeric(14, 4), nullable=False),
        sa.CheckConstraint("rate > 0", name="ck_rates_rate"),
    )


def downgrade() -> None:
    op.drop_table("rates")
    op.drop_index("ix_subscriptions_user_id", table_name="subscriptions")
    op.drop_table("subscriptions")
    op.drop_table("users")
