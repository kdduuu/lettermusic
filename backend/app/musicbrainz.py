import logging
import re
from collections import OrderedDict
from copy import deepcopy
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from threading import Lock
from time import monotonic as _agora, sleep as _dormir
from uuid import UUID

import httpx

from backend.app import cache_musicbrainz as persistente

URL_MUSICBRAINZ = "https://musicbrainz.org/ws/2/release-group/"

HEADERS = {
    "User-Agent": "Lettermusic/0.1 (https://github.com/kdduuu/lettermusic)"
}


# Limites locais: um processo Uvicorn, sem Redis ou novas dependencias.
INTERVALO_REQUISICOES = 1.05
TIMEOUT = 5.0
# Um lote anterior pode levar mais que tres segundos (timeout + retry).
# A espera continua limitada para nao acumular requisicoes indefinidamente.
ESPERA_FILA = 10.0
MAX_TENTATIVAS = 3
# O retry extra so cabe em falhas rapidas; nao expandir a fila sem limite.
ORCAMENTO_REQUISICAO = 14.0
ESPERA_MAX_RETRY = 5.0
TTL_BUSCA = 12 * 3600.0
TTL_CACHE_OBSOLETO = persistente.RETENCAO_OBSOLETO
TTL_DETALHE = 7 * 86400.0
MAX_CACHE = 512

_logger = logging.getLogger("uvicorn.error")
_cache = OrderedDict()
_lock_cache = Lock()
_lock_rede = Lock()
_lock_fila = Lock()
_aguardando_rede = 0
_proximo_inicio = 0.0
_bloqueado_ate = 0.0

_STATUS_TRANSITORIOS = {429, 500, 502, 503, 504}
_ERROS_TRANSITORIOS = (
    httpx.TimeoutException,
    httpx.NetworkError,
    httpx.RemoteProtocolError,
)


# Telemetria de diagnostico: apenas metadados tecnicos, sem termos de busca,
# MBIDs, URL completa, corpo da resposta, IPs ou credenciais.
def _contexto_diagnostico(url, parametros, operacao):
    entidade = url.partition("/ws/2/")[2].split("/", 1)[0]
    if entidade not in {"artist", "release-group", "recording", "release"}:
        entidade = "outro"
    if operacao == "detalhe":
        modo = "detalhe"
    elif "query" in parametros:
        modo = "busca"
    elif entidade == "release" and "release-group" in parametros:
        modo = "faixas"
    else:
        modo = "navegacao"
    return entidade, modo


def _cabecalho_diagnostico(resposta, nome, formato):
    valor = resposta.headers.get(nome)
    if not isinstance(valor, str) or not valor:
        return "-"
    if len(valor) > 80:
        return "invalido"
    if formato == "zona":
        return valor if re.fullmatch(r"[A-Za-z0-9_-]{1,48}", valor) else "invalido"
    if re.fullmatch(r"[0-9]{1,20}", valor):
        return valor
    if formato == "retry":
        try:
            # Normaliza data HTTP para um token unico, sem texto arbitrario.
            data = parsedate_to_datetime(valor)
            return data.isoformat()
        except (ValueError, TypeError, OverflowError, AttributeError):
            pass
    return "invalido"


def _registrar_http(resposta, entidade, modo, tentativa, inicio):
    _logger.info(
        "MB_DIAG evento=http entidade=%s modo=%s tentativa=%d status=%s "
        "ms=%.0f zona=%s retry_after=%s limite=%s restante=%s reset=%s",
        entidade, modo, tentativa, resposta.status_code,
        max(0.0, (_agora() - inicio) * 1000),
        _cabecalho_diagnostico(resposta, "X-RateLimit-Zone", "zona"),
        _cabecalho_diagnostico(resposta, "Retry-After", "retry"),
        _cabecalho_diagnostico(resposta, "X-RateLimit-Limit", "numero"),
        _cabecalho_diagnostico(resposta, "X-RateLimit-Remaining", "numero"),
        _cabecalho_diagnostico(resposta, "X-RateLimit-Reset", "numero"),
    )


