"""Garante posicoes unicas dentro de cada lista musical."""

from alembic import op

revision = "f11b2c9e014f"
down_revision = "f11a1c9e014f"
branch_labels = None
depends_on = None


def upgrade():
    # Falha sem alterar os dados se houver posicoes duplicadas preexistentes.
    op.create_unique_constraint(
        "uq_itens_lista_posicao", "itens_lista", ["lista_id", "posicao"]
    )


def downgrade():
    op.drop_constraint(
        "uq_itens_lista_posicao", "itens_lista", type_="unique"
    )
