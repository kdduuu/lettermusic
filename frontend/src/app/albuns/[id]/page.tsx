import { LoadingState, ErrorState, EmptyState } from "@/components/estados-visuais";
import { UiIcon } from "@/components/ui-icon";
import Link from "next/link";
import { Suspense } from "react";
import { tipoMusicalEmPortugues } from "@/lib/visual-metadados";
import { CapaAlbum } from "@/components/capa-album";
import { FaixasDoAlbum } from "@/components/exploracao-musical";
import { FormularioInteracoes } from "@/components/formulario-interacoes";
import { FormularioAvaliacao } from "@/components/formulario-avaliacao";
import { FormularioAdicionarAlbum } from "@/components/formularios-listas";
import { detalharAlbum, enderecoCapaAlbum } from "@/lib/catalogo";
import { obterEstadoAlbum, obterResumoAlbum } from "@/lib/estado-album";
import { obterTokenSessao, obterUsuarioAutenticado } from "@/lib/sessao";
import { listasParaAdicionar } from "@/lib/listas";
import styles from "./page.module.css";

type ParametrosAlbum = Promise<{ id: string }>;

async function BlocoSocial({ id }: { id: string }) {
  const [resumo, usuario] = await Promise.all([
    obterResumoAlbum(id),
    obterUsuarioAutenticado(),
  ]);
  const token = usuario ? await obterTokenSessao() : null;
  const [estado, listas] = await Promise.all([
    token ? obterEstadoAlbum(id, token) : Promise.resolve(null),
    token ? listasParaAdicionar(token) : Promise.resolve(null),
  ]);

  return (
    <section id="album-actions" className={styles.social} aria-label="Album activity">
      <div className={styles.resumo}>
        <h2>Ratings</h2>
        {resumo.ok ? (
          resumo.dados.quantidade_avaliacoes > 0 ? (
            <p>
              <strong>{resumo.dados.media_avaliacoes?.toLocaleString("en-US")} ★</strong>
              <span> · {resumo.dados.quantidade_avaliacoes} {resumo.dados.quantidade_avaliacoes === 1 ? "rating" : "ratings"}</span>
            </p>
          ) : <p className={styles.muted}>No ratings yet.</p>
        ) : <ErrorState message={resumo.mensagem}/>}
      </div>

      {usuario ? (
        estado?.ok ? (
          <div className={styles.interacoes}>
            <FormularioInteracoes id={id} estado={estado.dados} />
            <FormularioAvaliacao id={id} estado={estado.dados} />
          </div>
        ) : <p className={styles.muted} role="status">
          {estado?.mensagem ?? "Unable to load your activity."}
        </p>
      ) : (
        <p className={styles.muted}>
          <Link href="/entrar">Sign in</Link> to log music.
        </p>
      )}

      {usuario && listas ? (
        <details className={styles.listasDoAlbum}>
          <summary className={styles.listAction}><UiIcon name="list-plus"/><span>Add to a list</span><UiIcon name="chevron-right"/></summary>
          {listas.ok && listas.dados.length ? (
            <FormularioAdicionarAlbum idMusicBrainz={id} listas={listas.dados} />
          ) : (
            <p className={styles.muted}>
              {listas.ok ? "You have no lists yet." : listas.mensagem}{" "}
              <Link href="/listas">Manage lists</Link>
            </p>
          )}
          
        </details>
      ) : null}

      <div className={styles.reviews}>
        <h2>Reviews</h2>
        {resumo.ok && resumo.dados.reviews.length ? (
          <ul className={styles.reviewLista}>
            {resumo.dados.reviews.map((review, indice) => (
              <li key={`${review.username}-${review.criada_em}-${indice}`}>
                <p className={styles.reviewAutor}>
                  <Link href={`/usuarios/${encodeURIComponent(review.username)}`}>
                    <strong>{review.nome_exibicao}</strong>
                    <span> @{review.username}</span>
                  </Link>
                </p>
                <p className={styles.reviewTexto}>{review.texto}</p>
              </li>
            ))}
          </ul>
        ) : resumo.ok ? <EmptyState title="No reviews yet"/> : <p className={styles.muted}>Reviews temporarily unavailable.</p>}
      </div>
    </section>
  );
}

async function ConteudoAlbum({ params }: { params: ParametrosAlbum }) {
  const { id } = await params;
  const resultado = await detalharAlbum(id);

  if (!resultado.ok) {
    const temporario = resultado.status !== 404 && resultado.status !== 422;
    return <>
      <ErrorState message={resultado.mensagem} retry={temporario}/>
      {temporario ? <Suspense fallback={<LoadingState label="Loading community activity…" kind="rows" count={3}/>}>
        <BlocoSocial id={id}/>
      </Suspense> : null}
    </>;
  }

  const { obra } = resultado;
  return (
    <>
      <article className={styles.album}>
        <CapaAlbum key={id} url={enderecoCapaAlbum(id)} titulo={obra.titulo ?? "Album"} className={styles.cover} sizes="(max-width: 550px) 260px, 340px" priority />
        <div className={styles.info}>
          <span className={styles.accent} aria-hidden="true" />
          <h1>{obra.titulo}</h1>
          <p className={styles.artist}>
            {obra.creditos_artistas?.length ? (
              obra.creditos_artistas.map((credito, indice) => (
                <span key={`${credito.id_musicbrainz}-${indice}`}>
                  {credito.id_musicbrainz ? (
                    <Link prefetch={false} href={`/artistas/${credito.id_musicbrainz}`}>
                      {credito.nome}
                    </Link>
                  ) : credito.nome}
                  {credito.separador}
                </span>
              ))
            ) : obra.artista ?? "Unknown artist"}
          </p>
          <p className={styles.meta}>
            {[obra.data_lancamento?.slice(0, 4), tipoMusicalEmPortugues(obra.tipo)].filter(Boolean).join(" · ")}
          </p>
        </div>
      </article>
      <div className={styles.corpoAlbum}>
        <div className={styles.colunaFaixas}><h2>Tracklist</h2>
          <Suspense fallback={<LoadingState label="Loading tracks…" kind="rows" count={7}/>}>
            <FaixasDoAlbum id={id} artista={obra.artista ?? "Unknown artist"} album={obra.titulo ?? "Album"} />
          </Suspense>
        </div>
        <aside className={styles.colunaSocial}>
          <Suspense fallback={<LoadingState label="Loading activity…" kind="rows" count={3}/>}>
            <BlocoSocial id={id} />
          </Suspense>
        </aside>
      </div>
    </>
  );
}

export default function AlbumPage({ params }: { params: ParametrosAlbum }) {
  return (
    <main className={styles.container}>
      <Link href="/albuns" className={styles.back}>← Albums</Link>
      <Suspense fallback={<LoadingState label="Loading album…" kind="hero" count={2}/>}>
        <ConteudoAlbum params={params} />
      </Suspense>
    </main>
  );
}
