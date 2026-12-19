import { LoadingState, ErrorState, EmptyState } from "@/components/estados-visuais";
import { previaListaPublica } from "@/lib/listas";
import { UiIcon } from "@/components/ui-icon";
import Link from "next/link";
import { Suspense } from "react";
import { CapaAlbum } from "@/components/capa-album";
import { obterCapaAlbum } from "@/lib/catalogo";
import { consultarDestaques } from "@/lib/feed";
import { catalogoLocal } from "@/lib/exploracao";
import { obterListasPublicas } from "@/lib/listas-publicas";
import { VitrineLista } from "@/components/vitrine-lista";
import { DestaquesMusicais, ReviewsRecentes } from "@/components/feed-musical";
import styles from "./page.module.css";

async function DestaquesEditoriais() {
  const [populares, catalogo] = await Promise.all([
    consultarDestaques("mais-ouvidas", 12), catalogoLocal("", "todos", 1, 12),
  ]);
  const popularesIds = new Set(populares.ok ? populares.dados.map(o => o.id_musicbrainz) : []);
  const obras = catalogo.ok ? catalogo.dados.resultados : [];
  const candidatos = [...obras.filter(o => !popularesIds.has(o.id_musicbrainz)), ...obras, ...(populares.ok ? populares.dados : [])];
  const selecionados = [...new Map(candidatos.map(o => [o.id_musicbrainz, o])).values()].slice(0, 3);
  if (!selecionados.length) return catalogo.ok ? <EmptyState title="No albums yet" href="/buscar" action="Explore music"/> : <ErrorState message={catalogo.mensagem}/>;
  const capas = await Promise.all(selecionados.map(o => obterCapaAlbum(o.id_musicbrainz)));
  return <div className={styles.featureGrid} data-count={selecionados.length}>
    {selecionados.map((obra,i) => <Link className={styles.featureCard} key={obra.id_musicbrainz} href={"/albuns/" + encodeURIComponent(obra.id_musicbrainz)}>
      <CapaAlbum url={capas[i]} titulo={obra.titulo} className={styles.featureArt} sizes={i===0?"(max-width: 600px) 47vw, 460px":"(max-width: 600px) 46vw, 300px"} priority={i===0} />
      <div className={styles.featureCopy}><h2>{obra.titulo}</h2><p>{obra.artista ?? "Unknown artist"}</p><span className={styles.featureAction}>Explore album <UiIcon name="arrow-up-right" size={16}/></span></div>
    </Link>)}
  </div>;
}

async function ListasDaComunidade() {
  const resultado = await obterListasPublicas(1);
  if (!resultado.ok) return <section className={styles.descobertaSecao}><h2>Lists</h2><ErrorState message={resultado.mensagem}/></section>;
  const listas = resultado.dados.resultados.slice(0, 3);
  const previews = await Promise.all(listas.map(lista => previaListaPublica(lista.id)));
  return (
    <section className={styles.descobertaSecao} aria-labelledby="listas-comunidade">
      <div className={styles.tituloDescoberta}>
        <h2 id="listas-comunidade">Lists</h2>
        <Link href="/listas/explorar" aria-label="All lists" title="All lists"><UiIcon name="arrow-right"/></Link>
      </div>
      {resultado.dados.resultados.length ? <ul className={styles.listasHome}>
        {listas.map((lista, i) => (
          <li key={lista.id}>
            <Link className={styles.listaCover} href={"/listas/" + lista.id} aria-label={"Open list " + lista.titulo}>
              <VitrineLista listaId={lista.id} titulo={lista.titulo} compacta albuns={previews[i]} />
            </Link>
            <div className={styles.listaMeta}>
              <Link className={styles.listaTitle} href={"/listas/" + lista.id}>{lista.titulo}</Link>
              <p><Link href={"/usuarios/" + encodeURIComponent(lista.username)}>{lista.nome_exibicao}</Link> · {lista.total_itens} {lista.total_itens === 1 ? "album" : "albums"}</p>
            </div>
          </li>
        ))}
      </ul> : <p className={styles.message}>No public lists yet.</p>}
    </section>
  );
}


export default function Home() {
  return <main className={styles.container + " " + styles.magazineHome}>
    <header className={styles.magazineHeader}>
      <div><h1>Discover<span style={{color:"var(--lm-accent)"}}>.</span></h1><p>Find your next favorite album. See what the community is listening to.</p></div>
      <Link href="/albuns" className={styles.discoverLink} aria-label="Browse albums" title="Browse albums">Browse albums <UiIcon name="arrow-up-right"/></Link>
    </header>
    <section aria-label="Featured albums">
      <Suspense fallback={<LoadingState label="Loading albums…" kind="hero" count={3}/>}><DestaquesEditoriais /></Suspense>
    </section>
    <section className={styles.magazineSection} aria-labelledby="mais-ouvidas">
      <div className={styles.tituloDescoberta}><h2 id="mais-ouvidas">Most played</h2></div>
      <Suspense fallback={<LoadingState label="Loading albums…"/>}><DestaquesMusicais tipo="mais-ouvidas" /></Suspense>
    </section>
    <section className={styles.magazineSection} aria-labelledby="top-rated">
      <div className={styles.tituloDescoberta}><h2 id="top-rated">Top rated</h2></div>
      <Suspense fallback={<LoadingState label="Loading rankings…"/>}><DestaquesMusicais tipo="melhor-avaliadas"/></Suspense>
    </section>
    <div className={styles.editorialColumns + " " + styles.socialCards}>
      <section className={styles.magazineSection} aria-labelledby="reviews-recentes">
        <div className={styles.tituloDescoberta}><h2 id="reviews-recentes">Reviews</h2><Link href="/reviews" aria-label="All reviews" title="All reviews"><UiIcon name="arrow-right"/></Link></div>
        <Suspense fallback={<LoadingState label="Loading reviews…" kind="rows" count={3}/>}><ReviewsRecentes /></Suspense>
      </section>
      <Suspense fallback={<LoadingState label="Loading lists…" kind="rows" count={3}/>}><ListasDaComunidade /></Suspense>
    </div>
  </main>;
}

