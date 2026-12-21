"""Novos contratos de leitura do catalogo."""
from datetime import datetime, timezone
from random import Random
from typing import Literal
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import BigInteger, cast, func, or_, select
from sqlalchemy.orm import Session

from backend.app import exploracao as ex
from backend.app.database import obter_sessao
from backend.app.models import Avaliacao, Obra

router = APIRouter(prefix="/catalogo/explorar", tags=["Exploracao Musical"])


def consultar(funcao, *args):
    try:
        return funcao(*args)
    except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
        raise HTTPException(
            status_code=502,
            detail="Catalogo musical temporariamente indisponivel.",
        ) from None


@router.get("/busca", response_model=ex.PaginaExploracao)
def buscar(
    termo: str = Query(min_length=2, max_length=100),
    categoria: ex.Categoria = "albuns",
    pagina: int = Query(default=1, ge=1, le=1000),
    limite: int = Query(default=12, ge=1, le=24),
    artista_id: UUID | None = None,
):
    termo = termo.strip()
    if len(termo) < 2:
        raise HTTPException(422, "Informe pelo menos dois caracteres.")
    if artista_id is not None and categoria == "artistas":
        raise HTTPException(422, "Contexto invalido para busca de artistas.")

    return consultar(
        ex.pesquisar, termo, categoria, pagina, limite,
        str(artista_id) if artista_id else None,
    )


@router.get("/artistas/{mbid}", response_model=ex.ItemExploracao)
def artista(mbid: UUID):
    resultado = consultar(ex.consultar_artista, str(mbid))
    if resultado is None:
        raise HTTPException(404, "Artista nao encontrado.")
    return resultado


@router.get("/artistas/{mbid}/discografia", response_model=ex.PaginaExploracao)
def discografia(
    mbid: UUID,
    pagina: int = Query(default=1, ge=1, le=1000),
    limite: int = Query(default=12, ge=1, le=24),
    tipo: ex.TipoDiscografia = "todos",
    ordem: ex.OrdemDiscografia = "catalogo",
):
    try:
        return consultar(ex.consultar_discografia, str(mbid), pagina, limite, tipo, ordem)
    except ex.DiscografiaExtensa:
        raise HTTPException(422, "Discografia extensa para ordenacao por data.") from None


@router.get("/albuns/{mbid}/faixas", response_model=ex.FaixasAlbum)
def faixas(mbid: UUID):
    return consultar(ex.consultar_faixas, str(mbid))


@router.get("/local", response_model=ex.PaginaCatalogoLocal)
def catalogo_local(
    termo: str = Query(default="", max_length=100),
    tipo: Literal["todos", "Album", "Single", "EP"] = "todos",
    pagina: int = Query(default=1, ge=1, le=1000),
    limite: int = Query(default=12, ge=1, le=24),
    ordem: Literal["catalogo", "rotacao"] = "catalogo",
    sessao: Session = Depends(obter_sessao),
):
    consulta = select(Obra)
    termo = termo.strip()

    if termo:
        consulta = consulta.where(or_(
            Obra.titulo.icontains(termo, autoescape=True),
            Obra.artista.icontains(termo, autoescape=True),
        ))

    if tipo != "todos":
        consulta = consulta.where(Obra.tipo == tipo)

    # Stable throughout the UTC day, changes daily without relying on listening volume.
    if ordem == "rotacao":
        dia = datetime.now(timezone.utc).date().toordinal()
        multiplicador = Random(dia).randrange(100_000_000, 2_147_483_647)
        consulta = consulta.order_by(
            (cast(Obra.id, BigInteger) * multiplicador) % 2_147_483_647,
            Obra.id,
        )
    else:
        consulta = consulta.order_by(Obra.titulo, Obra.id)

    obras = list(sessao.scalars(
        consulta
        .offset((pagina - 1) * limite)
        .limit(limite + 1)
    ))

    # Aggregate only the works visible on this page, including those outside rankings.
    ids = [obra.id for obra in obras[:limite]]
    notas = {
        obra_id: (round(float(media) / 2, 2), quantidade)
        for obra_id, media, quantidade in sessao.execute(
            select(Avaliacao.obra_id, func.avg(Avaliacao.nota_passos), func.count(Avaliacao.id))
            .where(Avaliacao.obra_id.in_(ids))
            .group_by(Avaliacao.obra_id)
        )
    } if ids else {}

    return ex.PaginaCatalogoLocal(
        pagina=pagina,
        tem_proxima=len(obras) > limite,
        resultados=[
            ex.ItemCatalogoLocal(
                id_musicbrainz=obra.id_musicbrainz,
                titulo=obra.titulo,
                artista=obra.artista,
                tipo=obra.tipo,
                data=obra.data_lancamento,
                media_avaliacoes=notas.get(obra.id, (None, 0))[0],
                quantidade_avaliacoes=notas.get(obra.id, (None, 0))[1],
            )
            for obra in obras[:limite]
        ],
    )
