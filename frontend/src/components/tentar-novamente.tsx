"use client";
import { createContext, useContext, useRef, useState, type ReactNode } from "react";
import controles from "./controles.module.css";

type Recuperacao = { tentar: () => void; pendente: boolean };
const ContextoRecuperacao = createContext<Recuperacao | null>(null);

// A acao consulta apenas os dados da secao no servidor. Nao invalida a
// pagina inteira, nao expoe o backend nem altera o restante da interface.
export function SecaoRecuperavel({ children, repetirAction }: {
  children: ReactNode;
  repetirAction: () => Promise<ReactNode>;
}) {
  const [conteudo, setConteudo] = useState<ReactNode>(null);
  const [pendente, setPendente] = useState(false);
  const emCurso = useRef(false);

  async function tentar() {
    if (emCurso.current) return;
    emCurso.current = true;
    setPendente(true);
    try {
      const atualizado = await repetirAction();
      // null significa que a consulta ainda falhou; conservar o aviso e botao.
      if (atualizado !== null) setConteudo(atualizado);
    } catch {
      // Falha de transporte: manter a secao disponivel para nova tentativa.
    } finally {
      emCurso.current = false;
      setPendente(false);
    }
  }

  return <ContextoRecuperacao.Provider value={{ tentar, pendente }}>
    {conteudo ?? children}
  </ContextoRecuperacao.Provider>;
}

export function TentarNovamente() {
  const secao = useContext(ContextoRecuperacao);
  const [pendente, setPendente] = useState(false);
  const ocupada = secao?.pendente ?? pendente;

  return <button type="button" className={controles.retry} disabled={ocupada}
    aria-busy={ocupada}
    onClick={() => {
      if (secao) secao.tentar();
      else {
        setPendente(true);
        window.location.reload();
      }
    }}>
    {ocupada ? "Retrying…" : "Try again"}
  </button>;
}
