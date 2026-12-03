"""Guest users, exhibition info columns, exhibition records, visits and reviews."""

import sqlalchemy as sa
from alembic import op

revision = "20261204_0015"
down_revision = "20261203_0014"
branch_labels = None
depends_on = None

OPTIONS = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_general_ci"}
NOW = sa.text("CURRENT_TIMESTAMP")
NOW_ON_UPDATE = sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")


def upgrade():
    # UNIQUE(uq_users_email) stays; MySQL/TiDB allow many NULLs under UNIQUE.
    op.alter_column("users", "email", existing_type=sa.String(255), nullable=True)
    op.add_column(
        "users",
        sa.Column("is_guest", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column("exhibitions", sa.Column("organizer", sa.String(255)))
    op.add_column("exhibitions", sa.Column("poster", sa.String(255)))
    op.add_column("exhibitions", sa.Column("poster_credit", sa.String(255)))
    op.create_table(
        "exhibition_records",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("organizer", sa.String(255)),
        sa.Column("venue_name", sa.String(255)),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=NOW_ON_UPDATE),
        sa.PrimaryKeyConstraint("id", name="pk_exhibition_records"),
        sa.UniqueConstraint("slug", name="uq_exhibition_records_slug"),
        **OPTIONS,
    )
    op.create_table(
        "exhibition_visits",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("exhibition_slug", sa.String(120), nullable=False),
        sa.Column("visited_on", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_exhibition_visits"),
        sa.UniqueConstraint("user_id", "exhibition_slug", "visited_on", name="uq_exhibition_visit"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_exhibition_visits_user", ondelete="CASCADE"
        ),
        **OPTIONS,
    )
    op.create_table(
        "exhibition_reviews",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("exhibition_slug", sa.String(120), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=NOW_ON_UPDATE),
        sa.PrimaryKeyConstraint("id", name="pk_exhibition_reviews"),
        sa.UniqueConstraint("user_id", "exhibition_slug", name="uq_exhibition_review"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_exhibition_reviews_user", ondelete="CASCADE"
        ),
        **OPTIONS,
    )
    op.create_index(
        "idx_exhibition_reviews_slug_id", "exhibition_reviews", ["exhibition_slug", "id"]
    )


def downgrade():
    op.drop_table("exhibition_reviews")
    op.drop_table("exhibition_visits")
    op.drop_table("exhibition_records")
    op.drop_column("exhibitions", "poster_credit")
    op.drop_column("exhibitions", "poster")
    op.drop_column("exhibitions", "organizer")
    op.drop_column("users", "is_guest")
    # Fails if guest rows with NULL email exist; delete them first.
    op.alter_column("users", "email", existing_type=sa.String(255), nullable=False)
