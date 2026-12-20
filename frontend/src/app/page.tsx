import Link from "next/link";
import { Suspense } from "react";
import { LoadingState, ErrorState, EmptyState } from "@/components/estados-visuais";
import { CapaAlbum } from "@/components/capa-album";
import { RecordSpotlight } from "@/components/record-spotlight";
import { enderecoCapaAlbum } from "@/lib/catalogo";
import { catalogoLocal, type Item } from "@/lib/exploracao";
import { obterListasPublicas } from "@/lib/listas-publicas";
import { VitrineLista } from "@/components/vitrine-lista";
import { CardsReviews } from "@/components/feed-musical";
import { consultarFeedReviews } from "@/lib/feed";
import { UiIcon } from "@/components/ui-icon";
import styles from "./page.module.css";

function acrossYears(records: Item[], limit: number): Item[] {
  const chosen: Item[] = [];
  const decades = new Set<number>();
  for (const record of records) {
    const year = Number(record.data?.slice(0, 4));
    if (!Number.isInteger(year) || year < 1000) continue;
    const decade = Math.floor(year / 10);
    if (!decades.has(decade)) {
      decades.add(decade);
      chosen.push(record);
    }
    if (chosen.length === limit) break;
  }
  return [...chosen, ...records.filter(record => !chosen.includes(record))].slice(0, limit)
    .sort((a, b) => (a.data || "9999").localeCompare(b.data || "9999"));
}

async function Charts() {
  const result = await catalogoLocal("", "todos", 1, 24, "rotacao");
  if (!result.ok) return <ErrorState message={result.mensagem}/>;
  const records = result.dados.resultados;
  if (!records.length) return <EmptyState title="No records yet" href="/buscar" action="Explore music"/>;
  const featured = records.slice(0, Math.min(5, Math.max(1, Math.ceil(records.length / 3))));
  const shelf = records.slice(featured.length, featured.length + 5);
  const years = acrossYears(records.slice(featured.length + shelf.length), 6);
  return <>
    <div className={styles.discoverMain}>
      <RecordSpotlight records={featured.map(o=>({id:o.id_musicbrainz,title:o.titulo,artist:o.artista??"Unknown artist",cover:enderecoCapaAlbum(o.id_musicbrainz),score:o.media_avaliacoes??undefined,ratings:o.quantidade_avaliacoes}))}/>
      {shelf.length > 0 && <section className={styles.chart} aria-labelledby="from-shelves">
        <div className={styles.sectionHead}><h2 id="from-shelves">From the shelves</h2><Link href="/albuns" aria-label="Browse albums"><UiIcon name="arrow-up-right" size={20}/></Link></div>
        <ul className={styles.chartList}>
          {shelf.map(o=><li key={o.id_musicbrainz}>
            <Link href={`/albuns/${o.id_musicbrainz}`} className={styles.chartLink}>
              <CapaAlbum url={enderecoCapaAlbum(o.id_musicbrainz)} titulo={o.titulo} className={styles.chartCover} sizes="56px"/>
              <div className={styles.chartCopy}><strong>{o.titulo}</strong><small>{o.artista??"Unknown artist"}</small></div>
              <span className={styles.chartCount}>{o.data?.slice(0,4)}</span>
            </Link>
          </li>)}
        </ul>
      </section>}
    </div>
    {years.length > 0 && <section className={styles.recordSection} aria-labelledby="across-years">
      <div className={styles.sectionHead}><h2 id="across-years">Across the years</h2><Link href="/albuns">Explore albums <UiIcon name="arrow-up-right" size={16}/></Link></div>
      <ul className={styles.recordGrid}>
        {years.map(o=><li key={o.id_musicbrainz}>
          <Link href={`/albuns/${o.id_musicbrainz}`} className={styles.recordLink}>
            <CapaAlbum url={enderecoCapaAlbum(o.id_musicbrainz)} titulo={o.titulo} className={styles.recordCover} sizes="(max-width:760px) 31vw, 230px"/>
            <strong>{o.titulo}</strong><small>{[o.artista??"Unknown artist",o.data?.slice(0,4)].filter(Boolean).join(" · ")}</small>
          </Link>
        </li>)}
      </ul>
    </section>}
  </>;
}
async function CommunityNotes(){
  const r=await consultarFeedReviews(1,3);
  return <section className={styles.notes}><div className={styles.sectionHead}><h2>From the community</h2><Link href="/reviews">All reviews <UiIcon name="arrow-up-right" size={16}/></Link></div>
    {r.ok?<CardsReviews reviews={r.dados.resultados} resumo/>:<ErrorState message={r.mensagem}/>}
  </section>;
}
async function PublicLists(){
  const r=await obterListasPublicas(1);
  if(!r.ok)return <ErrorState message={r.mensagem}/>;
  const lists=r.dados.resultados.slice(0,4);
  return <section className={styles.homeLists}><div className={styles.sectionHead}><h2>Record collections</h2><Link href="/listas/explorar">All lists <UiIcon name="arrow-up-right" size={16}/></Link></div>
    {lists.length?<ul className={styles.homeListGrid}>{lists.map(l=><li key={l.id}><Link href={`/listas/${l.id}`} className={styles.homeListLink}><VitrineLista listaId={l.id} titulo={l.titulo}/><strong>{l.titulo}</strong></Link><p><Link href={`/usuarios/${encodeURIComponent(l.username)}`}>{l.nome_exibicao}</Link> · {l.total_itens} albums</p></li>)}</ul>:<EmptyState title="No collections yet" href="/listas" action="Create a list"/>}
  </section>;
}
export default function Home(){
  return <main className={styles.container+" "+styles.discovery}>
    <header className={styles.discoveryHeader}><h1>Discover</h1><Link href="/comunidade">Community <UiIcon name="arrow-up-right" size={17}/></Link></header>
    <Suspense fallback={<LoadingState label="Loading records…" kind="hero" count={3}/>}><Charts/></Suspense>
    <div className={styles.discoveryBottom}>
      <Suspense fallback={<LoadingState label="Loading reviews…" kind="rows" count={3}/>}><CommunityNotes/></Suspense>
      <Suspense fallback={<LoadingState label="Loading collections…" count={4}/>}><PublicLists/></Suspense>
    </div>
  </main>;
}
