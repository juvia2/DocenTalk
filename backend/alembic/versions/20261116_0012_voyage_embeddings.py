"""Switch embeddings to Voyage AI: VECTOR(1536) -> VECTOR(1024).

Old OpenAI vectors cannot be converted, so the rows are deleted and rebuilt with
scripts.build_chunks / build_artwork_embeddings / sync_chroma --reset.
"""

import sqlalchemy as sa
from alembic import op
from tidb_vector.sqlalchemy import VectorType

revision = "20261116_0012"
down_revision = "20261014_0011"
branch_labels = None
depends_on = None

TABLES = ("document_chunks", "artwork_embeddings")


def _resize(dimension: int) -> None:
    for table in TABLES:
        op.execute(f"DELETE FROM {table}")
        # TiDB does not change a vector column's dimension in place; drop and re-add on the empty table.
        op.drop_column(table, "embedding")
        # ADD COLUMN ... NOT NULL leaves a 0-dim origin default, and TiDB then fails every read of the column
        # ("vector has 0 dimensions"); add it nullable, then tighten.
        op.add_column(table, sa.Column("embedding", VectorType(dimension), nullable=True))
        op.alter_column(table, "embedding", existing_type=VectorType(dimension), nullable=False)


def upgrade():
    _resize(1024)


def downgrade():
    _resize(1536)
