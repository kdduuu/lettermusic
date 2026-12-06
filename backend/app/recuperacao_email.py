"""Tokens de uso unico e mensagens de recuperacao/verificacao."""

import hashlib
import logging
import os
import re
import secrets
import smtplib
import ssl

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.app.models import TokenConta, Usuario
from backend.app.limites_http import aplicar_limites
from backend.app.usuarios import protetor_senhas


LOGGER = logging.getLogger(__name__)

JANELA = 900
LIMITE_EMAIL = 3
LIMITE_IP = 15
BREVO_URL = "https://api.brevo.com/v3/smtp/email"
BREVO_TIMEOUT = 10.0


def agora_utc():
    return datetime.now(timezone.utc)


def digest(valor):
    return hashlib.sha256(valor.encode("utf-8")).hexdigest()


def url_publica():
    """URL fixa configurada pelo servidor, nunca pelo header Host."""
    base = os.getenv("EMAIL_BASE_URL", "").rstrip("/")
    url = urlsplit(base)

    local = (
        url.scheme == "http"
        and url.hostname in {"localhost", "127.0.0.1"}
        and os.getenv("LETTERMUSIC_ENV", "development") != "production"
    )

    segura = url.scheme == "https"

    if (
        not (local or segura)
        or not url.netloc
        or url.username
        or url.password
        or url.path
        or url.query
        or url.fragment
    ):
        return None

    return base


def provedor_email():
    return os.getenv("EMAIL_PROVIDER", "smtp").strip().lower()


def email_configurado():
    if not url_publica():
        return False

    provedor = provedor_email()
    if provedor == "brevo":
        return bool(
            os.getenv("BREVO_API_KEY", "").strip()
            and os.getenv("BREVO_FROM_EMAIL", "").strip()
        )

    # Em producao, nao aceitar SMTP nem fallback automatico.
    if provedor == "smtp" and os.getenv("LETTERMUSIC_ENV", "development") != "production":
        return bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_FROM"))

    return False


def verificacao_obrigatoria():
    return (os.getenv("LETTERMUSIC_ENV", "development") == "production"
            or os.getenv("EMAIL_REQUIRE_VERIFICATION", "false").lower() == "true")


def limitar_solicitacao(motor, ip, identificador):
    """Limita envios, independentemente de a conta existir."""
    aplicar_limites(
        motor,
        [
            ("email:origem", ip, LIMITE_IP, JANELA),
            ("email:destino", identificador.strip().casefold(), LIMITE_EMAIL, JANELA),
        ],
        "Aguarde antes de solicitar outro e-mail.",
    )


def emitir_token(sessao: Session, usuario: Usuario, finalidade: str):
    if finalidade not in {"senha", "verificacao"}:
        raise ValueError("Finalidade de token invalida")

    segredo = secrets.token_urlsafe(32)

    duracao = (
        timedelta(minutes=30)
        if finalidade == "senha"
        else timedelta(hours=24)
    )

    sessao.add(
        TokenConta(
            usuario_id=usuario.id,
            finalidade=finalidade,
            token_hash=digest(segredo),
            expira_em=agora_utc() + duracao,
        )
    )

    # Nenhum token em texto puro fica armazenado no banco.
    sessao.commit()

    return segredo


def consumir_token(
    sessao: Session,
    segredo: str,
    finalidade: str,
):
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", segredo):
        return None

    # Descobre o dono sem bloquear o token. Todas as operacoes que
    # alteram conta e tokens devem bloquear primeiro Usuario, depois TokenConta.
    dono = sessao.scalar(
        select(TokenConta.usuario_id).where(
            TokenConta.token_hash == digest(segredo),
            TokenConta.finalidade == finalidade,
            TokenConta.usado_em.is_(None),
            TokenConta.expira_em > agora_utc(),
        )
    )
    if dono is None:
        sessao.rollback()
        return None

    usuario = sessao.scalar(
        select(Usuario).where(Usuario.id == dono)
        .with_for_update().execution_options(populate_existing=True)
    )
    if usuario is None:
        sessao.rollback()
        return None

    # Revalida depois de obter o bloqueio: outro pedido pode ter
    # consumido ou invalidado o token enquanto aguardavamos.
    instante = agora_utc()

    # UPDATE atomico: apenas a primeira requisicao consome o token.
    consulta = (
        update(TokenConta)
        .where(
            TokenConta.usuario_id == dono,
            TokenConta.token_hash == digest(segredo),
            TokenConta.finalidade == finalidade,
            TokenConta.usado_em.is_(None),
            TokenConta.expira_em > instante,
        )
        .values(usado_em=instante)
        .returning(TokenConta.usuario_id)
    )

    usuario_id = sessao.execute(consulta).scalar_one_or_none()

    if usuario_id is None:
        sessao.rollback()
        return None

    return usuario


