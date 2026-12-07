"""English text columns for movements, artists and artworks (approved translations only)."""

import sqlalchemy as sa
from alembic import op

revision = "20261205_0016"
down_revision = "20261204_0015"
branch_labels = None
depends_on = None


def upgrade():
    # NULL 허용으로 추가한다. TiDB 에서 NOT NULL 열 추가가 문제였던 전례가 있다 (0012).
    op.add_column("art_movements", sa.Column("description_en", sa.Text()))
    op.add_column("artists", sa.Column("summary_en", sa.Text()))
    op.add_column("artworks", sa.Column("description_en", sa.Text()))


def downgrade():
    op.drop_column("artworks", "description_en")
    op.drop_column("artists", "summary_en")
    op.drop_column("art_movements", "description_en")
