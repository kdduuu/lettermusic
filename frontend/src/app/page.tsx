import Link from "next/link";
import { Suspense } from "react";
import { LoadingState, ErrorState, EmptyState } from "@/components/estados-visuais";
import { SecaoRecuperavel } from "@/components/tentar-novamente";
import { DiscoverShelves, DiscoverYears, DiscoverCollections, type DiscoverRecord } from "@/components/discover-sections";
import { RecordSpotlight } from "@/components/record-spotlight";
import { enderecoCapaAlbum } from "@/lib/catalogo";
import { catalogoLocal, type Item } from "@/lib/exploracao";
import { obterListasPublicas } from "@/lib/listas-publicas";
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

function renderCharts(result: Awaited<ReturnType<typeof catalogoLocal>>) {
  if (!result.ok) return <ErrorState message={result.mensagem}/>;
  const records = result.dados.resultados;
  if (!records.length) return <EmptyState title="No records yet" href="/buscar" action="Explore music"/>;
  const featured = records.slice(0, Math.min(5, Math.max(1, Math.ceil(records.length / 3))));
  const shelf = records.slice(featured.length);
  const remaining = records.slice(featured.length + Math.min(5, shelf.length));
  const firstYears = acrossYears(remaining, 6);
  const years = [...firstYears, ...remaining.filter(record => !firstYears.includes(record))];
  const toRecord = (o: Item): DiscoverRecord => ({
    id: o.id_musicbrainz, title: o.titulo, artist: o.artista ?? "Unknown artist",
    cover: enderecoCapaAlbum(o.id_musicbrainz), year: o.data?.slice(0, 4),
  });
  return <>
    <div className={styles.discoverMain}>
      <RecordSpotlight records={featured.map(o=>({id:o.id_musicbrainz,title:o.titulo,artist:o.artista??"Unknown artist",cover:enderecoCapaAlbum(o.id_musicbrainz),score:o.media_avaliacoes??undefined,ratings:o.quantidade_avaliacoes}))}/>
      {shelf.length > 0 && <DiscoverShelves records={shelf.map(toRecord)}/>}
    </div>
    {years.length > 0 && <DiscoverYears records={years.map(toRecord)}/>}
  </>;
}
async function Charts() {
  const result = await catalogoLocal("", "todos", 1, 24, "rotacao");
  const conteudo = renderCharts(result);
  if (result.ok) return conteudo;
  async function repetirAction() {
    "use server";
    const novo = await catalogoLocal("", "todos", 1, 24, "rotacao");
    return novo.ok ? renderCharts(novo) : null;
  }
  return <SecaoRecuperavel repetirAction={repetirAction}>{conteudo}</SecaoRecuperavel>;
}
function renderCommunityNotes(r: Awaited<ReturnType<typeof consultarFeedReviews>>){
  return <section className={styles.notes}><div className={styles.sectionHead}><h2>From the community</h2><Link href="/reviews">All reviews <UiIcon name="arrow-up-right" size={16}/></Link></div>
    {r.ok?<CardsReviews reviews={r.dados.resultados} resumo/>:<ErrorState message={r.mensagem}/>}
  </section>;
}
async function CommunityNotes(){
  const r=await consultarFeedReviews(1,3);
  const conteudo = renderCommunityNotes(r);
  if (r.ok) return conteudo;
  async function repetirAction() {
    "use server";
    const novo = await consultarFeedReviews(1,3);
    return novo.ok ? renderCommunityNotes(novo) : null;
  }
  return <SecaoRecuperavel repetirAction={repetirAction}>{conteudo}</SecaoRecuperavel>;
}
function renderPublicLists(r: Awaited<ReturnType<typeof obterListasPublicas>>){
  if(!r.ok)return <ErrorState message={r.mensagem}/>;
  const lists=r.dados.resultados;
  if(lists.length) return <DiscoverCollections lists={lists}/>;
  return <section className={styles.homeLists}><div className={styles.sectionHead}><h2>Record collections</h2><Link href="/listas/explorar">All lists <UiIcon name="arrow-up-right" size={16}/></Link></div>
    <EmptyState title="No collections yet" href="/listas" action="Create a list"/>
  </section>;
}
async function PublicLists(){
  const r=await obterListasPublicas(1);
  const conteudo = renderPublicLists(r);
  if (r.ok) return conteudo;
  async function repetirAction() {
    "use server";
    const novo = await obterListasPublicas(1);
    return novo.ok ? renderPublicLists(novo) : null;
  }
  return <SecaoRecuperavel repetirAction={repetirAction}>{conteudo}</SecaoRecuperavel>;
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
