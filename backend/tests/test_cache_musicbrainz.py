from unittest.mock import patch

import httpx
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from backend.app import cache_musicbrainz as cp, musicbrainz as mb
from backend.app.models import Base, CacheMusicBrainz, Obra


@pytest.fixture
def banco(tmp_path, monkeypatch):
    motor = create_engine(f"sqlite+pysqlite:///{tmp_path / 'cache.db'}")
    Base.metadata.create_all(motor)
    monkeypatch.setattr(cp, "obter_motor", lambda: motor)
    monkeypatch.setattr(cp, "_bloqueado_ate", 0.0)
    monkeypatch.setenv("LETTERMUSIC_CACHE_PERSISTENTE", "true")
    instante = [1000000.0]
    monkeypatch.setattr(cp, "time", lambda: instante[0])
    monkeypatch.setattr(mb, "_agora", lambda: instante[0])
    monkeypatch.setattr(mb, "_dormir", lambda s: instante.__setitem__(0, instante[0] + s))
    monkeypatch.setattr(mb, "_cache", mb.OrderedDict())
    monkeypatch.setattr(mb, "_proximo_inicio", 0.0)
    monkeypatch.setattr(mb, "_bloqueado_ate", 0.0)
    yield motor, instante
    motor.dispose()


def resposta(status=200, dados=None):
    return httpx.Response(
        status, request=httpx.Request("GET", mb.URL_MUSICBRAINZ),
        json=dados if dados is not None else {
            "release-groups": [{"title": "Loveless", "artist-credit": [{"name": "my bloody valentine"}]}]
        },
    )


def test_reinicio_recupera_cache_sem_registrar_obra(banco):
    motor, _ = banco
    with patch.object(mb.httpx, "get", return_value=resposta()) as get:
        original = mb.pesquisar_obras("Loveless")
        mb._cache.clear()
        assert mb.pesquisar_obras("Loveless") == original
        assert get.call_count == 1
    with Session(motor) as s:
        assert s.scalar(select(func.count()).select_from(Obra)) == 0
        assert s.scalar(select(func.count()).select_from(CacheMusicBrainz)) == 1


def test_obsoleto_sobrevive_reinicio_e_503(banco):
    _, instante = banco
    with patch.object(mb.httpx, "get", side_effect=[resposta(), resposta(503), resposta(503)]) as get:
        original = mb.pesquisar_obras("Loveless")
        instante[0] += mb.TTL_BUSCA + 10
        mb._cache.clear()
        assert mb.pesquisar_obras("Loveless") == original
        assert get.call_count == 3


def test_expiracao_definitiva(banco):
    _, instante = banco
    with patch.object(mb.httpx, "get", side_effect=[resposta(), resposta(503), resposta(503)]):
        mb.pesquisar_obras("Loveless")
        instante[0] += mb.TTL_BUSCA + cp.RETENCAO_OBSOLETO + 10
        mb._cache.clear()
        with pytest.raises(httpx.HTTPStatusError):
            mb.pesquisar_obras("Loveless")


def test_limite_de_entradas_e_bytes(banco, monkeypatch):
    motor, instante = banco
    monkeypatch.setattr(cp, "MAX_ENTRADAS", 2)
    monkeypatch.setattr(cp, "MAX_BYTES", 64)
    monkeypatch.setattr(cp, "MAX_BYTES_ORIGINAL", 64)
    for i in range(3):
        cp.guardar(("chave", i), {"i": i}, 3600)
        instante[0] += 1
    assert cp.ler(("chave", 0)) is None
    assert cp.ler(("chave", 2))[0] == {"i": 2}
    cp.guardar(("grande",), {"dados": "x" * 100}, 3600)
    assert cp.ler(("grande",)) is None
    with Session(motor) as s:
        assert s.scalar(select(func.count()).select_from(CacheMusicBrainz)) == 2


def test_falha_do_banco_nao_impede_consulta(banco):
    motor, _ = banco
    CacheMusicBrainz.__table__.drop(motor)
    with patch.object(mb.httpx, "get", return_value=resposta()) as get:
        assert mb.pesquisar_obras("Loveless")[0]["titulo"] == "Loveless"
        assert get.call_count == 1
    assert cp._bloqueado_ate > cp.monotonic()


def test_resposta_invalida_nao_persiste(banco):
    motor, _ = banco
    with patch.object(mb.httpx, "get", return_value=resposta(dados={"invalido": True})):
        with pytest.raises(httpx.DecodingError):
            mb.pesquisar_obras("Loveless")
    with Session(motor) as s:
        assert s.scalar(select(func.count()).select_from(CacheMusicBrainz)) == 0


def test_erro_permanente_nao_retorna_obsoleto(banco):
    _, instante = banco
    with patch.object(mb.httpx, "get", side_effect=[resposta(), resposta(400)]):
        mb.pesquisar_obras("Loveless")
        instante[0] += mb.TTL_BUSCA + 10
        mb._cache.clear()
        with pytest.raises(httpx.HTTPStatusError):
            mb.pesquisar_obras("Loveless")


def test_resposta_grande_compactada_sobrevive_reinicio(banco):
    motor, _ = banco
    dados = {
        "release-groups": [
            {"title": "Loveless", "artist-credit": [{"name": "my bloody valentine"}],
             "metadados_adicionais": "x" * (cp.MAX_BYTES + 100)}
        ]
    }
    with patch.object(mb.httpx, "get", return_value=resposta(dados=dados)) as get:
        original = mb.pesquisar_obras("Loveless")
        mb._cache.clear()
        assert mb.pesquisar_obras("Loveless") == original
        assert get.call_count == 1
    with Session(motor) as s:
        entrada = s.scalar(select(CacheMusicBrainz))
        assert entrada.resposta.startswith(cp.PREFIXO_COMPACTADO)
        assert len(entrada.resposta.encode("ascii")) <= cp.MAX_BYTES
        assert cp._decodificar(entrada.resposta) == dados


def test_compactacao_nao_ultrapassa_limite_persistido(banco, monkeypatch):
    import random
    import string

    monkeypatch.setattr(cp, "MAX_BYTES", 64)
    rng = random.Random(42)
    dados = {"texto": "".join(rng.choices(string.ascii_letters, k=4000))}
    cp.guardar(("grande",), dados, 3600)
    assert cp.ler(("grande",)) is None


def test_descompactacao_limitada_e_entrada_corrompida(banco, monkeypatch):
    import base64
    import zlib

    payload = cp.PREFIXO_COMPACTADO + base64.b64encode(
        zlib.compress(b'"' + b"x" * 10000 + b'"')
    ).decode("ascii")
    monkeypatch.setattr(cp, "MAX_BYTES_ORIGINAL", 1024)
    with pytest.raises(ValueError):
        cp._decodificar(payload)
    with pytest.raises((ValueError, zlib.error)):
        cp._decodificar(cp.PREFIXO_COMPACTADO + "!!!")
