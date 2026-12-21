import httpx

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Path, Query, Request
from sqlalchemy.orm import Session

from backend.app.rotas_detalhes import router as router_detalhes
from backend.app.rotas_conta import router as router_conta
from backend.app.rotas_recuperacao import router as router_recuperacao
from backend.app import recuperacao_email as rec
from backend.app.erros_validacao import configurar_erros_validacao
from backend.app.limites_cadastro import verificar_cadastro
from backend.app.limites_login import verificar
from backend.app.limites_http import origem_requisicao
from backend.app.rotas_feed import router as router_feed
from backend.app.rotas_listas_publicas import router as router_listas_publicas
from backend.app.rotas_exploracao import router as router_exploracao

from backend.app.auth import (
    autenticar_usuario,
    criar_token,
    obter_usuario_atual,
)
from backend.app.avaliacoes import (
    AvaliacaoJaExiste,
    AvaliacaoNaoEncontrada,
    ObraNaoEncontrada,
    calcular_media_avaliacoes,
    criar_avaliacao,
    editar_avaliacao,
    listar_avaliacoes,
)
from backend.app.biblioteca import (
    ItemJaExiste,
    ItemNaoEncontrado,
    adicionar_favorito,
    adicionar_quero_ouvir,
    listar_favoritos,
    listar_quero_ouvir,
    remover_favorito,
    remover_quero_ouvir,
)
from backend.app.catalogo import listar_obras
from backend.app.cors import configurar_cors
from backend.app.ingresso import IngressoConfiavel
from backend.app.consultas_frontend import enriquecer_com_obras
from backend.app.database import obter_sessao
from backend.app.descoberta import (
    listar_mais_ouvidas,
    listar_melhor_avaliadas,
)
from backend.app.erros_catalogo import configurar_erros_catalogo
from backend.app.interacoes import (
    listar_escutas,
    listar_obras_ouvidas,
    marcar_obra_ouvida,
    registrar_escuta,
)
from backend.app.itens_lista import (
    ItemJaExisteNaLista,
    ItemNaoEncontradoNaLista,
    PosicaoInvalida,
    adicionar_item_lista,
    listar_itens_lista,
    mover_item_lista,
    remover_item_lista,
)
from backend.app.listas import (
    ListaNaoEncontrada,
    consultar_lista_publica,
    detalhar_lista_autorizada,
    criar_lista,
    editar_lista,
    excluir_lista,
    listar_minhas_listas,
    obter_lista_do_dono,
)
from backend.app.models import Usuario
from backend.app.musicbrainz import pesquisar_obras
from backend.app.perfis import consultar_perfil_social
from backend.app.rotas_favoritos_perfil import router as router_favoritos_perfil
from backend.app.reviews import (
    ObraDeReviewNaoEncontrada,
    ReviewJaExiste,
    ReviewNaoEncontrada,
    criar_review,
    editar_review,
    excluir_review,
    listar_minhas_reviews,
    listar_reviews_da_obra,
)
from backend.app.schemas import (
    CredenciaisLogin,
    TokenAcesso,
    UsuarioCriar,
    UsuarioPublico,
)
from backend.app.schemas_interacoes import (
    AdicionarItemBibliotecaEntrada,
    AvaliacaoCriarEntrada,
    AvaliacaoEditarEntrada,
    AvaliacaoMediaPublica,
    AvaliacaoPublica,
    EscutaPublica,
    ItemBibliotecaPublico,
    MarcarOuvidaEntrada,
    ObraOuvidaPublica,
    RegistrarEscutaEntrada,
    ReviewCriarEntrada,
    ReviewEditarEntrada,
    ReviewPublica,
)
from backend.app.schemas_listas import (
    ItemListaAdicionarEntrada,
    ItemListaPublico,
    ListaCriarEntrada,
    ListaEditarEntrada,
    ListaPublica,
    ListaDetalhePublica,
    MoverItemListaEntrada,
)
from backend.app.schemas_perfis import PerfilSocialPublico
from backend.app.usuarios import (
    UsuarioJaExiste,
    buscar_usuario_por_username,
    cadastrar_usuario,
)


app = FastAPI(title="Lettermusic API")

configurar_cors(app)
app.add_middleware(IngressoConfiavel)

configurar_erros_catalogo(app)
configurar_erros_validacao(app)

app.include_router(router_detalhes)
app.include_router(router_conta)
app.include_router(router_recuperacao)
app.include_router(router_feed)
app.include_router(router_listas_publicas)
app.include_router(router_exploracao)
app.include_router(router_favoritos_perfil)


# -----------------------------------------
# SAUDE DA API
# -----------------------------------------


