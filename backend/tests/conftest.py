
import os

import pytest
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


# -----------------------------------------
# DADOS FICTICIOS DO MUSICBRAINZ
# -----------------------------------------


OBRAS_SIMULADAS = {
    "b1392450-e666-3926-a536-22c65f834433": {
        "id_musicbrainz": "b1392450-e666-3926-a536-22c65f834433",
        "titulo": "OK Computer",
        "artista": "Radiohead",
        "tipo": "Album",
        "data_lancamento": "1997-05-21",
    },
    "00000000-0000-0000-0000-000000000001": {
        "id_musicbrainz": "00000000-0000-0000-0000-000000000001",
        "titulo": "Disco A",
        "artista": "Artista A",
        "tipo": "Album",
        "data_lancamento": None,
    },
    "00000000-0000-0000-0000-000000000002": {
        "id_musicbrainz": "00000000-0000-0000-0000-000000000002",
        "titulo": "Disco B",
        "artista": "Artista B",
        "tipo": "Album",
        "data_lancamento": None,
    },
    "00000000-0000-0000-0000-000000000003": {
        "id_musicbrainz": "00000000-0000-0000-0000-000000000003",
        "titulo": "Disco C",
        "artista": "Artista C",
        "tipo": "Album",
        "data_lancamento": None,
    },
}


# -----------------------------------------
# SIMULACAO DO SERVICO EXTERNO
# -----------------------------------------


@pytest.fixture(autouse=True)
def simular_musicbrainz_no_catalogo(monkeypatch):
    """Evita consultas externas reais nos testes automatizados."""

    def consultar_obra_simulada(id_musicbrainz: str):
        dados = OBRAS_SIMULADAS.get(id_musicbrainz)

        if dados is None:
            return None

        return dados.copy()

    monkeypatch.setattr(
        "backend.app.catalogo.consultar_obra_por_id",
        consultar_obra_simulada,
    )


@pytest.fixture(autouse=True)
def impedir_smtp_real_em_testes(monkeypatch):
    """Impedir envio acidental usando credenciais locais."""
    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    monkeypatch.delenv("BREVO_API_KEY", raising=False)
    monkeypatch.delenv("BREVO_FROM_EMAIL", raising=False)
    monkeypatch.setattr(
        "backend.app.recuperacao_email.enviar_mensagem",
        lambda *args, **kwargs: None,
    )


@pytest.fixture(autouse=True)
def segredo_limitador_teste(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_SECRET", "segredo-exclusivo-dos-testes-do-limitador-2026")


def pytest_sessionstart(session):
    # Executado antes da coleta e de qualquer fixture de teste.
    from backend.app.database import HOSTS_LOCAIS

    if (
        os.getenv("LETTERMUSIC_ENV", "development") != "development"
        or os.getenv("LETTERMUSIC_DATABASE_URL")
        or os.getenv("LETTERMUSIC_MIGRATION_DATABASE_URL")
        or os.getenv("DB_HOST", "localhost") not in HOSTS_LOCAIS
    ):
        pytest.exit("Testes recusados: use somente ambiente local de desenvolvimento.")

    endereco = os.getenv("LETTERMUSIC_TEST_DATABASE_URL")
    if endereco:
        try:
            url = make_url(endereco)
            valido = (
                url.get_backend_name() == "postgresql"
                and url.host in HOSTS_LOCAIS
                and bool(url.database)
                and url.database.endswith("_test")
                and not url.query
            )
        except (ArgumentError, ValueError, TypeError):
            valido = False
        if not valido:
            pytest.exit("Testes recusados: URL PostgreSQL local _test sem parametros extras.")


@pytest.fixture(autouse=True)
def desabilitar_cache_persistente_em_testes(monkeypatch):
    monkeypatch.setenv("LETTERMUSIC_CACHE_PERSISTENTE", "false")
