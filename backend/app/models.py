
from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def agora_utc() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Obra(Base):
    __tablename__ = "obras"

    id: Mapped[int] = mapped_column(primary_key=True)
    id_musicbrainz: Mapped[str] = mapped_column(String(36), unique=True)
    titulo: Mapped[str] = mapped_column(String(255))
    artista: Mapped[str | None] = mapped_column(String(255))
    tipo: Mapped[str | None] = mapped_column(String(30))
    data_lancamento: Mapped[str | None] = mapped_column(String(10))


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)
    nome_exibicao: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    email_confirmado: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    sessao_versao: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    bio: Mapped[str | None] = mapped_column(String(300))
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora_utc
    )


class ObraOuvida(Base):
    __tablename__ = "obras_ouvidas"
    __table_args__ = (
        UniqueConstraint(
            "usuario_id", "obra_id",
            name="uq_obras_ouvidas_usuario_obra"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE")
    )
    obra_id: Mapped[int] = mapped_column(
        ForeignKey("obras.id", ondelete="CASCADE")
    )
    marcada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora_utc
    )


class Escuta(Base):
    __tablename__ = "escutas"
    __table_args__ = (
        Index("ix_escutas_usuario_ouvida_em", "usuario_id", "ouvida_em"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE")
    )
    obra_id: Mapped[int] = mapped_column(
        ForeignKey("obras.id", ondelete="CASCADE")
    )
    ouvida_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora_utc
    )
    registrada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora_utc
    )


class Avaliacao(Base):
    __tablename__ = "avaliacoes"
    __table_args__ = (
        Index("ix_avaliacoes_obra", "obra_id"),
        UniqueConstraint(
            "usuario_id", "obra_id",
            name="uq_avaliacoes_usuario_obra"
        ),
        CheckConstraint(
            "nota_passos BETWEEN 1 AND 10",
            name="ck_avaliacoes_nota_passos"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE")
    )
    obra_id: Mapped[int] = mapped_column(
        ForeignKey("obras.id", ondelete="CASCADE")
    )
    nota_passos: Mapped[int]
    criada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora_utc
    )
    atualizada_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        Index("ix_reviews_obra_criada_id", "obra_id", "criada_em", "id"),
        Index("ix_reviews_criada_id", "criada_em", "id"),
        UniqueConstraint(
            "usuario_id", "obra_id",
            name="uq_reviews_usuario_obra"
        ),
        CheckConstraint(
            "length(trim(texto)) > 0",
            name="ck_reviews_texto_nao_vazio"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE")
    )
    obra_id: Mapped[int] = mapped_column(
        ForeignKey("obras.id", ondelete="CASCADE")
    )
    texto: Mapped[str] = mapped_column(Text)
    criada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora_utc
    )
    atualizada_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )


# -----------------------------------------
# SPRINT 04 - BIBLIOTECA PESSOAL
# -----------------------------------------


class Favorito(Base):
    """Obra adicionada aos favoritos do usuario."""

    __tablename__ = "favoritos"
    __table_args__ = (
        UniqueConstraint(
            "usuario_id", "obra_id",
            name="uq_favoritos_usuario_obra"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE")
    )
    obra_id: Mapped[int] = mapped_column(
        ForeignKey("obras.id", ondelete="CASCADE")
    )
    adicionado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora_utc
    )


class QueroOuvir(Base):
    """Obra salva para ouvir futuramente."""

    __tablename__ = "quero_ouvir"
    __table_args__ = (
        UniqueConstraint(
            "usuario_id", "obra_id",
            name="uq_quero_ouvir_usuario_obra"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE")
    )
    obra_id: Mapped[int] = mapped_column(
        ForeignKey("obras.id", ondelete="CASCADE")
    )
    adicionado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora_utc
    )


# -----------------------------------------
# SPRINT 05 - LISTAS MUSICAIS
# -----------------------------------------


class ListaMusical(Base):
    """Lista de albuns criada por um usuario."""

    __tablename__ = "listas_musicais"
    __table_args__ = (
        Index("ix_listas_usuario_criada_id", "usuario_id", "criada_em", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE")
    )

    titulo: Mapped[str] = mapped_column(String(120))

    descricao: Mapped[str | None] = mapped_column(Text)

    publica: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    criada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=agora_utc,
    )

    atualizada_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )


class ItemLista(Base):
    """Uma obra musical adicionada a uma lista."""

    __tablename__ = "itens_lista"

    __table_args__ = (
        UniqueConstraint(
            "lista_id", "obra_id",
            name="uq_itens_lista_obra",
        ),
        UniqueConstraint(
            "lista_id", "posicao",
            name="uq_itens_lista_posicao",
        ),
        CheckConstraint(
            "posicao > 0",
            name="ck_itens_lista_posicao",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    lista_id: Mapped[int] = mapped_column(
        ForeignKey(
            "listas_musicais.id",
            ondelete="CASCADE",
        )
    )

    obra_id: Mapped[int] = mapped_column(
        ForeignKey("obras.id", ondelete="CASCADE")
    )

    posicao: Mapped[int]

    adicionado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=agora_utc,
    )


class TokenConta(Base):
    """Token temporario de recuperacao ou verificacao."""

    __tablename__ = "tokens_conta"

    id: Mapped[int] = mapped_column(primary_key=True)

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    finalidade: Mapped[str] = mapped_column(
        String(20), nullable=False,
    )

    token_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True,
    )

    expira_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )

    usado_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora_utc,
    )


class FavoritoPerfil(Base):
    """Selecao publica e ordenada, independente da biblioteca privada."""

    __tablename__ = "favoritos_perfil"
    __table_args__ = (
        UniqueConstraint("usuario_id", "obra_id", name="uq_favoritos_perfil_obra"),
        CheckConstraint("posicao BETWEEN 1 AND 4", name="ck_favoritos_perfil_posicao"),
    )

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True,
    )
    posicao: Mapped[int] = mapped_column(Integer, primary_key=True)
    obra_id: Mapped[int] = mapped_column(
        ForeignKey("obras.id", ondelete="CASCADE")
    )


class LimiteRequisicao(Base):
    """Contador compartilhado de uma janela de limitacao."""

    __tablename__ = "limites_requisicoes"
    __table_args__ = (
        Index("ix_limites_requisicoes_expira_em", "expira_em"),
        CheckConstraint("quantidade > 0", name="ck_limites_requisicoes_quantidade"),
    )

    chave: Mapped[str] = mapped_column(String(64), primary_key=True)
    quantidade: Mapped[int] = mapped_column(Integer, nullable=False)
    expira_em: Mapped[int] = mapped_column(BigInteger, nullable=False)


class CacheMusicBrainz(Base):
    """Respostas temporarias da API externa, independentes de Obra."""

    __tablename__ = "cache_musicbrainz"
    __table_args__ = (
        Index("ix_cache_musicbrainz_validade", "validade"),
    )

    chave: Mapped[str] = mapped_column(String(64), primary_key=True)
    resposta: Mapped[str] = mapped_column(Text, nullable=False)
    validade: Mapped[int] = mapped_column(BigInteger, nullable=False)
