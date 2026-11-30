"""Cria dados ficticios em um banco PostgreSQL local exclusivo de homologacao."""
import argparse
import os
import random
import secrets
import subprocess
import sys
from datetime import datetime, timedelta, timezone

from dotenv import dotenv_values
from sqlalchemy import create_engine, inspect, select, func, text
from sqlalchemy.orm import Session

from backend.app.database import RAIZ_PROJETO, criar_motor
from backend.app import musicbrainz as mb
from backend.app.exploracao import BASE, converter_album
from backend.app.models import (
    Base, Usuario, Obra, ObraOuvida, Escuta, Avaliacao, Review,
    Favorito, QueroOuvir, FavoritoPerfil, ListaMusical, ItemLista,
)
from backend.app.usuarios import protetor_senhas


BANCO = "lettermusic_homologacao"
TOTAL_ALBUNS = 55
ARTISTAS = ("Radiohead", "Interpol", "The Beatles", "David Bowie", "Bob Dylan", "Prince", "The Cure")
REVIEW = (
    "The arrangement rewards a careful listen, with subtle changes in texture "
    "and atmosphere. This is a fictional review written for local layout testing. "
)


def validar_destino(motor):
    original = dotenv_values(RAIZ_PROJETO / ".env").get("DB_NAME")
    if (os.environ.get("DB_NAME") != BANCO or motor.url.database != BANCO
            or not original or original == BANCO
            or motor.url.host not in {"localhost", "127.0.0.1", "::1"}):
        raise RuntimeError("Destino recusado: use somente o banco local exclusivo de homologacao.")


def catalogo():
    obras = {}
    for artista in ARTISTAS:
        print(f"Consultando MusicBrainz: {artista}", flush=True)
        query = f'artist:"{mb.escapar_consulta(artista)}" AND primarytype:album AND status:official'
        linhas = mb._consultar(
            BASE + "release-group/",
            {"query": query, "fmt": "json", "limit": 25},
            "busca", mb.TTL_BUSCA, lambda dados: dados["release-groups"],
        )
        for linha in linhas:
            try:
                item = converter_album(linha)
            except (ValueError, TypeError, KeyError, AttributeError):
                continue
            if (item.tipo != "Album" or not item.artista or not item.titulo.strip()
                    or len(item.titulo) > 255 or len(item.artista) > 255
                    or (item.data and len(item.data) > 10)):
                continue
            obras[item.id_musicbrainz] = item
            if len(obras) == TOTAL_ALBUNS:
                return list(obras.values())
    raise RuntimeError("Catalogo insuficiente. Nenhum dado foi inserido.")


def garantir_vazio(motor):
    with motor.connect() as conn:
        if conn.scalar(text("SELECT current_database()")) != BANCO:
            raise RuntimeError("Banco de destino inesperado.")
        tabelas = set(inspect(conn).get_table_names(schema="public"))
        permitidas = set(Base.metadata.tables) | {"alembic_version"}
        if not tabelas <= permitidas:
            raise RuntimeError("Banco contem tabelas desconhecidas; operacao recusada.")
        for tabela in Base.metadata.sorted_tables:
            if tabela.name in tabelas and conn.scalar(select(func.count()).select_from(tabela)):
                raise RuntimeError("Banco de homologacao nao esta vazio; operacao recusada.")


def preparar_banco(motor, usar_vazio):
    admin = create_engine(motor.url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            existe = conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :nome"), {"nome": BANCO})
            if existe and not usar_vazio:
                raise RuntimeError("Banco ja existe. Para reutilizar somente se vazio, use --usar-vazio.")
            if not existe:
                if usar_vazio:
                    raise RuntimeError("Banco inexistente; execute sem --usar-vazio.")
                conn.execute(text('CREATE DATABASE "lettermusic_homologacao"'))
    finally:
        admin.dispose()
    garantir_vazio(motor)
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                   cwd=RAIZ_PROJETO, check=True)
    garantir_vazio(motor)


