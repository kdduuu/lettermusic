import Link from "next/link";
import { LoadingState, EmptyState, ErrorState } from "@/components/estados-visuais";
import { Suspense } from "react";
import { obterListasPublicas } from "@/lib/listas-publicas";
import { VitrineLista } from "@/components/vitrine-lista";
import styles from "../page.module.css";

type Parametros = Promise<{
  pagina?: string | string[];
}>;


async function Conteudo({
  searchParams,
}: {
  searchParams: Parametros;
}) {
  const parametros = await searchParams;

  const numero = typeof parametros.pagina === "string"
    ? parametros.pagina : "";

  const pagina = /^[1-9]\d{0,4}$/.test(numero)
    ? Math.min(10000, Number(numero)) : 1;

  const resultado = await obterListasPublicas(pagina);

  return (
    <>
      <div className={styles.cabecalho}>
        <div>
          
          <h1>Lists <small className={styles.total}>{resultado.ok?resultado.dados.total:null}</small></h1>
          
        </div>
        <Link href="/listas" className={styles.linkPerfil}>
          My lists
        </Link>
      </div>

      <section className={styles.listagem}>
        {!resultado.ok ? (
          <ErrorState message={resultado.mensagem}/>
        ) : resultado.dados.resultados.length === 0 ? (
          <EmptyState title={pagina > 1 ? "No more lists" : "No public lists yet"} href="/listas" action="Create a list"/>
        ) : (
          <ul className={styles.grade+" "+styles.publicGrade}>
            {resultado.dados.resultados.map((lista) => (
              <li key={lista.id}>
                <div className={styles.cartao}><Link
                  className={styles.artLink}
                  aria-label={`Open list ${lista.titulo}`}
                  href={`/listas/${lista.id}`}
                >
                  <VitrineLista listaId={lista.id} titulo={lista.titulo}/></Link>
                  <div className={styles.listCopy}><h3><Link href={`/listas/${lista.id}`}>{lista.titulo}</Link></h3>{lista.descricao?<p className={styles.descricao}>{lista.descricao}</p>:null}
                  <span className={styles.visibilidade}>{lista.total_itens} {lista.total_itens===1?"album":"albums"}</span>
                <p className={styles.autorPublico}>
                  <Link href={`/usuarios/${encodeURIComponent(lista.username)}`}>
                    {lista.nome_exibicao}
                  </Link>
                </p></div></div>
              </li>
            ))}
          </ul>
        )}

        {resultado.ok &&
          (pagina > 1 || resultado.dados.tem_proxima) ? (
          <nav
            className={styles.paginacao}
            aria-label="Public list pages"
          >
            {pagina > 1 ? (
              <Link href={`/listas/explorar?pagina=${pagina - 1}`}>
                Previous
              </Link>
            ) : null}
            <span>Page {pagina}</span>
            {resultado.dados.tem_proxima ? (
              <Link href={`/listas/explorar?pagina=${pagina + 1}`}>
                Next
              </Link>
            ) : null}
          </nav>
        ) : null}
      </section>
    </>
  );
}

export default function ExplorarListasPage({
  searchParams,
}: {
  searchParams: Parametros;
}) {
  return (
    <main className={styles.container}>
      <Suspense
        fallback={
          <LoadingState label="Loading lists…" count={4}/>
        }
      >
        <Conteudo searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

