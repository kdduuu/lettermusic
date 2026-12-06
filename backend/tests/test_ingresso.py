from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
import pytest

from backend.app.ingresso import IngressoConfiavel
from backend.app.limites_http import origem_requisicao

SEGREDO = "a" * 64


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setenv("LETTERMUSIC_ENV", "production")
    monkeypatch.setenv("BACKEND_SHARED_SECRET", SEGREDO)
    app = FastAPI()
    app.add_middleware(IngressoConfiavel)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/dados")
    def dados():
        return {"ok": True}

    @app.post("/acao")
    def acao(request: Request):
        return {"origem": origem_requisicao(request)}

    with TestClient(app) as c:
        yield c


def test_health_publico(cliente):
    assert cliente.get("/health").status_code == 200


def test_leitura_sem_credencial_bloqueada(cliente):
    assert cliente.get("/dados").status_code == 403


def test_credencial_incorreta(cliente):
    assert cliente.get("/dados", headers={"X-Lettermusic-Service": "errada"}).status_code == 403


def test_leitura_autorizada(cliente):
    assert cliente.get("/dados", headers={"X-Lettermusic-Service": SEGREDO}).status_code == 200


def test_duplicidade_de_credencial(cliente):
    assert cliente.get("/dados", headers=[
        ("X-Lettermusic-Service", SEGREDO),
        ("X-Lettermusic-Service", SEGREDO),
    ]).status_code == 403


@pytest.mark.parametrize("ip", ["", "1.2.3.4, 5.6.7.8", "invalido", "fe80::1%eth0"])
def test_escrita_sem_ip_valido(cliente, ip):
    assert cliente.post("/acao", headers={
        "X-Lettermusic-Service": SEGREDO, "X-Lettermusic-Client-IP": ip
    }).status_code == 403


def test_origem_confiavel_ignora_forwarded(cliente):
    for ip, esperado in [("192.0.2.1", "192.0.2.1"), ("::ffff:192.0.2.2", "192.0.2.2")]:
        r = cliente.post("/acao", headers={
            "X-Lettermusic-Service": SEGREDO, "X-Lettermusic-Client-IP": ip,
            "X-Forwarded-For": "203.0.113.3",
        })
        assert r.status_code == 200
        assert r.json()["origem"] == esperado


def test_ip_forjado_sem_credencial(cliente):
    assert cliente.post("/acao", headers={
        "X-Lettermusic-Client-IP": "192.0.2.1"
    }).status_code == 403


def test_falha_fechada_sem_segredo(cliente, monkeypatch):
    monkeypatch.delenv("BACKEND_SHARED_SECRET")
    assert cliente.get("/dados").status_code == 503
    assert cliente.get("/health").status_code == 200


def test_desenvolvimento_preservado(cliente, monkeypatch):
    monkeypatch.setenv("LETTERMUSIC_ENV", "development")
    assert cliente.get("/dados").status_code == 200