@app.get("/health")
def verificar_saude():
    return {"status": "ok"}


# -----------------------------------------
# CATALOGO MUSICAL
# -----------------------------------------


@app.get("/catalogo/buscar")
def buscar_obras(
    termo: str = Query(min_length=2, max_length=100),
    artista: str | None = Query(
        default=None,
        min_length=2,
        max_length=100,
    ),
):
    try:
        obras = pesquisar_obras(termo, artista)

    except httpx.HTTPError as erro:
        raise HTTPException(
            status_code=502,
            detail="Nao foi possivel consultar o MusicBrainz.",
        ) from erro

    return {"resultados": obras}


@app.get("/catalogo/obras")
def consultar_catalogo(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=20, ge=1, le=100),
    sessao: Session = Depends(obter_sessao),
):
    obras = listar_obras(sessao, pagina, por_pagina)

    return {
        "resultados": [
            {
                "id": obra.id,
                "id_musicbrainz": obra.id_musicbrainz,
                "titulo": obra.titulo,
                "artista": obra.artista,
                "tipo": obra.tipo,
                "data_lancamento": obra.data_lancamento,
            }
            for obra in obras
        ]
    }


# -----------------------------------------
# USUARIOS E PERFIS
# -----------------------------------------


@app.post(
    "/usuarios",
    response_model=UsuarioPublico,
    status_code=201,
)
def criar_usuario(
    dados: UsuarioCriar,
    tarefas: BackgroundTasks,
    request: Request,
    sessao: Session = Depends(obter_sessao),
):
    ip = origem_requisicao(request)
    verificar_cadastro(sessao.get_bind(), ip, str(dados.email))

    # Nao cria contas impossiveis de confirmar por erro de configuracao.
    if rec.verificacao_obrigatoria() and not rec.email_configurado():
        raise HTTPException(503, "Confirmacao de e-mail indisponivel.")

    try:
        usuario = cadastrar_usuario(sessao, dados)

        if rec.email_configurado():
            segredo = rec.emitir_token(
                sessao, usuario, "verificacao"
            )
            tarefas.add_task(
                rec.enviar_mensagem,
                usuario.email,
                "verificacao",
                segredo,
            )

        return usuario

    except UsuarioJaExiste:
        raise HTTPException(
            status_code=409,
            detail="Username ou e-mail indisponivel.",
        ) from None


@app.get(
    "/usuarios/{username}",
    response_model=UsuarioPublico,
)
def consultar_perfil(
    username: str = Path(
        min_length=3,
        max_length=30,
        pattern=r"^[a-zA-Z0-9_]+$",
    ),
    sessao: Session = Depends(obter_sessao),
):
    usuario = buscar_usuario_por_username(
        sessao,
        username,
    )

    if usuario is None:
        raise HTTPException(
            status_code=404,
            detail="Usuario nao encontrado.",
        )

    return usuario


# -----------------------------------------
# SPRINT 07 - PERFIL SOCIAL PUBLICO
# -----------------------------------------


@app.get(
    "/usuarios/{username}/social",
    response_model=PerfilSocialPublico,
    tags=["Perfis Sociais"],
)
def consultar_atividade_publica(
    username: str = Path(
        min_length=3,
        max_length=30,
        pattern=r"^[a-zA-Z0-9_]+$",
    ),
    sessao: Session = Depends(obter_sessao),
):
    """Consulta estatisticas e atividades publicas do perfil."""

    perfil = consultar_perfil_social(
        sessao,
        username,
    )

    if perfil is None:
        raise HTTPException(
            status_code=404,
            detail="Usuario nao encontrado.",
        )

    return perfil


# -----------------------------------------
# AUTENTICACAO
# -----------------------------------------


@app.post(
    "/auth/login",
    response_model=TokenAcesso,
)
def fazer_login(
    dados: CredenciaisLogin,
    request: Request,
    sessao: Session = Depends(obter_sessao),
):
    ip = origem_requisicao(request)

    verificar(sessao.get_bind(), ip, dados.identificador)

    usuario = autenticar_usuario(
        sessao,
        dados.identificador,
        dados.senha,
    )

    if rec.verificacao_obrigatoria() and not usuario.email_confirmado:
        raise HTTPException(
            status_code=403,
            detail="Confirme seu e-mail antes de entrar.",
        )

    return {
        "access_token": criar_token(
            usuario.id, usuario.sessao_versao
        ),
        "token_type": "bearer",
    }


@app.get(
    "/auth/me",
    response_model=UsuarioPublico,
)
def minha_conta(
    usuario: Usuario = Depends(obter_usuario_atual),
):
    return usuario


