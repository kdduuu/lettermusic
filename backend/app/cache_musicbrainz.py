"""Cache descartavel de respostas oficiais; falhas nao impedem a consulta externa."""

import base64
import hashlib
import json
import logging
import os
import zlib
from time import monotonic, time

from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert as inserir_postgres
from sqlalchemy.dialects.sqlite import insert as inserir_sqlite
from sqlalchemy.exc import SQLAlchemyError

from backend.app.database import obter_motor
from backend.app.models import CacheMusicBrainz


MAX_ENTRADAS = 512
MAX_BYTES = 128 * 1024
MAX_BYTES_ORIGINAL = 2 * 1024 * 1024
PREFIXO_COMPACTADO = "z1:"
RETENCAO_OBSOLETO = 30 * 86400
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


def _codificar(resposta):
    bruto = json.dumps(
        resposta, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("ascii")
    if len(bruto) > MAX_BYTES_ORIGINAL:
        _logger.debug("Cache MusicBrainz: resposta original acima do limite (%d bytes)", len(bruto))
        return None
    if len(bruto) <= MAX_BYTES:
        return bruto.decode("ascii")

    # JSON grande, como uma busca com muitos candidatos. Sem alterar os dados.
    compactado = PREFIXO_COMPACTADO + base64.b64encode(zlib.compress(bruto)).decode("ascii")
    if len(compactado) > MAX_BYTES:
        _logger.debug("Cache MusicBrainz: resposta compactada acima do limite (%d bytes)", len(compactado))
        return None
    _logger.debug("Cache MusicBrainz: compactacao %d -> %d bytes", len(bruto), len(compactado))
    return compactado


def _decodificar(payload):
    if len(payload.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Entrada de cache acima do limite.")
    if not payload.startswith(PREFIXO_COMPACTADO):
        if len(payload.encode("utf-8")) > MAX_BYTES_ORIGINAL:
            raise ValueError("Entrada de cache acima do limite original.")
        return json.loads(payload)

    compactado = base64.b64decode(payload[len(PREFIXO_COMPACTADO):], validate=True)
    descompressor = zlib.decompressobj()
    bruto = descompressor.decompress(compactado, MAX_BYTES_ORIGINAL + 1)
    if (len(bruto) > MAX_BYTES_ORIGINAL or not descompressor.eof
            or descompressor.unconsumed_tail or descompressor.unused_data):
        raise ValueError("Entrada compactada invalida ou acima do limite.")
    return json.loads(bruto)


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
        try:
            return _decodificar(linha.resposta), restante
        except (ValueError, TypeError, UnicodeError, zlib.error):
            # Uma entrada descartavel invalida nao bloqueia as demais.
            _logger.warning("Cache MusicBrainz: entrada invalida descartada na leitura.")
            return None
    except (SQLAlchemyError, ValueError, TypeError, UnicodeError):
        _falha()
        return None


def guardar(chave, resposta, ttl):
    """Somente chamar depois de validar a resposta com o interpretador oficial."""
    if not _habilitado():
        return
    try:
        payload = _codificar(resposta)
        if payload is None:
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
