import { ReviewText } from "@/components/review-text";
import { LoadingState, ErrorState } from "@/components/estados-visuais";
import { UiIcon } from "@/components/ui-icon";
import Link from "next/link";
import { Suspense, cache } from "react";
import { tipoMusicalEmPortugues } from "@/lib/visual-metadados";
import { CapaAlbum } from "@/components/capa-album";
import { FaixasDoAlbum } from "@/components/exploracao-musical";
import { AlbumActivity } from "@/components/album-activity";
import { MemberAvatar } from "@/components/member-avatar";
import { detalharAlbum, enderecoCapaAlbum } from "@/lib/catalogo";
import { obterEstadoAlbum, obterResumoAlbum } from "@/lib/estado-album";
import { obterTokenSessao, obterUsuarioAutenticado } from "@/lib/sessao";
import { listasParaAdicionar } from "@/lib/listas";
import styles from "./page.module.css";

type ParametrosAlbum = Promise<{ id: string }>;
const resumoDaObra = cache(obterResumoAlbum);

async function NotaComunidade({ id }: { id:string }) {
  const resumo = await resumoDaObra(id);
  return <div className={styles.resumo} aria-label="Community rating">
    {resumo.ok ? (
      resumo.dados.quantidade_avaliacoes > 0 ? (
        <p><strong>{resumo.dados.media_avaliacoes?.toLocaleString("en-US", { maximumFractionDigits: 2 })} ★</strong>
          <span>{resumo.dados.quantidade_avaliacoes} {resumo.dados.quantidade_avaliacoes === 1 ? "rating" : "ratings"}</span></p>
      ) : <p className={styles.muted}>No ratings yet.</p>
    ) : <ErrorState message={resumo.mensagem} compact/>}
  </div>;
}

async function BlocoSocial({ id }: { id: string }) {
  const usuario = await obterUsuarioAutenticado();
  const token = usuario ? await obterTokenSessao() : null;
  return <aside id="album-actions" className={styles.social} aria-label="Album activity">
    {token ? <AtividadeAutenticada id={id} token={token}/> : (
      <Link href="/entrar" className={styles.guestAction}>
        <span className={styles.guestIcons} aria-hidden="true">
          <UiIcon name="check-circle" size={23}/><UiIcon name="heart" size={23}/><UiIcon name="bookmark" size={23}/>
          <UiIcon name="headphones" size={23}/><UiIcon name="pen" size={23}/><UiIcon name="list-plus" size={23}/>
        </span>
        <span className={styles.logCTA}>Sign in to rate or log <UiIcon name="arrow-up-right" size={16}/></span>
      </Link>
    )}
  </aside>;
}

async function AtividadeAutenticada({id,token}:{id:string;token:string}) {
  const [estado, listas] = await Promise.all([obterEstadoAlbum(id, token), listasParaAdicionar(token)]);
  if (!estado.ok) return <ErrorState message={estado.mensagem} compact/>;
  return <AlbumActivity id={id} estado={estado.dados} listas={listas.ok?listas.dados:[]} erroListas={listas.ok?undefined:listas.mensagem}/>;
}

async function BlocoReviews({id}:{id:string}) {
  const resumo=await resumoDaObra(id);
  return <section className={styles.reviews} id="album-reviews">
    <h2>Reviews</h2>
    {resumo.ok && resumo.dados.reviews.length ? (
      <ul className={styles.reviewLista}>
        {resumo.dados.reviews.map((review, indice) => (
          <li key={`${review.username}-${review.criada_em}-${indice}`}>
            <Link className={styles.reviewAvatarLink} href={`/usuarios/${encodeURIComponent(review.username)}`} aria-label={`View ${review.nome_exibicao}'s profile`}>
              <MemberAvatar name={review.nome_exibicao} username={review.username} className={styles.reviewAvatar}/>
            </Link>
            <div className={styles.reviewContent}>
              <div className={styles.reviewMeta}>
                <Link className={styles.reviewAutor} href={`/usuarios/${encodeURIComponent(review.username)}`}>
                  <strong>{review.nome_exibicao}</strong>
                </Link>
                {review.nota!==null?<strong className={styles.reviewRating} aria-label={`Rating ${review.nota} out of 5`}>★ {review.nota.toFixed(1)}</strong>:null}
                <time dateTime={review.criada_em}>{review.criada_em.slice(0,10)}</time>
              </div>
              <ReviewText className={styles.reviewTexto} text={review.texto} lines={6}/>
            </div>
          </li>
        ))}
      </ul>
    ) : resumo.ok ? <p className={styles.muted}>No reviews yet.</p> : <p className={styles.muted}>Reviews temporarily unavailable.</p>}
  </section>;
}

async function ConteudoAlbum({ params }: { params: ParametrosAlbum }) {
  const { id } = await params;
  const resultado = await detalharAlbum(id);

  if (!resultado.ok) {
    const temporario = resultado.status !== 404 && resultado.status !== 422;
    return <>
      <ErrorState message={resultado.mensagem} retry={temporario}/>
      {temporario ? <Suspense fallback={<LoadingState label="Loading community activity…" kind="rows" count={3}/>}>
        <NotaComunidade id={id}/><BlocoSocial id={id}/><BlocoReviews id={id}/>
      </Suspense> : null}
    </>;
  }

  const { obra } = resultado;
  return (
    <>
      <article className={styles.album}>
        <CapaAlbum key={id} url={enderecoCapaAlbum(id)} titulo={obra.titulo ?? "Album"} className={styles.cover} sizes="(max-width: 550px) 250px, (max-width: 900px) 260px, 375px" priority />
        <div className={styles.info}>
          <p className={styles.meta}>{[obra.data_lancamento?.slice(0,4),tipoMusicalEmPortugues(obra.tipo)].filter(Boolean).join(" · ")}</p>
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
          <Suspense fallback={<LoadingState label="Loading rating…" kind="rows" count={1}/>}><NotaComunidade id={id}/></Suspense>
        </div>
      </article>
      <div className={styles.corpoAlbum}>
        <div className={styles.colunaFaixas} id="album-tracks"><h2>Tracklist</h2>
          <Suspense fallback={<LoadingState label="Loading tracks…" kind="rows" count={7}/>}>
            <FaixasDoAlbum id={id} artista={obra.artista ?? "Unknown artist"} album={obra.titulo ?? "Album"} ano={obra.data_lancamento?.slice(0, 4)} />
          </Suspense>
        </div>
        <Suspense fallback={<LoadingState label="Loading album activity…" kind="rows" count={2}/>}><BlocoSocial id={id}/></Suspense>
      </div>
      <Suspense fallback={<LoadingState label="Loading reviews…" kind="rows" count={3}/>}><BlocoReviews id={id}/></Suspense>
    </>
  );
}

export default function AlbumPage({ params }: { params: ParametrosAlbum }) {
  return (
    <main className={styles.container}>
      <Link href="/albuns" className={styles.back}><UiIcon name="arrow-left" inline/> Albums</Link>
      <Suspense fallback={<LoadingState label="Loading album…" kind="hero" count={2}/>}>
        <ConteudoAlbum params={params} />
      </Suspense>
    </main>
  );
}
