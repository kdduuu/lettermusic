"""Fronteira de confianca entre Next.js e FastAPI."""
import hmac
import os
import re
from ipaddress import ip_address

from starlette.responses import JSONResponse


def normalizar_ip(valor):
    if not valor or "%" in valor:
        return None
    try:
        endereco = ip_address(valor.strip())
        return (getattr(endereco, "ipv4_mapped", None) or endereco).compressed
    except ValueError:
        return None


def valor_unico(scope, nome):
    valores = [valor for chave, valor in scope.get("headers", []) if chave == nome]
    return valores[0] if len(valores) == 1 else None


class IngressoConfiavel:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or os.getenv("LETTERMUSIC_ENV", "development") != "production":
            return await self.app(scope, receive, send)

        if scope["path"] == "/health" and scope["method"] == "GET":
            return await self.app(scope, receive, send)

        segredo = os.getenv("BACKEND_SHARED_SECRET", "")
        if not re.fullmatch(r"[0-9a-f]{64}", segredo):
            return await JSONResponse(
                {"detail": "Servico temporariamente indisponivel."}, status_code=503
            )(scope, receive, send)

        recebido = valor_unico(scope, b"x-lettermusic-service")
        if recebido is None or not hmac.compare_digest(recebido, segredo.encode("ascii")):
            return await JSONResponse(
                {"detail": "Acesso negado."}, status_code=403
            )(scope, receive, send)

        # Somente apos autenticar o servidor Next podemos aceitar seu IP encaminhado.
        ip = valor_unico(scope, b"x-lettermusic-client-ip")
        origem = normalizar_ip(ip.decode("latin-1")) if ip is not None else None
        if scope["method"] not in {"GET", "HEAD"} and origem is None:
            return await JSONResponse(
                {"detail": "Origem da requisicao indisponivel."}, status_code=403
            )(scope, receive, send)

        scope.setdefault("state", {})["origem_confiavel"] = origem
        return await self.app(scope, receive, send)
