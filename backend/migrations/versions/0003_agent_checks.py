import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.create_table(
        "agent_checks",
        sa.Column("identity", sa.String(), primary_key=True),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("message", sa.String(), nullable=False),
        sa.Column("checked_at", sa.String(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("agent_checks")