def _retry_after(resposta: httpx.Response) -> float:
    """Interpreta Retry-After em segundos ou em data HTTP."""
    valor = resposta.headers.get("Retry-After")
    if not valor:
        return 0.0
    try:
        return float(max(0, int(valor)))
    except (ValueError, OverflowError):
        try:
            data = parsedate_to_datetime(valor)
            if data.tzinfo is None:
                data = data.replace(tzinfo=timezone.utc)
            return max(0.0, (data - datetime.now(timezone.utc)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            return 0.0


def _aguardar_rede():
    global _aguardando_rede
    with _lock_fila:
        _aguardando_rede += 1
    try:
        return _lock_rede.acquire(timeout=ESPERA_FILA)
    finally:
        with _lock_fila:
            _aguardando_rede -= 1


def _tem_fila():
    with _lock_fila:
        return _aguardando_rede > 0


def _requisitar(url: str, parametros: dict, operacao: str, *, tentativas: int) -> httpx.Response:
    """Executada sob _lock_rede; todas as tentativas respeitam o intervalo."""
    global _proximo_inicio, _bloqueado_ate

    entidade, modo = _contexto_diagnostico(url, parametros, operacao)
    prazo = _agora() + ORCAMENTO_REQUISICAO
    ultimo_erro = None
    for tentativa in range(1, tentativas + 1):
        # A tentativa adicional nao deve prolongar a fila de outras secoes.
        if tentativa > 2 and _tem_fila() and ultimo_erro is not None:
            raise ultimo_erro
        espera = max(0.0, max(_proximo_inicio, _bloqueado_ate) - _agora())
        # Nao iniciar outra tentativa se nao houver tempo para o timeout normal.
        if espera > ESPERA_MAX_RETRY or _agora() + espera + TIMEOUT > prazo:
            _logger.warning("MusicBrainz %s: cooldown ativo; consulta adiada", operacao)
            _logger.info(
                "MB_DIAG evento=cooldown entidade=%s modo=%s espera_ms=%.0f",
                entidade, modo, espera * 1000,
            )
            if ultimo_erro is not None:
                raise ultimo_erro
            raise httpx.RequestError("MusicBrainz em periodo de espera.")
        if espera > 0:
            _dormir(espera)
        if tentativa > 2 and _tem_fila() and ultimo_erro is not None:
            raise ultimo_erro

        inicio = _agora()
        _proximo_inicio = inicio + INTERVALO_REQUISICOES
        try:
            resposta = httpx.get(
                url, params=parametros, headers=HEADERS, timeout=TIMEOUT,
            )
        except _ERROS_TRANSITORIOS as erro:
            _logger.info(
                "MB_DIAG evento=erro_rede entidade=%s modo=%s tentativa=%d "
                "erro=%s ms=%.0f", entidade, modo, tentativa,
                type(erro).__name__, max(0.0, (_agora() - inicio) * 1000),
            )
            _logger.warning(
                "MusicBrainz %s: %s (tentativa %d/%d)",
                operacao, type(erro).__name__, tentativa, tentativas,
            )
            ultimo_erro = erro
            espera_retry = min(2.0, 2.0 ** (tentativa - 1))
            _bloqueado_ate = max(_bloqueado_ate, _agora() + espera_retry)
            if tentativa == tentativas:
                raise
            continue
        except httpx.HTTPError as erro:
            _logger.info(
                "MB_DIAG evento=erro_rede entidade=%s modo=%s tentativa=%d "
                "erro=%s ms=%.0f", entidade, modo, tentativa,
                type(erro).__name__, max(0.0, (_agora() - inicio) * 1000),
            )
            _logger.warning("MusicBrainz %s: %s", operacao, type(erro).__name__)
            raise

        _registrar_http(resposta, entidade, modo, tentativa, inicio)
        status = resposta.status_code
        if status == 404 and operacao == "detalhe":
            return resposta

        try:
            resposta.raise_for_status()
        except httpx.HTTPStatusError as erro:
            _logger.warning(
                "MusicBrainz %s: HTTP %s (tentativa %d/%d)",
                operacao, erro.response.status_code, tentativa, tentativas,
            )
            if erro.response.status_code not in _STATUS_TRANSITORIOS:
                raise
            ultimo_erro = erro
            # A zona global indica saturacao do provedor, nao do nosso IP.
            # Espacar mais os retries sem desrespeitar Retry-After.
            global_503 = (status == 503 and
                          resposta.headers.get("X-RateLimit-Zone") == "global")
            atraso = min(ESPERA_MAX_RETRY, (3.0 if global_503 else 2.0) * 2 ** (tentativa - 1))
            espera_retry = max(atraso, _retry_after(erro.response))
            _bloqueado_ate = max(_bloqueado_ate, _agora() + espera_retry)
            if tentativa == tentativas or espera_retry > ESPERA_MAX_RETRY:
                raise
            continue
        return resposta

    raise RuntimeError("Fluxo de tentativas inesperado.")


def _chave_cache(url, parametros):
    return (url, tuple(sorted(parametros.items())))


def _ler_cache(chave):
    with _lock_cache:
        entrada = _cache.get(chave)
        if entrada is not None:
            validade, dados = entrada
            if _agora() < validade:
                _cache.move_to_end(chave)
                return True, deepcopy(dados)
            # Preserva dados expirados por um periodo limitado.
            # Eles so serao utilizados caso a rede falhe.
            if _agora() - validade > TTL_CACHE_OBSOLETO:
                del _cache[chave]
        return False, None


def _ler_obsoleto(chave):
    """Recupera dados expirados somente durante falhas externas."""
    with _lock_cache:
        entrada = _cache.get(chave)
        if entrada is None:
            return None

        validade, dados = entrada
        agora = _agora()

        if validade <= agora <= validade + TTL_CACHE_OBSOLETO:
            _cache.move_to_end(chave)
            return deepcopy(dados)

        return None


def _guardar_cache(chave, dados, ttl, *, preservar_fresco=False):
    with _lock_cache:
        agora = _agora()
        atual = _cache.get(chave)
        if preservar_fresco and atual is not None and agora < atual[0]:
            return
        for antiga in [
            k for k, (validade, _) in _cache.items()
            if validade + TTL_CACHE_OBSOLETO < agora
        ]:
            del _cache[antiga]
        _cache[chave] = (agora + ttl, deepcopy(dados))
        _cache.move_to_end(chave)
        while len(_cache) > MAX_CACHE:
            _cache.popitem(last=False)


def _recuperar_persistente(chave, interpretar):
    entrada = persistente.ler(chave)
    if entrada is None:
        return False, None
    bruto, restante = entrada
    try:
        dados = interpretar(bruto)
    except (ValueError, TypeError, AttributeError, KeyError):
        # Um formato antigo ou invalido nao deve substituir a fonte oficial.
        return False, None
    # Uma leitura do Neon iniciada antes de outra consulta terminar nao
    # pode sobrescrever a resposta mais recente ja publicada em memoria.
    _guardar_cache(chave, dados, restante, preservar_fresco=True)
    return _ler_cache(chave)


def _consultar(url, parametros, operacao, ttl, interpretar):
    entidade, modo = _contexto_diagnostico(url, parametros, operacao)

    def registrar_origem(origem, motivo="-"):
        _logger.info(
            "MB_DIAG evento=resultado entidade=%s modo=%s origem=%s motivo=%s",
            entidade, modo, origem, motivo,
        )

    chave = _chave_cache(url, parametros)
    encontrado, dados = _ler_cache(chave)
    if encontrado:
        _logger.debug("MusicBrainz %s: cache hit", operacao)
        registrar_origem("memoria")
        return dados

    # Consultas repetidas sobrevivem ao reinicio do processo.
    encontrado, dados = _recuperar_persistente(chave, interpretar)
    if encontrado:
        _logger.debug("MusicBrainz %s: cache persistente", operacao)
        registrar_origem("persistente")
        return dados

    # Um cooldown conhecido nao precisa bloquear quem ja tem dados oficiais.
    if _agora() < _bloqueado_ate:
        anterior = _ler_obsoleto(chave)
        if anterior is not None:
            registrar_origem("obsoleto", "cooldown")
            return anterior

    # Cache hits nao esperam uma consulta de rede em andamento.
    # Se a fila estiver ocupada, dados oficiais expirados ainda sao melhores
    # que bloquear uma segunda tela ou provocar novas tentativas do usuario.
    if not _lock_rede.acquire(blocking=False):
        encontrado, dados = _ler_cache(chave)
        if encontrado:
            registrar_origem("memoria", "fila")
            return dados
        anterior = _ler_obsoleto(chave)
        if anterior is not None:
            _logger.info("MusicBrainz %s: cache obsoleto durante fila ocupada", operacao)
            registrar_origem("obsoleto", "fila")
            return anterior

        inicio_fila = _agora()
        if not _aguardar_rede():
            _logger.info(
                "MB_DIAG evento=fila entidade=%s modo=%s estado=esgotada ms=%.0f",
                entidade, modo, max(0.0, (_agora() - inicio_fila) * 1000),
            )
            encontrado, dados = _ler_cache(chave)
            if encontrado:
                registrar_origem("memoria", "fila_esgotada")
                return dados
            anterior = _ler_obsoleto(chave)
            if anterior is not None:
                registrar_origem("obsoleto", "fila_esgotada")
                return anterior
            _logger.warning(
                "MusicBrainz %s: fila local ocupada apos %.1fs",
                operacao, ESPERA_FILA,
            )
            raise httpx.RequestError("Fila do MusicBrainz ocupada.")
        _logger.debug("MusicBrainz %s: espera na fila %.2fs", operacao, _agora() - inicio_fila)
        _logger.info(
            "MB_DIAG evento=fila entidade=%s modo=%s estado=liberada ms=%.0f",
            entidade, modo, max(0.0, (_agora() - inicio_fila) * 1000),
        )
    try:
        encontrado, dados = _ler_cache(chave)
        if encontrado:
            registrar_origem("memoria", "deduplicado")
            return dados
        try:
            # Se ja temos dados oficiais expirados e validos, uma tentativa
            # basta: se falhar, a tela recebe o cache sem acumular retries.
            tentativas = 1 if _ler_obsoleto(chave) is not None else MAX_TENTATIVAS
            resposta = _requisitar(url, parametros, operacao, tentativas=tentativas)
        except httpx.HTTPError as erro:
            # Nao mascarar erros definitivos (por exemplo, consulta invalida).
            if isinstance(erro, httpx.HTTPStatusError) and erro.response.status_code not in _STATUS_TRANSITORIOS:
                raise
            anterior = _ler_obsoleto(chave)
            if anterior is not None:
                _logger.warning("MusicBrainz %s: reutilizando cache durante falha", operacao)
                registrar_origem("obsoleto", "falha_api")
                return anterior
            raise

        if operacao == "detalhe" and resposta.status_code == 404:
            registrar_origem("api", "nao_encontrado")
            return None
        try:
            bruto = resposta.json()
            dados = interpretar(bruto)
        except (ValueError, TypeError, AttributeError, KeyError) as erro:
            _logger.warning("MusicBrainz %s: resposta invalida", operacao)
            anterior = _ler_obsoleto(chave)
            if anterior is not None:
                registrar_origem("obsoleto", "resposta_invalida")
                return anterior
            if operacao == "busca":
                raise httpx.DecodingError("Resposta inesperada do MusicBrainz.") from erro
            raise ValueError("Resposta inesperada do MusicBrainz.") from erro
        # Publica primeiro na memoria, para deduplicar concorrencia.
        _guardar_cache(chave, dados, ttl)
    finally:
        _lock_rede.release()

    # I/O do Neon nao deve manter a fila da API externa bloqueada.
    persistente.guardar(chave, bruto, ttl)
    registrar_origem("api")
    return dados


def escapar_consulta(texto: str) -> str:
    """Protege caracteres especiais usados na busca."""
    return texto.replace("\\", "\\\\").replace('"', '\\"')


def extrair_artista(creditos: list) -> str | None:
    """Monta o nome exibido a partir dos creditos do MusicBrainz."""
    if not isinstance(creditos, list):
        raise ValueError("Creditos MusicBrainz invalidos.")
    partes = []

    for credito in creditos:
        if isinstance(credito, dict):
            nome = credito.get("name", "")
            separador = credito.get("joinphrase", "")
            if not isinstance(nome, str) or not isinstance(separador, str):
                raise ValueError("Creditos MusicBrainz invalidos.")
            partes.append(nome + separador)

    return "".join(partes).strip() or None


def pesquisar_obras(termo: str, artista: str | None = None) -> list[dict]:
    parametros = {
        "query": termo,
        "fmt": "json",
        "limit": 5,
        "dismax": "true",
    }

    if artista:
        titulo_seguro = escapar_consulta(termo)
        artista_seguro = escapar_consulta(artista)

        parametros["query"] = (
            f'releasegroup:"{titulo_seguro}" '
            f'AND artist:"{artista_seguro}"'
        )
        parametros["dismax"] = "false"

    return _consultar(
        URL_MUSICBRAINZ, parametros, "busca", TTL_BUSCA, _interpretar_busca,
    )


def _interpretar_busca(dados: dict) -> list[dict]:
    if not isinstance(dados, dict) or not isinstance(dados.get("release-groups"), list):
        raise ValueError("Resposta inesperada do MusicBrainz.")
    if any(not isinstance(grupo, dict) for grupo in dados["release-groups"]):
        raise ValueError("Resposta inesperada do MusicBrainz.")

    obras = []

    for grupo in dados.get("release-groups", []):
        obras.append(
            {
                "id_musicbrainz": grupo.get("id"),
                "titulo": grupo.get("title"),
                "artista": extrair_artista(
                    grupo.get("artist-credit", [])
                ),
                "tipo": grupo.get("primary-type"),
                "data_lancamento": grupo.get("first-release-date"),
            }
        )

    return obras


def consultar_obra_por_id(id_musicbrainz: str) -> dict | None:
    """Busca metadados oficiais de um release-group pelo seu MBID."""
    try:
        mbid = str(UUID(id_musicbrainz))
    except (ValueError, AttributeError, TypeError) as erro:
        raise ValueError("ID MusicBrainz invalido.") from erro

    return _consultar(
        f"{URL_MUSICBRAINZ}{mbid}",
        {"fmt": "json", "inc": "artist-credits"},
        "detalhe", TTL_DETALHE,
        lambda grupo: _interpretar_detalhe(grupo, mbid),
    )


def _interpretar_detalhe(grupo: dict, mbid: str) -> dict:
    if (
        not isinstance(grupo, dict)
        or grupo.get("id") != mbid
        or not isinstance(grupo.get("title"), str)
        or not grupo["title"].strip()
    ):
        raise ValueError("Resposta inesperada do MusicBrainz.")

    resultado = {
        "id_musicbrainz": mbid,
        "titulo": grupo["title"],
        "artista": extrair_artista(grupo.get("artist-credit", [])),
        "tipo": grupo.get("primary-type"),
        "data_lancamento": grupo.get("first-release-date"),
    }

    creditos = []

    for credito in grupo.get("artist-credit", []):
        if not isinstance(credito, dict):
            continue

        artista = credito.get("artist") or {}
        nome = credito.get("name")
        separador = credito.get("joinphrase", "")

        if not isinstance(nome, str) or not nome.strip():
            continue

        try:
            artista_id = str(UUID(str(artista.get("id"))))
        except (ValueError, TypeError, AttributeError):
            artista_id = None

        creditos.append({
            "id_musicbrainz": artista_id,
            "nome": nome,
            "separador": separador if isinstance(separador, str) else "",
        })

    if any(c["id_musicbrainz"] for c in creditos):
        resultado["creditos_artistas"] = creditos

    return resultado