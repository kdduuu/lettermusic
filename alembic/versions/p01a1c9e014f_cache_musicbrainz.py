"""Cache persistente e limitado de respostas do MusicBrainz."""

import sqlalchemy as sa
from alembic import op

revision = "p01a1c9e014f"
down_revision = "f11c3c9e014f"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "cache_musicbrainz",
        sa.Column("chave", sa.String(64), primary_key=True),
        sa.Column("resposta", sa.Text(), nullable=False),
        sa.Column("validade", sa.BigInteger(), nullable=False),
    )
    op.create_index("ix_cache_musicbrainz_validade", "cache_musicbrainz", ["validade"])


def downgrade():
    op.drop_index("ix_cache_musicbrainz_validade", table_name="cache_musicbrainz")
    op.drop_table("cache_musicbrainz")
