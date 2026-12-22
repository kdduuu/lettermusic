import { LoadingState, ErrorState, EmptyState } from "@/components/estados-visuais";
import { UiIcon } from "@/components/ui-icon";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { CapaAlbum } from "@/components/capa-album";
import { VitrineLista } from "@/components/vitrine-lista";
import {
  ControlesItemLista,
  FormularioEditarLista,
  FormularioExcluirLista,
} from "@/components/formularios-listas";
import { obterCapaAlbum } from "@/lib/catalogo";
import { detalheLista, idPositivo, type ItemLista } from "@/lib/listas";
import { obterTokenSessao } from "@/lib/sessao";
import styles from "./page.module.css";

type Parametros = Promise<{ id: string }>;
type Filtros = Promise<{ pagina?: string | string[] }>;

async function GradeDeAlbuns({
  itens, dono, listaId, ultimaPosicao, temProxima, pagina,
}: {
  itens: ItemLista[];
  dono: boolean;
  listaId: number;
  ultimaPosicao: number;
  temProxima: boolean;
  pagina: number;
}) {
  // A consulta de capas é opcional e não altera nem registra as obras.
  const ids = Array.from(new Set(
    itens.flatMap((item) => item.id_musicbrainz ? [item.id_musicbrainz] : [])
  ));
  const pares = await Promise.all(ids.map(async (id) => [id, await obterCapaAlbum(id)] as const));
  const urls = new Map(pares);
  return (
    <ol className={styles.gradeAlbuns} start={(pagina - 1) * 50 + 1}>
      {itens.map((item) => (
        <li key={item.id} className={styles.cardAlbum}>
          <span className={styles.numero}>{String(item.posicao).padStart(2, "0")}</span>
          {item.id_musicbrainz ? (
            <Link prefetch={false} className={styles.linkCapa} href={"/albuns/" + encodeURIComponent(item.id_musicbrainz)}>
              <CapaAlbum
                url={urls.get(item.id_musicbrainz) ?? null}
                titulo={item.titulo ?? "Album"}
                className={styles.capaAlbum}
              />
            </Link>
          ) : <CapaAlbum url={null} titulo={item.titulo ?? "Album"} className={styles.capaAlbum}/>}
          <div className={styles.detalheAlbum}>
            <h3>
              {item.id_musicbrainz ? (
                <Link prefetch={false} href={"/albuns/" + encodeURIComponent(item.id_musicbrainz)}>
                  {item.titulo ?? "Untitled album"}
                </Link>
              ) : <span>{item.titulo ?? "Untitled album"}</span>}
            </h3>
            <p>{item.artista ?? "Unknown artist"}</p>
          </div>
          {dono ? (
            <div className={styles.acoesAlbum}>
              <ControlesItemLista
                key={item.id + "-" + item.posicao}
                listaId={listaId}
                obraId={item.obra_id}
                posicao={item.posicao}
                podeDescer={item.posicao < ultimaPosicao || temProxima}
              />
            </div>
          ) : null}
        </li>
      ))}
    </ol>
  );
}

async function Conteudo({ params, searchParams }: { params: Parametros; searchParams: Filtros }) {
  const [parametros, filtros, token] = await Promise.all([
    params, searchParams, obterTokenSessao(),
  ]);
  const id = idPositivo(parametros.id);
  if (!id) notFound();
  const textoPagina = Array.isArray(filtros.pagina) ? filtros.pagina[0] : filtros.pagina;
  const pagina = textoPagina && /^[1-9]\d{0,5}$/.test(textoPagina) ? Number(textoPagina) : 1;
  const resultado = await detalheLista(id, token, pagina);
  if (!resultado.ok) {
    if (resultado.status === 404) notFound();
    return <ErrorState message={resultado.mensagem} retry={resultado.status >= 500}/>;
  }
  const { lista, itens, dono, temProxima } = resultado.dados;
  const ultimaPosicao = itens.length ? itens[itens.length - 1].posicao : 0;

  return (
    <>
      <nav className={styles.breadcrumb} aria-label="Navigation">
        <Link href={dono ? "/listas" : "/listas/explorar"}>{dono ? "My lists" : "Lists"}</Link>
        <span aria-hidden="true">/</span><span>{lista.titulo}</span>
      </nav>

      <div className={styles.spread}><section className={styles.hero} aria-labelledby="titulo-lista">
        <VitrineLista listaId={lista.id} titulo={lista.titulo} ampla />
        <div className={styles.info}>
          {dono && !lista.publica?<p className={styles.etiqueta}>Private list</p>:null}
          <h1 id="titulo-lista">{lista.titulo}</h1>
          <div className={styles.listMeta}>
            {lista.username && lista.nome_exibicao?<Link href={"/usuarios/"+encodeURIComponent(lista.username)}>{lista.nome_exibicao}</Link>:null}
            {lista.total_itens!==undefined?<span>{lista.total_itens} {lista.total_itens===1?"album":"albums"}</span>:null}
          </div>
          {lista.descricao ? <p className={styles.descricao}>{lista.descricao}</p> : null}
          
          
        </div>
      </section>
      <section className={styles.conteudo} aria-labelledby="albuns-lista">
        <div className={styles.cabecalhoGrade}>
          <div>
            
            <h2 id="albuns-lista">Records</h2>
          </div>
          {dono ? <div className={styles.listToolbar}>
            <details className={styles.editPopover}>
              <summary title="Edit list" aria-label="Edit list"><UiIcon name="pen"/> Edit list</summary>
              <div className={styles.editPanel}><FormularioEditarLista key={lista.atualizada_em ?? lista.criada_em} lista={lista}/><FormularioExcluirLista id={lista.id}/></div>
            </details>
            <Link href={"/buscar?lista="+lista.id} className={styles.iconLink} title="Add an album" aria-label="Add an album"><UiIcon name="plus"/> Add album</Link>
          </div> : null}
        </div>
        {itens.length ? (
          <Suspense fallback={<LoadingState label="Loading albums…" kind="rows" count={5}/>}>
            <GradeDeAlbuns
              itens={itens} dono={dono} listaId={lista.id}
              ultimaPosicao={ultimaPosicao} temProxima={temProxima} pagina={pagina}
            />
          </Suspense>
        ) : <EmptyState title="No albums on this page" href={dono?"/buscar?lista="+lista.id:undefined} action={dono?"Add an album":undefined}/>}

        {pagina > 1 || temProxima ? (
          <nav className={styles.paginacao} aria-label="List pages">
            {pagina > 1 ? <Link href={"/listas/" + lista.id + "?pagina=" + (pagina - 1)}><UiIcon name="arrow-left" inline/> Previous</Link> : null}
            <span>Page {pagina}</span>
            {temProxima ? <Link href={"/listas/" + lista.id + "?pagina=" + (pagina + 1)}>Next <UiIcon name="arrow-right" inline/></Link> : null}
          </nav>
        ) : null}
      </section></div>
    </>
  );
}

export default function ListaDetalhePage({ params, searchParams }: { params: Parametros; searchParams: Filtros }) {
  return (
    <main className={styles.container}>
      <div className={styles.interior}>
        <Suspense fallback={<LoadingState label="Loading list…" kind="hero" count={2}/>}>
          <Conteudo params={params} searchParams={searchParams} />
        </Suspense>
      </div>
    </main>
  );
}

