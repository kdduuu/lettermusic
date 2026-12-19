import Link from "next/link";
import { Suspense } from "react";
import { LoadingState, ErrorState, EmptyState } from "@/components/estados-visuais";
import { CapaAlbum } from "@/components/capa-album";
import { RecordSpotlight } from "@/components/record-spotlight";
import { enderecoCapaAlbum } from "@/lib/catalogo";
import { consultarDestaques } from "@/lib/feed";
import { obterListasPublicas } from "@/lib/listas-publicas";
import { previaListaPublica } from "@/lib/listas";
import { VitrineLista } from "@/components/vitrine-lista";
import { CardsReviews } from "@/components/feed-musical";
import { consultarFeedReviews } from "@/lib/feed";
import { UiIcon } from "@/components/ui-icon";
import styles from "./page.module.css";

async function Charts() {
  const [rated,logged]=await Promise.all([consultarDestaques("melhor-avaliadas",12),consultarDestaques("mais-ouvidas",8)]);
  const feature=rated.ok&&rated.dados.length?rated.dados.slice(0,5):logged.ok?logged.dados.slice(0,5):[];
  return <>
    <div className={styles.discoverMain}>
      {feature.length?<RecordSpotlight records={feature.map(o=>({id:o.id_musicbrainz,title:o.titulo,artist:o.artista??"Unknown artist",cover:enderecoCapaAlbum(o.id_musicbrainz),score:o.media,ratings:o.quantidade_avaliacoes}))}/>:<div className={styles.spotlightEmpty}>{rated.ok&&logged.ok?<EmptyState title="Find your first record" href="/buscar" action="Explore music"/>:<ErrorState message="Unable to load album highlights."/>}</div>}
      <section className={styles.chart} aria-labelledby="most-logged">
        <div className={styles.sectionHead}><h2 id="most-logged">Most logged</h2><Link href="/albuns" aria-label="Browse albums"><UiIcon name="arrow-up-right" size={20}/></Link></div>
        {logged.ok?logged.dados.length?<ol className={styles.chartList}>
          {logged.dados.slice(0,5).map((o,i)=><li key={o.id_musicbrainz}>
            <Link href={`/albuns/${o.id_musicbrainz}`} className={styles.chartLink}>
              <span className={styles.rank}>{i+1}</span>
              <CapaAlbum url={enderecoCapaAlbum(o.id_musicbrainz)} titulo={o.titulo} className={styles.chartCover} sizes="46px"/>
              <div className={styles.chartCopy}><strong>{o.titulo}</strong><small>{o.artista??"Unknown artist"}</small></div>
              <span className={styles.chartCount}>{o.total_escutas} <small>{o.total_escutas===1?"log":"logs"}</small></span>
            </Link>
          </li>)}
        </ol>:<EmptyState title="No listening activity yet"/>:<ErrorState message={logged.mensagem}/>}
      </section>
    </div>
    <section className={styles.recordSection} aria-labelledby="top-rated">
      <div className={styles.sectionHead}><h2 id="top-rated">Highly rated</h2><Link href="/albuns">Explore albums <UiIcon name="arrow-up-right" size={16}/></Link></div>
      {rated.ok?rated.dados.length?<ul className={styles.recordGrid}>
        {rated.dados.slice(0,6).map(o=><li key={o.id_musicbrainz}>
          <Link href={`/albuns/${o.id_musicbrainz}`} className={styles.recordLink}>
            <CapaAlbum url={enderecoCapaAlbum(o.id_musicbrainz)} titulo={o.titulo} className={styles.recordCover} sizes="(max-width:760px) 31vw, 230px"/>
            <span className={styles.recordScore}>★ {o.media?.toFixed(1)}</span>
            <strong>{o.titulo}</strong><small>{o.artista??"Unknown artist"}</small>
          </Link>
        </li>)}
      </ul>:<EmptyState title="No ratings yet"/>:<ErrorState message={rated.mensagem}/>}
    </section>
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
  const previews=await Promise.all(lists.map(l=>previaListaPublica(l.id)));
  return <section className={styles.homeLists}><div className={styles.sectionHead}><h2>Record collections</h2><Link href="/listas/explorar">All lists <UiIcon name="arrow-up-right" size={16}/></Link></div>
    {lists.length?<ul className={styles.homeListGrid}>{lists.map((l,i)=><li key={l.id}><Link href={`/listas/${l.id}`} className={styles.homeListLink}><VitrineLista listaId={l.id} titulo={l.titulo} albuns={previews[i]}/><strong>{l.titulo}</strong></Link><p><Link href={`/usuarios/${encodeURIComponent(l.username)}`}>{l.nome_exibicao}</Link> · {l.total_itens} albums</p></li>)}</ul>:<EmptyState title="No collections yet" href="/listas" action="Create a list"/>}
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
