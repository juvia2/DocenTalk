"""Exhibitions and their ordered artworks."""

import sqlalchemy as sa
from alembic import op

revision = "20261201_0013"
down_revision = "20261116_0012"
branch_labels = None
depends_on = None

OPTIONS = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_general_ci"}


def upgrade():
    op.create_table(
        "exhibitions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("venue_name", sa.String(255)),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("summary", sa.Text()),
        sa.Column("official_url", sa.String(1024)),
        sa.Column("is_sample", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_exhibitions"),
        sa.UniqueConstraint("slug", name="uq_exhibitions_slug"),
        **OPTIONS,
    )
    op.create_index("idx_exhibitions_period", "exhibitions", ["start_date", "end_date"])
    op.create_table(
        "exhibition_artworks",
        sa.Column("exhibition_id", sa.BigInteger(), nullable=False),
        sa.Column("artwork_id", sa.BigInteger(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("show_from", sa.Date()),
        sa.Column("show_until", sa.Date()),
        sa.ForeignKeyConstraint(
            ["exhibition_id"], ["exhibitions.id"],
            name="fk_exhibition_artworks_exhibition", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["artwork_id"], ["artworks.id"],
            name="fk_exhibition_artworks_artwork", ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("exhibition_id", "artwork_id", name="pk_exhibition_artworks"),
        **OPTIONS,
    )


def downgrade():
    op.drop_table("exhibition_artworks")
    op.drop_table("exhibitions")