def redefinir_senha(sessao: Session, segredo: str, nova_senha: str):
    usuario = consumir_token(sessao, segredo, "senha")

    if usuario is None:
        raise HTTPException(
            400, "Link invalido, expirado ou ja utilizado."
        )

    usuario.senha_hash = protetor_senhas.hash(nova_senha)
    usuario.sessao_versao += 1

    # Invalida tambem os outros links de recuperacao pendentes.
    sessao.execute(
        update(TokenConta)
        .where(
            TokenConta.usuario_id == usuario.id,
            TokenConta.finalidade == "senha",
            TokenConta.usado_em.is_(None),
        )
        .values(usado_em=agora_utc())
    )

    sessao.commit()


def confirmar_email(sessao: Session, segredo: str):
    usuario = consumir_token(sessao, segredo, "verificacao")

    if usuario is None:
        raise HTTPException(
            400, "Link invalido, expirado ou ja utilizado."
        )

    usuario.email_confirmado = True

    # Um email confirmado nao precisa de outros links ativos.
    sessao.execute(
        update(TokenConta)
        .where(
            TokenConta.usuario_id == usuario.id,
            TokenConta.finalidade == "verificacao",
            TokenConta.usado_em.is_(None),
        )
        .values(usado_em=agora_utc())
    )

    sessao.commit()


def enviar_mensagem(destinatario, finalidade, segredo):
    """Envio transacional. Erros nao revelam tokens nem credenciais."""
    if finalidade not in {"senha", "verificacao"}:
        LOGGER.error("Finalidade de email invalida.")
        return
    base = url_publica()

    if not base or not email_configurado():
        LOGGER.error("Envio de email nao configurado.")
        return

    if finalidade == "senha":
        endereco = f"{base}/redefinir-senha?token={segredo}"
        titulo = "Lettermusic | Reset your password"
        texto = (
            "We received a request to reset your password.\n\n"
            f"Reset your password: {endereco}\n\n"
            "This link expires in 30 minutes and can only be used once.\n"
            "If you did not request this, ignore this email."
        )
    else:
        endereco = f"{base}/confirmar-email?token={segredo}"
        titulo = "Lettermusic | Confirm your email"
        texto = (
            "Confirm your email address for Lettermusic.\n\n"
            f"Confirm your email: {endereco}\n\n"
            "This link expires in 24 hours and can only be used once.\n"
            "If you did not create this account, ignore this email."
        )

    if provedor_email() == "brevo":
        enviar_brevo(destinatario, titulo, texto)
        return

    mensagem = EmailMessage()
    mensagem["From"] = os.environ["SMTP_FROM"]
    mensagem["To"] = destinatario
    mensagem["Subject"] = titulo
    mensagem.set_content(texto)

    host = os.environ["SMTP_HOST"]
    porta = int(os.getenv("SMTP_PORT", "587"))
    usuario = os.getenv("SMTP_USER")
    senha = os.getenv("SMTP_PASSWORD")

    try:
        if os.getenv("SMTP_SSL", "false").lower() == "true":
            conexao = smtplib.SMTP_SSL(
                host, porta, timeout=10,
                context=ssl.create_default_context(),
            )
        else:
            conexao = smtplib.SMTP(host, porta, timeout=10)

        with conexao as smtp:
            if os.getenv("SMTP_SSL", "false").lower() != "true":
                smtp.starttls(context=ssl.create_default_context())

            if usuario and senha:
                smtp.login(usuario, senha)

            smtp.send_message(mensagem)

    except (OSError, smtplib.SMTPException, ValueError):
        LOGGER.error(
            "Falha no envio de e-mail do Lettermusic."
        )


def enviar_brevo(destinatario, titulo, texto):
    """Envia texto simples via HTTPS; nao repete envios de resultado incerto."""
    try:
        resposta = httpx.post(
            BREVO_URL,
            headers={
                "api-key": os.environ["BREVO_API_KEY"].strip(),
                "accept": "application/json",
            },
            json={
                "sender": {
                    "name": "Lettermusic",
                    "email": os.environ["BREVO_FROM_EMAIL"].strip(),
                },
                "to": [{"email": destinatario}],
                "subject": titulo,
                "textContent": texto,
            },
            timeout=BREVO_TIMEOUT,
            follow_redirects=False,
        )
        if resposta.status_code != 201:
            LOGGER.error("Falha no envio Brevo: HTTP %s.", resposta.status_code)
            return
        LOGGER.info("Envio transacional Brevo aceito.")
    except (httpx.HTTPError, ValueError, KeyError):
        LOGGER.error("Falha no envio de e-mail via Brevo.")
