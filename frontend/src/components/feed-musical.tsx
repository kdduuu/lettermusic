import { MemberAvatar } from "./member-avatar";
import { ReviewText } from "@/components/review-text";
import Link from "next/link";
import { ErrorState, EmptyState } from "./estados-visuais";
import { AlbumShelf } from "./album-shelf";
import { CapaAlbum } from "@/components/capa-album";
import { obterCapaAlbum } from "@/lib/catalogo";
import { consultarDestaques, consultarFeedReviews, type ReviewFeed, type TipoDestaque } from "@/lib/feed";
import styles from "./feed-musical.module.css";

async function consultarCapas(itens: { id_musicbrainz: string }[]) {
  const ids = Array.from(new Set(itens.map((item) => item.id_musicbrainz)));
  return new Map(await Promise.all(ids.map(async (id) => [id, await obterCapaAlbum(id)] as const)));
}

function formatarNota(nota: number) {
  return nota.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 2 });
}

function formatarData(data: string) {
  const partes = /^(\d{4})-(\d{2})-(\d{2})/.exec(data);
  return partes ? `${partes[1]}-${partes[2]}-${partes[3]}` : "";
}

export async function DestaquesMusicais({ tipo }: { tipo: TipoDestaque }) {
  const [resultado, avaliacoes] = await Promise.all([
    consultarDestaques(tipo, 12),
    tipo === "mais-ouvidas" ? consultarDestaques("melhor-avaliadas", 12) : Promise.resolve(null),
  ]);
  if (!resultado.ok) return <ErrorState message={resultado.mensagem}/>;
  if (!resultado.dados.length) return <EmptyState title="No activity yet" href="/albuns" action="Explore albums"/>;
  const capas = await consultarCapas(resultado.dados);
  const notas = new Map(avaliacoes?.ok
    ? avaliacoes.dados.map((obra) => [obra.id_musicbrainz, obra.media] as const)
    : []);
  return (
    <AlbumShelf label={tipo === "mais-ouvidas" ? "most played albums" : "top rated albums"}><ul className={styles.grade}>
      {resultado.dados.map((obra) => (
        <li key={obra.obra_id}>
          <Link prefetch={false} href={`/albuns/${encodeURIComponent(obra.id_musicbrainz)}`} className={styles.album}>
            <CapaAlbum url={capas.get(obra.id_musicbrainz) ?? null} titulo={obra.titulo} className={styles.capaDestaque} />
            <strong>{obra.titulo}</strong>
          </Link>
          <p>{obra.artista ?? "Unknown artist"}</p>
          <div className={styles.dadosScore}>
            {notas.get(obra.id_musicbrainz) !== undefined || obra.media !== undefined ? (
              <strong className={styles.scoreAlbum}>★ {formatarNota(notas.get(obra.id_musicbrainz) ?? obra.media ?? 0)}</strong>
            ) : null}
            {tipo === "mais-ouvidas" && obra.total_escutas !== undefined ? (
              <span>{obra.total_escutas} {obra.total_escutas === 1 ? "play" : "plays"}</span>
            ) : null}
          </div>
        </li>
      ))}
    </ul></AlbumShelf>
  );
}

export async function CardsReviews({
  reviews, resumo = false, apresentacao = "resumo",
}: {
  reviews: ReviewFeed[];
  resumo?: boolean;
  apresentacao?: "resumo" | "editorial";
}) {
  if (!reviews.length) return <EmptyState title="No reviews yet" href="/albuns" action="Find an album"/>;
  const capas = await consultarCapas(reviews);
  return (
    <ul className={apresentacao === "editorial" ? styles.reviews + " " + styles.reviewsPagina : styles.reviews + " " + styles.reviewsHome}>
      {reviews.map((review) => (
        <li key={review.id} className={styles.review}>
          <div className={styles.reviewBody}>
            <Link prefetch={false} href={`/albuns/${encodeURIComponent(review.id_musicbrainz)}`} aria-label={`Open album ${review.titulo}`} className={styles.reviewArt}>
              <CapaAlbum url={capas.get(review.id_musicbrainz)??null} titulo={review.titulo} className={styles.capaReview} sizes={apresentacao==="editorial"?"(max-width:600px) 90px, 190px":"76px"}/>
            </Link>
            <div className={styles.reviewConteudo}>
              <div className={styles.reviewTituloLinha}>
                <h3><Link prefetch={false} href={`/albuns/${encodeURIComponent(review.id_musicbrainz)}`}>{review.titulo}</Link></h3>
                {review.nota!==null?<strong className={styles.reviewNota} aria-label={`Rating ${formatarNota(review.nota)} out of 5`}>★ {formatarNota(review.nota)}</strong>:null}
              </div>
              <p className={styles.artista}>{review.artista??"Unknown artist"}</p>
              <ReviewText className={styles.texto} text={review.texto} lines={resumo ? 3 : 5}/>
              <div className={styles.meta}>
                <MemberAvatar className={styles.autorMarca} name={review.nome_exibicao} username={review.username}/>
                <Link href={`/usuarios/${encodeURIComponent(review.username)}`}>{review.nome_exibicao}</Link>
                <time dateTime={review.criada_em}>{formatarData(review.criada_em)}</time>
              </div>
            </div>
          </div>
        </li>
      ))}
    </ul>
  );
}

export async function ReviewsRecentes() {
  const resultado = await consultarFeedReviews(1, 4);
  if (!resultado.ok) return <ErrorState message={resultado.mensagem}/>;
  return <CardsReviews reviews={resultado.dados.resultados} resumo />;
}
export async function ResumoBemAvaliados() {
  const resultado = await consultarDestaques("melhor-avaliadas");
  if (!resultado.ok) return <ErrorState message={resultado.mensagem}/>;
  if (!resultado.dados.length) return <p className={styles.mensagem}>No public ratings yet.</p>;
  return (
    <ul className={styles.rankingAvaliacoes}>
      {resultado.dados.map((obra) => (
        <li key={obra.obra_id}>
          
          <div className={styles.albumRanking}>
            <Link prefetch={false} href={"/albuns/" + encodeURIComponent(obra.id_musicbrainz)}>{obra.titulo}</Link>
            <p>{obra.artista ?? "Unknown artist"}</p>
          </div>
          <strong className={styles.notaRanking}>★ {formatarNota(obra.media ?? 0)}</strong>
        </li>
      ))}
    </ul>
  );
}

