import os
from functools import lru_cache
from pathlib import Path

import certifi
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool


RAIZ_PROJETO = Path(__file__).resolve().parents[2]
load_dotenv(RAIZ_PROJETO / ".env")

HOSTS_LOCAIS = {"localhost", "127.0.0.1", "::1"}


def _ambiente():
    ambiente = os.getenv("LETTERMUSIC_ENV", "development")
    if ambiente not in {"development", "production"}:
        raise ValueError("LETTERMUSIC_ENV deve ser development ou production.")
    return ambiente


def _endereco_local():
    if any(os.getenv(chave) for chave in (
        "LETTERMUSIC_DATABASE_URL", "LETTERMUSIC_MIGRATION_DATABASE_URL"
    )):
        raise ValueError("URLs de producao exigem LETTERMUSIC_ENV=production.")

    usuario = os.getenv("DB_USER")
    senha = os.getenv("DB_PASSWORD")
    nome_banco = os.getenv("DB_NAME")
    host = os.getenv("DB_HOST", "localhost")

    if not all([usuario, senha, nome_banco]):
        raise ValueError("Configuracoes do banco incompletas no .env")
    if host not in HOSTS_LOCAIS:
        raise ValueError("Desenvolvimento exige um PostgreSQL local.")

    return URL.create(
        "postgresql+psycopg",
        username=usuario,
        password=senha,
        host=host,
        port=int(os.getenv("DB_PORT", "5432")),
        database=nome_banco,
    )


def _endereco_producao(migracao):
    chave = (
        "LETTERMUSIC_MIGRATION_DATABASE_URL" if migracao
        else "LETTERMUSIC_DATABASE_URL"
    )
    valor = os.getenv(chave)
    if not valor:
        raise ValueError(f"Variavel obrigatoria em producao: {chave}.")

    try:
        url = make_url(valor)
        host = url.host or ""
        porta = url.port
    except (ArgumentError, ValueError, TypeError):
        raise ValueError(f"URL invalida em {chave}.") from None

    usuario = "neondb_owner" if migracao else "lettermusic_app"
    pooler = host.split(".")[0].endswith("-pooler")

    if (
        url.drivername not in {"postgresql", "postgresql+psycopg"}
        or not host.endswith(".neon.tech")
        or not host.startswith("ep-")
        or porta not in {None, 5432}
        or url.database != "neondb"
        or url.username != usuario
        or pooler == migracao
        or not url.password
    ):
        raise ValueError(f"Destino ou usuario inesperado em {chave}.")

    # Nao aceitar parametros que possam sobrescrever host, usuario ou TLS.
    if (
        set(url.query) - {"sslmode", "channel_binding"}
        or url.query.get("sslmode", "require") not in {"require", "verify-full"}
        or url.query.get("channel_binding", "require") != "require"
    ):
        raise ValueError(f"Parametros de conexao inesperados em {chave}.")

    return url.set(drivername="postgresql+psycopg", query={})


def criar_motor(*, migracao=False):
    if _ambiente() == "development":
        return create_engine(_endereco_local())

    endereco = _endereco_producao(migracao)
    opcoes = {
        "sslmode": "verify-full",
        "sslrootcert": certifi.where(),
        "channel_binding": "require",
        "connect_timeout": 10,
    }

    if migracao:
        return create_engine(endereco, connect_args=opcoes, poolclass=NullPool)

    # PgBouncer do Neon: conexoes limitadas e sem prepared statements automaticos.
    opcoes["prepare_threshold"] = None
    return create_engine(
        endereco,
        connect_args=opcoes,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=2,
        pool_timeout=10,
    )


@lru_cache(maxsize=1)
def obter_motor():
    return criar_motor()


def obter_sessao():
    with Session(obter_motor()) as sessao:
        yield sessao
