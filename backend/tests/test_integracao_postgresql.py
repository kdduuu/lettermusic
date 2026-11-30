"""Testes reais de concorrencia em PostgreSQL, isolados de bancos de uso normal.

Ative definindo LETTERMUSIC_TEST_DATABASE_URL com uma URL PostgreSQL cujo
nome de banco termine em _test. Sem a variavel, estes testes sao ignorados.
Nenhuma tabela em public e modificada: cada teste usa seu proprio schema
temporario, criado e removido automaticamente.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from backend.app.biblioteca import ItemJaExiste, adicionar_favorito
from backend.app.catalogo import registrar_obra
from backend.app.interacoes import garantir_obra_ouvida
from backend.app.models import Base, Favorito, Obra, ObraOuvida, Usuario
from backend.app.schemas_interacoes import ObraInteracao


MBID = "b1392450-e666-3926-a536-22c65f834433"


@pytest.fixture
def banco_postgresql():
    """Cria um schema exclusivo e temporario em um banco marcado _test."""

    endereco = os.getenv("LETTERMUSIC_TEST_DATABASE_URL")
    if not endereco:
        pytest.skip("Configure LETTERMUSIC_TEST_DATABASE_URL para rodar no PostgreSQL")

    url = make_url(endereco)
    if (
        url.get_backend_name() != "postgresql"
        or not url.database
        or not url.database.endswith("_test")
    ):
        pytest.fail(
            "Protecao ativa: use PostgreSQL e um banco com nome terminado em _test."
        )

    motor_principal = create_engine(url, pool_pre_ping=True)
    esquema = f"lt_integracao_{uuid4().hex[:12]}"
    esquema_criado = False

    try:
        with motor_principal.begin() as conexao:
            conexao.execute(CreateSchema(esquema))
            esquema_criado = True

        motor = motor_principal.execution_options(
            schema_translate_map={None: esquema}
        )
        Base.metadata.create_all(motor)
        yield motor
    finally:
        if esquema_criado:
            with motor_principal.begin() as conexao:
                conexao.execute(DropSchema(esquema, cascade=True))
        motor_principal.dispose()


def executar_simultaneamente(operacao):
    """Inicia duas sessoes em paralelo; propaga erros e limita a espera."""
    inicio = Barrier(2)

    def executar():
        inicio.wait(timeout=10)
        return operacao()

    with ThreadPoolExecutor(max_workers=2) as executor:
        resultados = [executor.submit(executar) for _ in range(2)]
        return [resultado.result(timeout=25) for resultado in resultados]


def test_mesmo_mbid_em_duas_transacoes(banco_postgresql):
    """Duas insercoes concorrentes resolvem para uma unica obra."""

    def cadastrar():
        with Session(banco_postgresql) as sessao:
            obra = registrar_obra(
                sessao,
                id_musicbrainz=MBID,
                titulo="OK Computer",
                artista="Radiohead",
                tipo="Album",
            )
            obra_id = obra.id
            sessao.commit()
            return obra_id

    ids = executar_simultaneamente(cadastrar)
    assert ids[0] == ids[1]

    with Session(banco_postgresql) as sessao:
        assert sessao.scalar(select(func.count()).select_from(Obra)) == 1


def preparar_usuario_e_obra(motor):
    """Prepara chaves existentes sem depender de requisicoes externas."""
    with Session(motor) as sessao:
        usuario = Usuario(
            username="teste_concorrencia",
            nome_exibicao="Teste Concorrencia",
            email="concorrencia@example.com",
            senha_hash="hash-ficticio",
        )
        obra = Obra(
            id_musicbrainz=MBID,
            titulo="OK Computer",
            artista="Radiohead",
            tipo="Album",
        )
        sessao.add_all([usuario, obra])
        sessao.flush()
        ids = (usuario.id, obra.id)
        sessao.commit()
        return ids


def test_ja_ouvi_simultaneo_sem_duplicar(banco_postgresql):
    """Marcacoes concorrentes devem apontar para o mesmo registro."""
    usuario_id, obra_id = preparar_usuario_e_obra(banco_postgresql)

    def marcar():
        with Session(banco_postgresql) as sessao:
            marcacao = garantir_obra_ouvida(sessao, usuario_id, obra_id)
            marcacao_id = marcacao.id
            sessao.commit()
            return marcacao_id

    ids = executar_simultaneamente(marcar)
    assert ids[0] == ids[1]

    with Session(banco_postgresql) as sessao:
        assert sessao.scalar(select(func.count()).select_from(ObraOuvida)) == 1


def test_favoritos_concorrentes_um_sucesso_um_conflito(banco_postgresql):
    """Favorito duplicado nao deve virar erro inesperado do banco."""
    usuario_id, _ = preparar_usuario_e_obra(banco_postgresql)
    entrada = ObraInteracao(id_musicbrainz=MBID)

    def favoritar():
        with Session(banco_postgresql) as sessao:
            try:
                adicionar_favorito(sessao, usuario_id, entrada)
                return "criado"
            except ItemJaExiste:
                return "duplicado"

    resultados = executar_simultaneamente(favoritar)
    assert sorted(resultados) == ["criado", "duplicado"]

    with Session(banco_postgresql) as sessao:
        assert sessao.scalar(select(func.count()).select_from(Favorito)) == 1


def test_rollback_da_obra_em_postgresql(banco_postgresql):
    """Um cadastro nao confirmado nao pode persistir no banco."""
    with Session(banco_postgresql) as sessao:
        registrar_obra(sessao, MBID, "OK Computer", artista="Radiohead")
        sessao.rollback()

    with Session(banco_postgresql) as sessao:
        assert sessao.scalar(select(func.count()).select_from(Obra)) == 0


@pytest.mark.parametrize("finalidade", ["senha", "verificacao"])
def test_tokens_distintos_da_mesma_conta_em_concorrencia(banco_postgresql, finalidade):
    """Duas operacoes concorrentes nao podem consumir dois links da mesma conta."""
    from fastapi import HTTPException
    from backend.app import recuperacao_email as rec
    from backend.app.models import TokenConta
    from backend.app.usuarios import protetor_senhas

    usuario_id, _ = preparar_usuario_e_obra(banco_postgresql)
    with Session(banco_postgresql) as sessao:
        usuario = sessao.get(Usuario, usuario_id)
        versao = usuario.sessao_versao
        tokens = [rec.emitir_token(sessao, usuario, finalidade) for _ in range(2)]

    inicio = Barrier(2)

    def executar(indice):
        with Session(banco_postgresql) as sessao:
            inicio.wait(timeout=10)
            try:
                if finalidade == "senha":
                    rec.redefinir_senha(sessao, tokens[indice], f"NovaSenhaSegura#{indice}2026")
                else:
                    rec.confirmar_email(sessao, tokens[indice])
                return indice
            except HTTPException as erro:
                assert erro.status_code == 400
                return None

    with ThreadPoolExecutor(max_workers=2) as executor:
        tarefas = [executor.submit(executar, i) for i in range(2)]
        resultados = [tarefa.result(timeout=25) for tarefa in tarefas]
    assert sum(r is not None for r in resultados) == 1
    vencedor = next(r for r in resultados if r is not None)
    with Session(banco_postgresql) as sessao:
        usuario = sessao.get(Usuario, usuario_id)
        assert sessao.scalar(select(func.count()).select_from(TokenConta).where(
            TokenConta.usuario_id == usuario_id, TokenConta.usado_em.is_(None)
        )) == 0
        if finalidade == "senha":
            assert usuario.sessao_versao == versao + 1
            assert protetor_senhas.verify(f"NovaSenhaSegura#{vencedor}2026", usuario.senha_hash)
        else:
            assert usuario.email_confirmado


def test_troca_manual_e_recuperacao_concorrentes(banco_postgresql):
    """Troca autenticada e recuperacao usam a mesma ordem de bloqueios."""
    from fastapi import HTTPException
    from backend.app import recuperacao_email as rec
    from backend.app.rotas_conta import alterar_senha
    from backend.app.schemas_conta import AlterarSenhaEntrada
    from backend.app.usuarios import protetor_senhas

    usuario_id, _ = preparar_usuario_e_obra(banco_postgresql)
    original = "SenhaOriginal#2026"
    with Session(banco_postgresql) as sessao:
        usuario = sessao.get(Usuario, usuario_id)
        usuario.senha_hash = protetor_senhas.hash(original)
        sessao.commit()
        versao = usuario.sessao_versao
        token = rec.emitir_token(sessao, usuario, "senha")

    inicio = Barrier(2)

    def manual():
        with Session(banco_postgresql) as sessao:
            usuario = sessao.get(Usuario, usuario_id)
            inicio.wait(timeout=10)
            try:
                alterar_senha(AlterarSenhaEntrada(senha_atual=original, senha_nova="SenhaManual#2026"), usuario, sessao)
                return "manual"
            except HTTPException as erro:
                assert erro.status_code in (400, 409)
                return None

    def recuperacao():
        with Session(banco_postgresql) as sessao:
            inicio.wait(timeout=10)
            try:
                rec.redefinir_senha(sessao, token, "SenhaRecuperada#2026")
                return "recuperacao"
            except HTTPException as erro:
                assert erro.status_code == 400
                return None

    with ThreadPoolExecutor(max_workers=2) as executor:
        tarefas = [executor.submit(manual), executor.submit(recuperacao)]
        resultados = [tarefa.result(timeout=25) for tarefa in tarefas]
    assert sum(r is not None for r in resultados) == 1
    with Session(banco_postgresql) as sessao:
        usuario = sessao.get(Usuario, usuario_id)
        assert usuario.sessao_versao == versao + 1
        senha = "SenhaManual#2026" if "manual" in resultados else "SenhaRecuperada#2026"
        assert protetor_senhas.verify(senha, usuario.senha_hash)


def test_limite_persistente_reserva_atomica(banco_postgresql):
    from backend.app.limites_persistentes import LimiteExcedido, RegraLimite, reservar
    from backend.app.models import LimiteRequisicao

    regra = RegraLimite("a" * 64, 1, 60)

    def tentar():
        try:
            reservar(banco_postgresql, [regra], agora=100)
            return True
        except LimiteExcedido:
            return False

    assert sorted(executar_simultaneamente(tentar)) == [False, True]
    with Session(banco_postgresql) as sessao:
        registro = sessao.get(LimiteRequisicao, regra.chave)
        assert registro.quantidade == 1


@pytest.mark.parametrize("tipo", ["avaliacao", "review"])
def test_interacao_concorrente_nao_duplica_escuta(banco_postgresql, monkeypatch, tipo):
    from backend.app import avaliacoes, reviews
    from backend.app.models import Avaliacao, Escuta, Review
    from backend.app.schemas_interacoes import AvaliacaoCriarEntrada, ReviewCriarEntrada

    usuario_id, obra_id = preparar_usuario_e_obra(banco_postgresql)
    obra = ObraInteracao(id_musicbrainz=MBID)

    if tipo == "avaliacao":
        modulo = avaliacoes
        criar = modulo.criar_avaliacao
        duplicidade = modulo.AvaliacaoJaExiste
        modelo = Avaliacao
        entrada = AvaliacaoCriarEntrada(obra=obra, nota=5)
    else:
        modulo = reviews
        criar = modulo.criar_review
        duplicidade = modulo.ReviewJaExiste
        modelo = Review
        entrada = ReviewCriarEntrada(obra=obra, texto="Excelente album.")

    # Ambas as transacoes ja passaram pela consulta de duplicidade.
    # A barreira fica antes da primeira operacao que pode fazer flush.
    barreira = Barrier(2)
    original = modulo.garantir_obra_ouvida

    def sincronizar(*args, **kwargs):
        barreira.wait(timeout=10)
        return original(*args, **kwargs)

    monkeypatch.setattr(modulo, "garantir_obra_ouvida", sincronizar)

    def publicar():
        with Session(banco_postgresql) as sessao:
            try:
                criar(sessao, usuario_id, entrada)
                return "criado"
            except duplicidade:
                return "duplicado"

    assert sorted(executar_simultaneamente(publicar)) == ["criado", "duplicado"]

    with Session(banco_postgresql) as sessao:
        for tabela in (modelo, ObraOuvida, Escuta):
            assert sessao.scalar(select(func.count()).select_from(tabela).where(
                tabela.usuario_id == usuario_id,
                tabela.obra_id == obra_id,
            )) == 1


def test_albuns_distintos_concorrentes_ocupam_posicoes_distintas(banco_postgresql):
    from backend.app.itens_lista import adicionar_item_lista
    from backend.app.listas import criar_lista
    from backend.app.models import ItemLista

    usuario_id, _ = preparar_usuario_e_obra(banco_postgresql)
    segundo_mbid = "00000000-0000-0000-0000-000000000001"

    with Session(banco_postgresql) as sessao:
        lista = criar_lista(sessao, usuario_id, "Lista concorrente")
        lista_id = lista.id
        registrar_obra(sessao, segundo_mbid, "Disco A", tipo="Album", artista="Artista A")
        sessao.commit()

    inicio = Barrier(2)

    def adicionar(mbid):
        with Session(banco_postgresql) as sessao:
            inicio.wait(timeout=10)
            item = adicionar_item_lista(sessao, usuario_id, lista_id, ObraInteracao(id_musicbrainz=mbid))
            return item.posicao

    with ThreadPoolExecutor(max_workers=2) as executor:
        tarefas = [executor.submit(adicionar, mbid) for mbid in (MBID, segundo_mbid)]
        assert sorted(t.result(timeout=25) for t in tarefas) == [1, 2]

    with Session(banco_postgresql) as sessao:
        itens = sessao.scalars(select(ItemLista).where(
            ItemLista.lista_id == lista_id
        ).order_by(ItemLista.posicao)).all()
        assert [item.posicao for item in itens] == [1, 2]
        assert len({item.obra_id for item in itens}) == 2


def test_favoritos_perfil_concorrentes_preservam_selecao_inteira(banco_postgresql):
    from uuid import UUID
    from backend.app.favoritos_perfil import substituir_favoritos_perfil, consultar_favoritos_perfil
    from backend.app.models import FavoritoPerfil

    usuario_id, _ = preparar_usuario_e_obra(banco_postgresql)
    mbids = [f"00000000-0000-0000-0000-{n:012d}" for n in (1, 2, 3)]
    with Session(banco_postgresql) as sessao:
        for n, mbid in enumerate(mbids, 1):
            registrar_obra(sessao, mbid, f"Disco {n}", tipo="Album", artista="Artista")
        sessao.commit()

    selecoes = [[MBID, mbids[0]], [mbids[1], mbids[2]]]
    inicio = Barrier(2)

    def substituir(ids):
        with Session(banco_postgresql) as sessao:
            inicio.wait(timeout=10)
            resultado = substituir_favoritos_perfil(sessao, usuario_id, [UUID(mbid) for mbid in ids])
            return [album["id_musicbrainz"] for album in resultado]

    with ThreadPoolExecutor(max_workers=2) as executor:
        tarefas = [executor.submit(substituir, ids) for ids in selecoes]
        assert [t.result(timeout=25) for t in tarefas] == selecoes

    with Session(banco_postgresql) as sessao:
        final = consultar_favoritos_perfil(sessao, usuario_id)
        assert [album["id_musicbrainz"] for album in final] in selecoes
        posicoes = sessao.scalars(select(FavoritoPerfil.posicao).where(
            FavoritoPerfil.usuario_id == usuario_id
        ).order_by(FavoritoPerfil.posicao)).all()
        assert posicoes == [1, 2]


def test_posicao_unica_e_reordenacao_postgresql(banco_postgresql):
    from sqlalchemy.exc import IntegrityError
    from backend.app.itens_lista import adicionar_item_lista, mover_item_lista, remover_item_lista
    from backend.app.listas import criar_lista
    from backend.app.models import ItemLista

    usuario_id, _ = preparar_usuario_e_obra(banco_postgresql)
    mbids = [MBID] + [f"00000000-0000-0000-0000-{n:012d}" for n in (1, 2, 3)]

    with Session(banco_postgresql) as sessao:
        lista_id = criar_lista(sessao, usuario_id, "Ordem de teste").id
        outra_lista_id = criar_lista(sessao, usuario_id, "Outra lista").id
        for n, mbid in enumerate(mbids[1:], 1):
            registrar_obra(sessao, mbid, f"Disco {n}", tipo="Album")
        sessao.commit()

        ids = [
            adicionar_item_lista(sessao, usuario_id, lista_id, ObraInteracao(id_musicbrainz=mbid)).obra_id
            for mbid in mbids[:3]
        ]
        outra = adicionar_item_lista(
            sessao, usuario_id, outra_lista_id, ObraInteracao(id_musicbrainz=mbids[3])
        )
        assert outra.posicao == 1
        quarto_id = outra.obra_id

        # Simula uma escrita que ignora o servico de listas.
        sessao.add(ItemLista(lista_id=lista_id, obra_id=quarto_id, posicao=1))
        with pytest.raises(IntegrityError) as erro:
            sessao.commit()
        assert erro.value.orig.diag.constraint_name == "uq_itens_lista_posicao"
        sessao.rollback()

        mover_item_lista(sessao, usuario_id, lista_id, ids[2], 1)
        remover_item_lista(sessao, usuario_id, lista_id, ids[0])
        itens = sessao.scalars(select(ItemLista).where(
            ItemLista.lista_id == lista_id
        ).order_by(ItemLista.posicao)).all()

        assert [(item.obra_id, item.posicao) for item in itens] == [(ids[2], 1), (ids[1], 2)]
        assert sessao.scalar(select(ItemLista.posicao).where(
            ItemLista.lista_id == outra_lista_id
        )) == 1


@pytest.mark.parametrize("operacao", ["mover", "remover"])
def test_rollback_reordenacao_preserva_lista(banco_postgresql, monkeypatch, operacao):
    from backend.app import itens_lista
    from backend.app.listas import criar_lista
    from backend.app.models import ItemLista

    usuario_id, _ = preparar_usuario_e_obra(banco_postgresql)
    mbids = [MBID] + [f"00000000-0000-0000-0000-{n:012d}" for n in (1, 2)]

    with Session(banco_postgresql) as sessao:
        lista_id = criar_lista(sessao, usuario_id, "Rollback de ordem").id
        for n, mbid in enumerate(mbids[1:], 1):
            registrar_obra(sessao, mbid, f"Disco {n}", tipo="Album")
        sessao.commit()

        ids = [
            itens_lista.adicionar_item_lista(
                sessao, usuario_id, lista_id, ObraInteracao(id_musicbrainz=mbid)
            ).obra_id
            for mbid in mbids
        ]

        reordenar = itens_lista._reordenar_itens

        def falhar_apos_flush(sessao, itens):
            reordenar(sessao, itens)
            # A primeira etapa ja escreveu posicoes temporarias no banco.
            raise RuntimeError("Falha simulada apos flush")

        monkeypatch.setattr(itens_lista, "_reordenar_itens", falhar_apos_flush)

        with pytest.raises(RuntimeError, match="Falha simulada"):
            if operacao == "mover":
                itens_lista.mover_item_lista(sessao, usuario_id, lista_id, ids[2], 1)
            else:
                itens_lista.remover_item_lista(sessao, usuario_id, lista_id, ids[1])

    # Uma nova sessao verifica o estado confirmado, nao o cache da anterior.
    with Session(banco_postgresql) as sessao:
        itens = sessao.scalars(select(ItemLista).where(
            ItemLista.lista_id == lista_id
        ).order_by(ItemLista.posicao)).all()
        assert [(item.obra_id, item.posicao) for item in itens] == list(
            zip(ids, range(1, len(ids) + 1))
        )


def test_explain_indices_candidatos(banco_postgresql, capsys):
    """Benchmark diagnostico: dados sinteticos, resultados iguais, sem meta de tempo."""
    import json
    from statistics import median
    from sqlalchemy import text

    motor = banco_postgresql
    esquema = motor.dialect.identifier_preparer.quote(
        motor.get_execution_options()["schema_translate_map"][None]
    )

    def tabela(nome):
        return f"{esquema}.{nome}"

    u, o, a, r, l = map(tabela, (
        "usuarios", "obras", "avaliacoes", "reviews", "listas_musicais"
    ))

    with motor.begin() as conexao:
        # O schema descartavel ja nasce com os indices novos. Remove somente
        # esses quatro indices para reproduzir a linha de base original.
        for nome_indice in (
            "ix_avaliacoes_obra",
            "ix_reviews_obra_criada_id",
            "ix_reviews_criada_id",
            "ix_listas_usuario_criada_id",
        ):
            conexao.execute(text(f"DROP INDEX {esquema}.{nome_indice}"))

        conexao.execute(text(f"""
            INSERT INTO {u} (username, nome_exibicao, email, senha_hash, criado_em)
            SELECT 'u' || n, 'Usuario ' || n, 'u' || n || '@example.com',
                   'hash-ficticio', TIMESTAMPTZ '2026-01-01 00:00:00+00'
            FROM generate_series(1, 300) AS n
        """))
        conexao.execute(text(f"""
            INSERT INTO {o} (id_musicbrainz, titulo, tipo)
            SELECT lpad(n::text, 36, '0'), 'Album ' || n, 'Album'
            FROM generate_series(1, 300) AS n
        """))
        for destino, campo, valor in (
            (a, "nota_passos", "1 + (n % 10)"),
            (r, "texto", "'Review ficticia ' || n"),
        ):
            conexao.execute(text(f"""
                INSERT INTO {destino} (usuario_id, obra_id, {campo}, criada_em)
                SELECT dono.id, 1 + ((dono.id + n - 2) % 300), {valor},
                       TIMESTAMPTZ '2026-01-01 00:00:00+00'
                       + (dono.id * 100 + n) * INTERVAL '1 minute'
                FROM {u} AS dono CROSS JOIN generate_series(1, 100) AS n
            """))
        conexao.execute(text(f"""
            INSERT INTO {l} (usuario_id, titulo, publica, criada_em)
            SELECT dono.id, 'Lista ' || n, n % 2 = 0,
                   TIMESTAMPTZ '2026-01-01 00:00:00+00'
                   + (dono.id * 40 + n) * INTERVAL '1 minute'
            FROM {u} AS dono CROSS JOIN generate_series(1, 40) AS n
        """))
        for nome in (u, o, a, r, l):
            conexao.execute(text(f"ANALYZE {nome}"))

        casos = [
            ("media_album", a, "obra_id",
             f"SELECT avg(nota_passos), count(id) FROM {a} WHERE obra_id = 150"),
            ("reviews_album", r, "obra_id, criada_em, id",
             f"SELECT r.id, r.texto, u.username FROM {r} r JOIN {u} u "
             "ON u.id = r.usuario_id WHERE r.obra_id = 150 "
             "ORDER BY r.criada_em DESC, r.id DESC LIMIT 6"),
            ("feed_reviews", r, "criada_em, id",
             f"SELECT r.id, r.texto, u.username, o.titulo, a.nota_passos "
             f"FROM {r} r JOIN {u} u ON u.id = r.usuario_id "
             f"JOIN {o} o ON o.id = r.obra_id "
             f"LEFT JOIN {a} a ON a.usuario_id = r.usuario_id AND a.obra_id = r.obra_id "
             "ORDER BY r.criada_em DESC, r.id DESC LIMIT 21"),
            ("listas_usuario", l, "usuario_id, criada_em, id",
             f"SELECT * FROM {l} WHERE usuario_id = 150 "
             "ORDER BY criada_em DESC, id DESC LIMIT 20"),
        ]

        def medir(sql):
            tempos, blocos, nos = [], [], set()

            def coletar(plano):
                nos.add(plano["Node Type"])
                for filho in plano.get("Plans", []):
                    coletar(filho)

            for repeticao in range(6):
                dados = conexao.execute(text(
                    "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql
                )).scalar_one()
                if isinstance(dados, str):
                    dados = json.loads(dados)
                plano = dados[0]
                if repeticao == 0:
                    continue  # Aquecimento de cada estrategia.
                tempos.append(plano["Execution Time"])
                raiz = plano["Plan"]
                blocos.append(raiz.get("Shared Hit Blocks", 0) + raiz.get("Shared Read Blocks", 0))
                coletar(raiz)
            return {"ms": median(tempos), "blocos": median(blocos), "nos": sorted(nos)}

        for numero, (nome, alvo, colunas, sql) in enumerate(casos):
            antes = conexao.execute(text(sql)).all()
            assert antes
            sem = medir(sql)
            indice = f"ix_benchmark_{numero}"
            conexao.execute(text(f"CREATE INDEX {indice} ON {alvo} ({colunas})"))
            com = medir(sql)
            assert conexao.execute(text(sql)).all() == antes
            conexao.execute(text(f"DROP INDEX {esquema}.{indice}"))
            # Os tempos variam por ambiente; nao sao criterio de aprovacao.
            with capsys.disabled():
                print("BENCHMARK_F115 " + json.dumps({
                    "consulta": nome, "sem_indice": sem, "com_indice": com
                }), flush=True)
