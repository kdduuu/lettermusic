import Link from "next/link";
import { LoadingState, ErrorState } from "@/components/estados-visuais";
import { Suspense } from "react";
import { CardsReviews } from "@/components/feed-musical";
import { consultarFeedReviews } from "@/lib/feed";
import styles from "./page.module.css";

type Parametros = Promise<{ pagina?: string | string[] }>;

function obterPagina(valor: string | string[] | undefined): number {
  if (typeof valor !== "string" || !/^\d+$/.test(valor)) return 1;
  const pagina = Number(valor);
  return Number.isSafeInteger(pagina) && pagina >= 1 && pagina <= 10000 ? pagina : 1;
}

async function ConteudoReviews({ searchParams }: { searchParams: Parametros }) {
  const pagina = obterPagina((await searchParams).pagina);
  const resultado = await consultarFeedReviews(pagina, 12);
  if (!resultado.ok) return <ErrorState message={resultado.mensagem}/>;
  const { dados } = resultado;
  return (
    <>
      <CardsReviews reviews={dados.resultados} apresentacao="editorial" />
      {(pagina > 1 || dados.tem_proxima) ? <nav className={styles.paginacao} aria-label="Review pages">
        {pagina > 1 ? <Link href={`/reviews?pagina=${pagina - 1}`}>Previous</Link> : null}
        <span>Page {pagina}</span>
        {dados.tem_proxima && pagina < 10000 ? <Link href={`/reviews?pagina=${pagina + 1}`}>Next</Link> : null}
      </nav> : null}
    </>
  );
}

export default function ReviewsPage({ searchParams }: { searchParams: Parametros }) {
  return (
    <main className={styles.container}>
      <header className={styles.cabecalhoEditorial}>
        <div>
          <h1>Reviews<span style={{color:"var(--lm-accent)"}}>.</span></h1><p>Music through the ears of the community.</p>
        </div>
        
      </header>
      <Suspense fallback={<LoadingState label="Loading reviews…" kind="rows" count={5}/>}>
        <ConteudoReviews searchParams={searchParams} />
      </Suspense>
    </main>
  );
}
