"""Transporte Brevo isolado, sem chamadas reais."""

from unittest.mock import patch

import httpx
import pytest

from backend.app import recuperacao_email as rec


@pytest.fixture
def ambiente(monkeypatch):
    monkeypatch.setenv("EMAIL_PROVIDER", "brevo")
    monkeypatch.setenv("BREVO_API_KEY", "chave-ficticia")
    monkeypatch.setenv("BREVO_FROM_EMAIL", "remetente@example.com")
    monkeypatch.setenv("EMAIL_BASE_URL", "http://localhost:3000")
    # Restaurar apenas a funcao sob teste; a rede permanece simulada.
    return monkeypatch


@pytest.mark.parametrize("variavel", ["BREVO_API_KEY", "BREVO_FROM_EMAIL"])
def test_configuracao_incompleta(ambiente, variavel):
    ambiente.delenv(variavel)
    assert not rec.email_configurado()


def test_brevo_configurado(ambiente):
    assert rec.email_configurado()


def test_producao_exige_https_e_verificacao(ambiente):
    ambiente.setenv("LETTERMUSIC_ENV", "production")
    ambiente.setenv("EMAIL_REQUIRE_VERIFICATION", "false")
    assert not rec.email_configurado()
    assert rec.verificacao_obrigatoria()
    ambiente.setenv("EMAIL_BASE_URL", "https://lettermusic.example.com")
    assert rec.email_configurado()


def test_producao_nao_aceita_smtp(ambiente):
    ambiente.setenv("LETTERMUSIC_ENV", "production")
    ambiente.setenv("EMAIL_PROVIDER", "smtp")
    ambiente.setenv("EMAIL_BASE_URL", "https://lettermusic.example.com")
    ambiente.setenv("SMTP_HOST", "smtp.example.com")
    ambiente.setenv("SMTP_FROM", "remetente@example.com")
    assert not rec.email_configurado()


def test_provedor_desconhecido(ambiente):
    ambiente.setenv("EMAIL_PROVIDER", "desconhecido")
    assert not rec.email_configurado()


def test_envio_https(ambiente):
    with patch.object(rec.httpx, "post", return_value=httpx.Response(201)) as post:
        rec.enviar_brevo("destino@example.com", "Confirm your email", "link de teste")
    post.assert_called_once()
    assert post.call_args.args == (rec.BREVO_URL,)
    kwargs = post.call_args.kwargs
    assert kwargs["headers"]["api-key"] == "chave-ficticia"
    assert kwargs["json"] == {
        "sender": {"name": "Lettermusic", "email": "remetente@example.com"},
        "to": [{"email": "destino@example.com"}],
        "subject": "Confirm your email",
        "textContent": "link de teste",
    }
    assert kwargs["timeout"] == 10.0
    assert kwargs["follow_redirects"] is False


@pytest.mark.parametrize("status", [400, 401, 403, 429, 500, 503])
def test_falha_sem_expor_dados(ambiente, caplog, status):
    with patch.object(rec.httpx, "post", return_value=httpx.Response(
        status, text="chave-ficticia segredo-token destino@example.com"
    )) as post:
        rec.enviar_brevo("destino@example.com", "teste", "segredo-token")
    assert post.call_count == 1
    assert str(status) in caplog.text
    for segredo in ("chave-ficticia", "segredo-token", "destino@example.com"):
        assert segredo not in caplog.text


def test_timeout_sem_repeticao(ambiente, caplog):
    with patch.object(rec.httpx, "post", side_effect=httpx.ReadTimeout("segredo-token")) as post:
        rec.enviar_brevo("destino@example.com", "teste", "segredo-token")
    assert post.call_count == 1
    assert "segredo-token" not in caplog.text