# -----------------------------------------
# OBRAS OUVIDAS
# -----------------------------------------


@app.post(
    "/interacoes/obras-ouvidas",
    response_model=ObraOuvidaPublica,
)
def marcar_como_ouvida(
    dados: MarcarOuvidaEntrada,
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return marcar_obra_ouvida(
        sessao,
        usuario.id,
        dados,
    )


@app.get(
    "/interacoes/obras-ouvidas",
    response_model=list[ObraOuvidaPublica],
)
def consultar_obras_ouvidas(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=100),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return enriquecer_com_obras(
        sessao, listar_obras_ouvidas(sessao, usuario.id, pagina, por_pagina)
    )


# -----------------------------------------
# HISTORICO DE ESCUTAS
# -----------------------------------------


@app.post(
    "/interacoes/escutas",
    response_model=EscutaPublica,
    status_code=201,
)
def criar_registro_escuta(
    dados: RegistrarEscutaEntrada,
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return registrar_escuta(
        sessao,
        usuario.id,
        dados,
    )


@app.get(
    "/interacoes/escutas",
    response_model=list[EscutaPublica],
)
def consultar_historico_escutas(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=100),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return enriquecer_com_obras(
        sessao, listar_escutas(sessao, usuario.id, pagina, por_pagina)
    )


# -----------------------------------------
# AVALIACOES
# -----------------------------------------


@app.post(
    "/interacoes/avaliacoes",
    response_model=AvaliacaoPublica,
    status_code=201,
)
def registrar_avaliacao(
    dados: AvaliacaoCriarEntrada,
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return criar_avaliacao(
            sessao,
            usuario.id,
            dados,
        )

    except AvaliacaoJaExiste:
        raise HTTPException(
            status_code=409,
            detail="Voce ja avaliou esta obra.",
        ) from None


@app.get(
    "/interacoes/avaliacoes",
    response_model=list[AvaliacaoPublica],
)
def consultar_minhas_avaliacoes(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=100),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return enriquecer_com_obras(
        sessao, listar_avaliacoes(sessao, usuario.id, pagina, por_pagina)
    )


@app.patch(
    "/interacoes/avaliacoes/{obra_id}",
    response_model=AvaliacaoPublica,
)
def atualizar_minha_avaliacao(
    dados: AvaliacaoEditarEntrada,
    obra_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return editar_avaliacao(
            sessao,
            usuario.id,
            obra_id,
            dados,
        )

    except AvaliacaoNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Avaliacao nao encontrada.",
        ) from None


@app.get(
    "/interacoes/avaliacoes/{obra_id}/media",
    response_model=AvaliacaoMediaPublica,
)
def consultar_media_avaliacoes(
    obra_id: int = Path(gt=0),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return calcular_media_avaliacoes(
            sessao,
            obra_id,
        )

    except ObraNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Obra nao encontrada.",
        ) from None


# -----------------------------------------
# REVIEWS
# -----------------------------------------


@app.post(
    "/interacoes/reviews",
    response_model=ReviewPublica,
    status_code=201,
)
def publicar_review(
    dados: ReviewCriarEntrada,
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return criar_review(
            sessao,
            usuario.id,
            dados,
        )

    except ReviewJaExiste:
        raise HTTPException(
            status_code=409,
            detail="Voce ja publicou uma review desta obra.",
        ) from None


@app.get(
    "/interacoes/reviews",
    response_model=list[ReviewPublica],
)
def consultar_minhas_reviews(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=100),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return enriquecer_com_obras(
        sessao, listar_minhas_reviews(sessao, usuario.id, pagina, por_pagina)
    )


@app.get(
    "/interacoes/reviews/obra/{obra_id}",
    response_model=list[ReviewPublica],
)
def consultar_reviews_publicas(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=100),
    obra_id: int = Path(gt=0),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return enriquecer_com_obras(
            sessao, listar_reviews_da_obra(sessao, obra_id, pagina, por_pagina)
        )

    except ObraDeReviewNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Obra nao encontrada.",
        ) from None


@app.patch(
    "/interacoes/reviews/{obra_id}",
    response_model=ReviewPublica,
)
def atualizar_minha_review(
    dados: ReviewEditarEntrada,
    obra_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return editar_review(
            sessao,
            usuario.id,
            obra_id,
            dados,
        )

    except ReviewNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Review nao encontrada.",
        ) from None


@app.delete(
    "/interacoes/reviews/{obra_id}",
    status_code=204,
)
def remover_minha_review(
    obra_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        excluir_review(
            sessao,
            usuario.id,
            obra_id,
        )

    except ReviewNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Review nao encontrada.",
        ) from None


# -----------------------------------------
# SPRINT 04 - FAVORITOS
# -----------------------------------------


@app.post(
    "/biblioteca/favoritos",
    response_model=ItemBibliotecaPublico,
    status_code=201,
    tags=["Biblioteca Musical"],
)
def criar_favorito(
    dados: AdicionarItemBibliotecaEntrada,
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return adicionar_favorito(
            sessao,
            usuario.id,
            dados.obra,
        )

    except ItemJaExiste:
        raise HTTPException(
            status_code=409,
            detail="Esta obra ja esta nos seus favoritos.",
        ) from None


@app.get(
    "/biblioteca/favoritos",
    response_model=list[ItemBibliotecaPublico],
    tags=["Biblioteca Musical"],
)
def consultar_favoritos(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=100),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return enriquecer_com_obras(
        sessao, listar_favoritos(sessao, usuario.id, pagina, por_pagina)
    )


@app.delete(
    "/biblioteca/favoritos/{obra_id}",
    status_code=204,
    tags=["Biblioteca Musical"],
)
def excluir_favorito(
    obra_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        remover_favorito(
            sessao,
            usuario.id,
            obra_id,
        )

    except ItemNaoEncontrado:
        raise HTTPException(
            status_code=404,
            detail="Favorito nao encontrado.",
        ) from None


# -----------------------------------------
# SPRINT 04 - QUERO OUVIR
# -----------------------------------------


@app.post(
    "/biblioteca/quero-ouvir",
    response_model=ItemBibliotecaPublico,
    status_code=201,
    tags=["Biblioteca Musical"],
)
def criar_quero_ouvir(
    dados: AdicionarItemBibliotecaEntrada,
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return adicionar_quero_ouvir(
            sessao,
            usuario.id,
            dados.obra,
        )

    except ItemJaExiste:
        raise HTTPException(
            status_code=409,
            detail="Esta obra ja esta na sua lista Quero ouvir.",
        ) from None


@app.get(
    "/biblioteca/quero-ouvir",
    response_model=list[ItemBibliotecaPublico],
    tags=["Biblioteca Musical"],
)
def consultar_quero_ouvir(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=100),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return enriquecer_com_obras(
        sessao, listar_quero_ouvir(sessao, usuario.id, pagina, por_pagina)
    )


@app.delete(
    "/biblioteca/quero-ouvir/{obra_id}",
    status_code=204,
    tags=["Biblioteca Musical"],
)
def excluir_quero_ouvir(
    obra_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        remover_quero_ouvir(
            sessao,
            usuario.id,
            obra_id,
        )

    except ItemNaoEncontrado:
        raise HTTPException(
            status_code=404,
            detail="Item nao encontrado na lista Quero ouvir.",
        ) from None


# -----------------------------------------
# SPRINT 05 - LISTAS MUSICAIS
# -----------------------------------------


@app.post(
    "/listas",
    response_model=ListaPublica,
    status_code=201,
    tags=["Listas Musicais"],
)
def publicar_nova_lista(
    dados: ListaCriarEntrada,
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return criar_lista(
        sessao,
        usuario.id,
        dados.titulo,
        dados.descricao,
        dados.publica,
    )


@app.get(
    "/listas/minhas",
    response_model=list[ListaPublica],
    tags=["Listas Musicais"],
)
def consultar_minhas_listas(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=100),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return listar_minhas_listas(sessao, usuario.id, pagina, por_pagina)


@app.get(
    "/listas/minhas/{lista_id}",
    response_model=ListaDetalhePublica,
    tags=["Listas Musicais"],
)
def consultar_minha_lista(
    lista_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        lista = obter_lista_do_dono(
            sessao,
            usuario.id,
            lista_id,
        )
        return detalhar_lista_autorizada(sessao, lista)

    except ListaNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Lista nao encontrada.",
        ) from None


@app.get(
    "/listas/{lista_id}",
    response_model=ListaDetalhePublica,
    tags=["Listas Musicais"],
)
def consultar_lista_para_publico(
    lista_id: int = Path(gt=0),
    sessao: Session = Depends(obter_sessao),
):
    lista = consultar_lista_publica(
        sessao,
        lista_id,
    )

    if lista is None:
        raise HTTPException(
            status_code=404,
            detail="Lista nao encontrada.",
        )

    return detalhar_lista_autorizada(sessao, lista)


@app.put(
    "/listas/{lista_id}",
    response_model=ListaPublica,
    tags=["Listas Musicais"],
)
def atualizar_lista(
    dados: ListaEditarEntrada,
    lista_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return editar_lista(
            sessao,
            usuario.id,
            lista_id,
            dados.titulo,
            dados.descricao,
            dados.publica,
        )

    except ListaNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Lista nao encontrada.",
        ) from None


@app.delete(
    "/listas/{lista_id}",
    status_code=204,
    tags=["Listas Musicais"],
)
def remover_lista(
    lista_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        excluir_lista(
            sessao,
            usuario.id,
            lista_id,
        )

    except ListaNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Lista nao encontrada.",
        ) from None


# -----------------------------------------
# SPRINT 05 - ITENS DAS LISTAS
# -----------------------------------------


@app.post(
    "/listas/{lista_id}/itens",
    response_model=ItemListaPublico,
    status_code=201,
    tags=["Listas Musicais"],
)
def adicionar_album_na_lista(
    dados: ItemListaAdicionarEntrada,
    lista_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return adicionar_item_lista(
            sessao,
            usuario.id,
            lista_id,
            dados.obra,
        )

    except ListaNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Lista nao encontrada.",
        ) from None

    except ItemJaExisteNaLista:
        raise HTTPException(
            status_code=409,
            detail="Esta obra ja pertence a lista.",
        ) from None


@app.get(
    "/listas/minhas/{lista_id}/itens",
    response_model=list[ItemListaPublico],
    tags=["Listas Musicais"],
)
def consultar_itens_da_minha_lista(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=100),
    lista_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        obter_lista_do_dono(
            sessao,
            usuario.id,
            lista_id,
        )

        return enriquecer_com_obras(
            sessao, listar_itens_lista(sessao, lista_id, usuario.id, pagina, por_pagina)
        )

    except ListaNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Lista nao encontrada.",
        ) from None


@app.get(
    "/listas/{lista_id}/itens",
    response_model=list[ItemListaPublico],
    tags=["Listas Musicais"],
)
def consultar_itens_publicos(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=100),
    lista_id: int = Path(gt=0),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return enriquecer_com_obras(
            sessao, listar_itens_lista(sessao, lista_id, pagina=pagina, por_pagina=por_pagina)
        )

    except ListaNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Lista nao encontrada.",
        ) from None


@app.patch(
    "/listas/{lista_id}/itens/{obra_id}",
    response_model=ItemListaPublico,
    tags=["Listas Musicais"],
)
def reorganizar_album_na_lista(
    dados: MoverItemListaEntrada,
    lista_id: int = Path(gt=0),
    obra_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        return mover_item_lista(
            sessao,
            usuario.id,
            lista_id,
            obra_id,
            dados.nova_posicao,
        )

    except ListaNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Lista nao encontrada.",
        ) from None

    except ItemNaoEncontradoNaLista:
        raise HTTPException(
            status_code=404,
            detail="Album nao encontrado na lista.",
        ) from None

    except PosicaoInvalida:
        raise HTTPException(
            status_code=422,
            detail="Posicao invalida para esta lista.",
        ) from None


@app.delete(
    "/listas/{lista_id}/itens/{obra_id}",
    status_code=204,
    tags=["Listas Musicais"],
)
def remover_album_da_lista(
    lista_id: int = Path(gt=0),
    obra_id: int = Path(gt=0),
    usuario: Usuario = Depends(obter_usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    try:
        remover_item_lista(
            sessao,
            usuario.id,
            lista_id,
            obra_id,
        )

    except ListaNaoEncontrada:
        raise HTTPException(
            status_code=404,
            detail="Lista nao encontrada.",
        ) from None

    except ItemNaoEncontradoNaLista:
        raise HTTPException(
            status_code=404,
            detail="Album nao encontrado na lista.",
        ) from None


# -----------------------------------------
# SPRINT 06 - DESCOBERTA MUSICAL
# -----------------------------------------


@app.get(
    "/descoberta/mais-ouvidas",
    response_model=list[dict],
    tags=["Descoberta Musical"],
)
def consultar_mais_ouvidas(
    limite: int = Query(default=10, ge=1, le=50),
    sessao: Session = Depends(obter_sessao),
):
    """Consulta obras com maior quantidade de escutas."""

    return listar_mais_ouvidas(
        sessao,
        limite,
    )


@app.get(
    "/descoberta/melhor-avaliadas",
    response_model=list[dict],
    tags=["Descoberta Musical"],
)
def consultar_melhor_avaliadas(
    limite: int = Query(default=10, ge=1, le=50),
    sessao: Session = Depends(obter_sessao),
):
    """Consulta obras com maiores medias de avaliacao."""

    return listar_melhor_avaliadas(
        sessao,
        limite,
    )