def popular(motor, catalogo_real, senha):
    rng = random.Random(42)
    agora = datetime.now(timezone.utc) - timedelta(minutes=1)
    with Session(motor) as s, s.begin():
        obras = [Obra(id_musicbrainz=a.id_musicbrainz, titulo=a.titulo,
                      artista=a.artista, tipo=a.tipo, data_lancamento=a.data)
                 for a in catalogo_real]
        usuarios = [
            Usuario(username=f"demo{i:02d}", nome_exibicao=f"Demo Listener {i:02d}",
                    email=f"demo{i:02d}@example.invalid", senha_hash=protetor_senhas.hash(senha),
                    email_confirmado=True, criado_em=agora - timedelta(days=20))
            for i in range(1, 7)
        ]
        s.add_all(obras + usuarios)
        s.flush()
        for i, u in enumerate(usuarios):
            # Perfil principal atravessa as paginas de biblioteca, reviews e listas.
            ouvidas = obras[:32] if i == 0 else rng.sample(obras, 16)
            for j, obra in enumerate(ouvidas):
                data = agora - timedelta(days=j % 14, minutes=i * 30 + j)
                s.add_all([
                    ObraOuvida(usuario_id=u.id, obra_id=obra.id, marcada_em=data),
                    Avaliacao(usuario_id=u.id, obra_id=obra.id, nota_passos=rng.randint(4, 10), criada_em=data),
                    Escuta(usuario_id=u.id, obra_id=obra.id, ouvida_em=data, registrada_em=data),
                ])
                if j < (24 if i == 0 else 5):
                    s.add(Review(usuario_id=u.id, obra_id=obra.id, texto=REVIEW * (8 if j % 4 == 0 else 1), criada_em=data))
                if j < 12:
                    extra = data + timedelta(minutes=1) if data + timedelta(minutes=1) <= agora else data
                    s.add(Escuta(usuario_id=u.id, obra_id=obra.id, ouvida_em=extra, registrada_em=extra))
                    s.add(Favorito(usuario_id=u.id, obra_id=obra.id, adicionado_em=data))
            restantes = [a for a in obras if a not in ouvidas]
            for obra in restantes[:21]:
                s.add(QueroOuvir(usuario_id=u.id, obra_id=obra.id, adicionado_em=agora))
            for pos, obra in enumerate(ouvidas[:4], 1):
                s.add(FavoritoPerfil(usuario_id=u.id, obra_id=obra.id, posicao=pos))
            for j in range(22 if i == 0 else 2):
                lista = ListaMusical(usuario_id=u.id, titulo=f"Demo collection {i+1:02d}-{j+1:02d}",
                                     descricao="Fictional collection for layout testing.", publica=j % 4 != 3,
                                     criada_em=agora - timedelta(hours=j+1))
                s.add(lista)
                s.flush()
                itens = obras if i == 0 and j == 0 else rng.sample(obras, 6)
                s.add_all([ItemLista(lista_id=lista.id, obra_id=obra.id, posicao=k, adicionado_em=lista.criada_em)
                           for k, obra in enumerate(itens, 1)])
    with Session(motor) as s:
        for modelo in (Usuario, Obra, Avaliacao, Review, Escuta, ListaMusical, ItemLista):
            print(f"{modelo.__tablename__}: {s.scalar(select(func.count()).select_from(modelo))}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--usar-vazio", action="store_true", help="Aceita banco reservado existente apenas se vazio.")
    args = parser.parse_args()
    motor = criar_motor()
    try:
        validar_destino(motor)
        dados = catalogo()
        preparar_banco(motor, args.usar_vazio)
        senha = secrets.token_urlsafe(18)
        popular(motor, dados, senha)
        print("Banco isolado pronto. Usuario: demo01")
        print(f"Senha temporaria (somente homologacao): {senha}")
    finally:
        motor.dispose()


if __name__ == "__main__":
    main()
