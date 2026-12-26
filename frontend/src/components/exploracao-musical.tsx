import Link from "next/link";
import { UiIcon } from "./ui-icon";
import { EmptyState, ErrorState } from "./estados-visuais";
import { SecaoRecuperavel } from "./tentar-novamente";
import { CapaAlbum } from "@/components/capa-album";
import { CapaArtista } from "@/components/capa-artista";
import { enderecoCapaAlbum } from "@/lib/catalogo";
import { FaixasInterativas } from "@/components/faixas-interativas";
import { BotaoAdicionarBusca } from "@/components/formularios-listas";
import { faixasAlbum, type Categoria, type Item } from "@/lib/exploracao";
import styles from "./exploracao-musical.module.css";
import { tipoMusicalEmPortugues } from "@/lib/visual-metadados";

export function ResultadosMusicais({
  itens, categoria, listaId, apresentacao = "lista", avaliacoes, catalogo = false,
}: {
  itens: Item[];
  categoria: Categoria;
  listaId?: number;
  apresentacao?: "lista" | "galeria";
  catalogo?: boolean;
  avaliacoes?: Record<string, { media: number; quantidade: number }>;
}) {
  if (!itens.length) return <EmptyState title="No results found" message="Try another title or artist."/>;

  if (categoria === "albuns" && apresentacao === "galeria") {
    return (
      <ul className={styles.galeria + (catalogo ? " " + styles.catalogGrid : "")}>
        {itens.map((item) => {
          const endereco = "/albuns/" + encodeURIComponent(item.id_musicbrainz);
          return (
            <li key={item.id_musicbrainz} className={styles.albumGaleria}>
              <Link prefetch={false} href={endereco} className={styles.linkCapaGaleria} aria-label={"Open " + item.titulo}>
                <CapaAlbum
                  url={enderecoCapaAlbum(item.id_musicbrainz)}
                  titulo={item.titulo}
                  className={styles.capaGaleria}
                  sizes="(max-width: 420px) 46vw, (max-width: 700px) 30vw, 200px"
                />
              </Link>
              <Link className={styles.quickAction} prefetch={false} href={endereco+"#album-actions"} aria-label={`Log or rate ${item.titulo}`}><UiIcon name="plus" size={13}/> Log / rate</Link>
              <div className={styles.dadosGaleria}>
                <h3><Link prefetch={false} href={endereco}>{item.titulo}</Link></h3>
                <p>{item.artista ?? "Unknown artist"}</p>
                <div className={styles.dadosLinha}>
                  <span>{[tipoMusicalEmPortugues(item.tipo), item.data?.slice(0, 4)].filter(Boolean).join(" · ")}</span>
                  {avaliacoes?.[item.id_musicbrainz] ? (
                    <strong className={styles.notaGaleria} title={
                      String(avaliacoes[item.id_musicbrainz].quantidade) +
                      " community ratings"
                    }>
                      ★ {avaliacoes[item.id_musicbrainz].media.toLocaleString("en-US", {
                        minimumFractionDigits: 1,
                        maximumFractionDigits: 1,
                      })}
                    </strong>
                  ) : null}
                </div>

              </div>
            </li>
          );
        })}
      </ul>
    );
  }

  return (
    <ul className={styles.resultados}>
      {itens.map((item) => (
        <li key={item.id_musicbrainz}>
          {categoria === "albuns" ? (
            <CapaAlbum
              key={item.id_musicbrainz}
              titulo={item.titulo}
              className={styles.capa}
              url={enderecoCapaAlbum(item.id_musicbrainz)}
            />
          ) : categoria === "artistas" ? (
            <CapaArtista nome={item.titulo} id={item.id_musicbrainz} />
          ) : <CapaAlbum url={null} titulo={item.titulo} className={styles.capa}/>}

          <div className={styles.info}>
            <h3>
              {categoria === "faixas" ? item.titulo : (
                <Link prefetch={false} href={`/${categoria}/${item.id_musicbrainz}`}>
                  {item.titulo}
                </Link>
              )}
            </h3>

            <p>{[item.artista, tipoMusicalEmPortugues(item.tipo), item.data?.slice(0, 4), item.subtitulo].filter(Boolean).join(" · ")}</p>

            {categoria === "albuns" && listaId ? (
              <BotaoAdicionarBusca id={item.id_musicbrainz} listaId={listaId} />
            ) : null}

            {categoria === "faixas" ? (
              <div className={styles.relacionados}>
                {item.relacionados.length ? (
                  <>
                    <p>Related releases</p>
                    {item.relacionados.map((r) => (
                      <Link prefetch={false} key={r.id_musicbrainz} href={`/albuns/${r.id_musicbrainz}`}>
                        {r.titulo}
                      </Link>
                    ))}
                  </>
                ) : (
                  <a href={`https://musicbrainz.org/recording/${item.id_musicbrainz}`} target="_blank" rel="noreferrer">
                    View recording on MusicBrainz
                  </a>
                )}
              </div>
            ) : null}
          </div>
        </li>
      ))}
    </ul>
  );
}

export function Paginacao({
  pagina, temProxima, endereco,
}: {
  pagina: number;
  temProxima: boolean;
  endereco: string;
}) {
  if (pagina === 1 && !temProxima) return null;
  const separador = endereco.includes("?") ? "&" : "?";

  return (
    <nav className={styles.paginacao} aria-label="Pagination">
      {pagina > 1 ? <Link prefetch={false} href={`${endereco}${separador}pagina=${pagina - 1}`}>Previous</Link> : null}
      <span>Page {pagina}</span>
      {temProxima && pagina < 1000 ? <Link prefetch={false} href={`${endereco}${separador}pagina=${pagina + 1}`}>Next</Link> : null}
    </nav>
  );
}

type PropsFaixas = {
  id: string;
  artista: string;
  album: string;
  ano?: string | null;
};

function renderFaixas(
  { id, artista, album, ano }: PropsFaixas,
  resultado: Awaited<ReturnType<typeof faixasAlbum>>,
) {
  const capa = enderecoCapaAlbum(id);
  return (
    <section className={styles.faixas} aria-label="Tracks">
      {!resultado.ok ? (
        <ErrorState message={resultado.mensagem} compact/>
      ) : !resultado.dados.faixas.length ? (
        <EmptyState title="Tracklist unavailable"/>
      ) : (
        <FaixasInterativas faixas={resultado.dados.faixas} capa={capa} artista={artista} album={album} ano={ano} />
      )}
    </section>
  );
}

export async function FaixasDoAlbum(props: PropsFaixas) {
  const resultado = await faixasAlbum(props.id);
  const conteudo = renderFaixas(props, resultado);
  if (resultado.ok) return conteudo;

  async function repetirAction() {
    "use server";
    const nova = await faixasAlbum(props.id);
    return nova.ok ? renderFaixas(props, nova) : null;
  }
  return <SecaoRecuperavel repetirAction={repetirAction}>{conteudo}</SecaoRecuperavel>;
}
