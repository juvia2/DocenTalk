"""Exhibition venue location (on-site gate) and promo artworks."""

import sqlalchemy as sa
from alembic import op

revision = "20261203_0014"
down_revision = "20261201_0013"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("exhibitions", sa.Column("venue_lat", sa.Double()))
    op.add_column("exhibitions", sa.Column("venue_lng", sa.Double()))
    op.add_column(
        "exhibitions",
        sa.Column("venue_radius_m", sa.Integer(), nullable=False, server_default=sa.text("300")),
    )
    op.add_column(
        "exhibition_artworks",
        sa.Column("is_promo", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )


def downgrade():
    op.drop_column("exhibition_artworks", "is_promo")
    op.drop_column("exhibitions", "venue_radius_m")
    op.drop_column("exhibitions", "venue_lng")
    op.drop_column("exhibitions", "venue_lat")
