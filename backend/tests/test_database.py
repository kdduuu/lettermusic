from unittest.mock import Mock

import pytest
from sqlalchemy.pool import NullPool

from backend.app import database


APP = "postgresql://lettermusic_app:senha-ficticia@ep-exemplo-pooler.c-9.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
ADMIN = "postgresql://neondb_owner:senha-ficticia@ep-exemplo.c-9.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"


@pytest.fixture
def config(monkeypatch):
    for chave in (
        "LETTERMUSIC_ENV", "LETTERMUSIC_DATABASE_URL",
        "LETTERMUSIC_MIGRATION_DATABASE_URL",
    ):
        monkeypatch.delenv(chave, raising=False)
    for chave, valor in {
        "DB_HOST": "localhost", "DB_PORT": "5432",
        "DB_NAME": "lettermusic_dev", "DB_USER": "lettermusic_app",
        "DB_PASSWORD": "senha-ficticia",
    }.items():
        monkeypatch.setenv(chave, valor)
    motor = Mock()
    monkeypatch.setattr(database, "create_engine", motor)
    return motor


def test_local_preservado(config):
    database.criar_motor()
    url = config.call_args.args[0]
    assert (url.host, url.database, url.username) == (
        "localhost", "lettermusic_dev", "lettermusic_app"
    )
    assert config.call_args.kwargs == {}


def test_migracao_local_preservada(config):
    database.criar_motor(migracao=True)
    assert config.call_args.args[0].database == "lettermusic_dev"


def test_producao_runtime(config, monkeypatch):
    monkeypatch.setenv("LETTERMUSIC_ENV", "production")
    monkeypatch.setenv("LETTERMUSIC_DATABASE_URL", APP)
    database.criar_motor()
    url = config.call_args.args[0]
    opcoes = config.call_args.kwargs
    assert url.drivername == "postgresql+psycopg"
    assert url.username == "lettermusic_app"
    assert "-pooler." in url.host
    assert not url.query
    assert opcoes["connect_args"]["sslmode"] == "verify-full"
    assert opcoes["connect_args"]["channel_binding"] == "require"
    assert opcoes["connect_args"]["prepare_threshold"] is None
    assert opcoes["connect_args"]["sslrootcert"]
    assert opcoes["pool_pre_ping"]
    assert opcoes["pool_size"] + opcoes["max_overflow"] == 7


def test_migracao_direta(config, monkeypatch):
    monkeypatch.setenv("LETTERMUSIC_ENV", "production")
    monkeypatch.setenv("LETTERMUSIC_MIGRATION_DATABASE_URL", ADMIN)
    database.criar_motor(migracao=True)
    url = config.call_args.args[0]
    assert url.username == "neondb_owner"
    assert "-pooler." not in url.host
    assert config.call_args.kwargs["poolclass"] is NullPool
    assert config.call_args.kwargs["connect_args"]["sslmode"] == "verify-full"


@pytest.mark.parametrize("migracao", [False, True])
def test_producao_nao_recorre_ao_banco_local(config, monkeypatch, migracao):
    monkeypatch.setenv("LETTERMUSIC_ENV", "production")
    with pytest.raises(ValueError, match="Variavel obrigatoria"):
        database.criar_motor(migracao=migracao)
    config.assert_not_called()


@pytest.mark.parametrize("migracao,valor", [
    (False, ADMIN),
    (True, APP),
    (False, APP.replace("-pooler.", ".")),
    (True, ADMIN.replace("ep-exemplo.", "ep-exemplo-pooler.")),
    (False, APP.replace("neondb?", "lettermusic_dev?")),
    (False, APP.replace("sslmode=require", "sslmode=disable")),
    (False, APP + "&host=localhost"),
    (False, APP.replace(".neon.tech", ".example.com")),
    (False, "url-invalida-com-segredo-ficticio"),
])
def test_recusa_destinos_invalidos(config, monkeypatch, migracao, valor):
    monkeypatch.setenv("LETTERMUSIC_ENV", "production")
    chave = "LETTERMUSIC_MIGRATION_DATABASE_URL" if migracao else "LETTERMUSIC_DATABASE_URL"
    monkeypatch.setenv(chave, valor)
    with pytest.raises(ValueError) as erro:
        database.criar_motor(migracao=migracao)
    assert "senha-ficticia" not in str(erro.value)
    assert "segredo-ficticio" not in str(erro.value)
    config.assert_not_called()


def test_recusa_url_producao_em_desenvolvimento(config, monkeypatch):
    monkeypatch.setenv("LETTERMUSIC_DATABASE_URL", APP)
    with pytest.raises(ValueError, match="URLs de producao"):
        database.criar_motor()
    config.assert_not_called()


def test_recusa_host_remoto_em_desenvolvimento(config, monkeypatch):
    monkeypatch.setenv("DB_HOST", "ep-exemplo.neon.tech")
    with pytest.raises(ValueError, match="PostgreSQL local"):
        database.criar_motor()
    config.assert_not_called()


def test_recusa_ambiente_invalido(config, monkeypatch):
    monkeypatch.setenv("LETTERMUSIC_ENV", "producao")
    with pytest.raises(ValueError, match="LETTERMUSIC_ENV"):
        database.criar_motor()
    config.assert_not_called()
