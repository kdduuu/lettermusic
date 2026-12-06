"""Cache descartavel de respostas oficiais; falhas nao impedem a consulta externa."""

import hashlib
import json
import logging
import os
from time import monotonic, time

from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert as inserir_postgres
from sqlalchemy.dialects.sqlite import insert as inserir_sqlite
from sqlalchemy.exc import SQLAlchemyError

from backend.app.database import obter_motor
from backend.app.models import CacheMusicBrainz


MAX_ENTRADAS = 512
MAX_BYTES = 128 * 1024
RETENCAO_OBSOLETO = 7 * 86400
ESPERA_FALHA = 30
# Lock transacional, exclusivo desta tabela, para limitar o total de entradas.
LOCK_CACHE = 746321901
_logger = logging.getLogger("uvicorn.error")
_bloqueado_ate = 0.0
_tabela = CacheMusicBrainz.__table__


def _habilitado():
    return (
        os.getenv("LETTERMUSIC_CACHE_PERSISTENTE", "false").lower() == "true"
        and monotonic() >= _bloqueado_ate
    )


def _chave(chave):
    # Nao persistir o texto da pesquisa como chave. Prefixo permite invalidar formato.
    dados = json.dumps(["mb-v1", chave], ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(dados.encode("ascii")).hexdigest()


def _falha():
    global _bloqueado_ate
    _bloqueado_ate = monotonic() + ESPERA_FALHA
    _logger.warning("Cache MusicBrainz indisponivel; usando consulta normal.")


def _limitar_sql(conexao):
    if conexao.dialect.name == "postgresql":
        conexao.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        conexao.execute(text("SET LOCAL lock_timeout = '500ms'"))


def ler(chave):
    """Retorna JSON original e segundos restantes (negativos quando obsoleto)."""
    if not _habilitado():
        return None
    try:
        with obter_motor().begin() as conexao:
            _limitar_sql(conexao)
            linha = conexao.execute(
                select(_tabela.c.resposta, _tabela.c.validade).where(
                    _tabela.c.chave == _chave(chave)
                )
            ).one_or_none()
        if linha is None:
            return None
        restante = linha.validade - time()
        if restante < -RETENCAO_OBSOLETO:
            return None
        if len(linha.resposta.encode("utf-8")) > MAX_BYTES:
            return None
        return json.loads(linha.resposta), restante
    except (SQLAlchemyError, ValueError, TypeError, UnicodeError):
        _falha()
        return None


def guardar(chave, resposta, ttl):
    """Somente chamar depois de validar a resposta com o interpretador oficial."""
    if not _habilitado():
        return
    try:
        payload = json.dumps(resposta, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        if len(payload.encode("ascii")) > MAX_BYTES:
            return
        agora = int(time())
        with obter_motor().begin() as conexao:
            _limitar_sql(conexao)
            if conexao.dialect.name == "postgresql":
                conexao.execute(text("SELECT pg_advisory_xact_lock(:chave)"), {"chave": LOCK_CACHE})
                inserir = inserir_postgres
            else:
                inserir = inserir_sqlite
            conexao.execute(delete(_tabela).where(_tabela.c.validade < agora - RETENCAO_OBSOLETO))
            valores = {"chave": _chave(chave), "resposta": payload, "validade": agora + int(ttl)}
            stmt = inserir(_tabela).values(**valores)
            conexao.execute(stmt.on_conflict_do_update(
                index_elements=[_tabela.c.chave],
                set_={"resposta": stmt.excluded.resposta, "validade": stmt.excluded.validade},
            ))
            # Retem as entradas com validade mais recente. Sem crescimento ilimitado.
            excedentes = select(_tabela.c.chave).order_by(
                _tabela.c.validade.desc(), _tabela.c.chave
            ).offset(MAX_ENTRADAS)
            conexao.execute(delete(_tabela).where(_tabela.c.chave.in_(excedentes)))
    except (SQLAlchemyError, ValueError, TypeError, UnicodeError):
        _falha()
