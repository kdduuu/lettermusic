"""Indices de leitura medidos no benchmark da F11.5."""

from alembic import op

revision = "f11c3c9e014f"
down_revision = "f11b2c9e014f"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index("ix_avaliacoes_obra", "avaliacoes", ["obra_id"])
    op.create_index("ix_reviews_obra_criada_id", "reviews", ["obra_id", "criada_em", "id"])
    op.create_index("ix_reviews_criada_id", "reviews", ["criada_em", "id"])
    op.create_index("ix_listas_usuario_criada_id", "listas_musicais", ["usuario_id", "criada_em", "id"])


def downgrade():
    op.drop_index("ix_listas_usuario_criada_id", table_name="listas_musicais")
    op.drop_index("ix_reviews_criada_id", table_name="reviews")
    op.drop_index("ix_reviews_obra_criada_id", table_name="reviews")
    op.drop_index("ix_avaliacoes_obra", table_name="avaliacoes")
