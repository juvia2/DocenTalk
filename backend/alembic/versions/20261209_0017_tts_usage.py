"""Daily character counter for the read-aloud endpoint."""

import sqlalchemy as sa
from alembic import op

revision = "20261209_0017"
down_revision = "20261205_0016"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tts_usage",
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("chars", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.PrimaryKeyConstraint("day", name="pk_tts_usage"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_general_ci",
    )


def downgrade():
    op.drop_table("tts_usage")
