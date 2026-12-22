"use client";

import { UiIcon } from "./ui-icon";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { CapaAlbum } from "@/components/capa-album";
import styles from "./faixas-interativas.module.css";

export type FaixaAlbum = {
  disco: number;
  numero: string;
  titulo: string;
  duracao_ms: number | null;
};

function duracao(ms: number | null) {
  if (ms === null) return null;
  const segundos = Math.floor(ms / 1000);
  return Math.floor(segundos / 60) + ":" + String(segundos % 60).padStart(2, "0");
}

export function FaixasInterativas({
  faixas, artista, capa, album, ano,
}: {
  faixas: FaixaAlbum[];
  artista: string;
  capa: string | null;
  album: string;
  ano?: string | null;
}) {
  const dialogo = useRef<HTMLDialogElement>(null);
  const [selecionada, setSelecionada] = useState<(FaixaAlbum & { numeroVisual: number }) | null>(null);

  useEffect(() => {
    if (selecionada && dialogo.current && !dialogo.current.open) dialogo.current.showModal();
  }, [selecionada]);

  function abrir(faixa: FaixaAlbum, numeroVisual: number) {
    setSelecionada({ ...faixa, numeroVisual });
  }
  function fechar() {
    dialogo.current?.close();
  }

  return (
    <>
      <ol className={styles.faixas}>
        {faixas.map((faixa, indice) => (
          <li key={faixa.disco + "-" + faixa.numero + "-" + indice}>
            <button
              type="button"
              onClick={() => abrir(faixa, indice + 1)}
              aria-label={"Open track " + faixa.titulo}
              className={styles.linha}
            >
              <span className={styles.numero}>{indice + 1}</span>
              <span className={styles.titulo}>{faixa.titulo}</span>
              <span className={styles.duracao}>{duracao(faixa.duracao_ms) ?? "—"}</span>
              <span className={styles.seta} aria-hidden="true"><UiIcon name="arrow-up-right" size={13}/></span>
            </button>
          </li>
        ))}
      </ol>
      <dialog
        ref={dialogo}
        className={styles.dialogo}
        onClose={() => setSelecionada(null)}
        onClick={(event) => {
          if (event.target === event.currentTarget) fechar();
        }}
        aria-labelledby="titulo-faixa-modal"
      >
        <div className={styles.card}>
          {selecionada ? (
            <>
              <div className={styles.cardHeader}>
                <span className={styles.numeroModal}>{String(selecionada.numeroVisual).padStart(2, "0")}</span>
                <button type="button" className={styles.fechar} onClick={fechar} aria-label="Close track details">×</button>
              </div>
              <CapaAlbum url={capa} titulo={album} className={styles.capa} sizes="254px" />
              <div className={styles.info}>
                <h3 id="titulo-faixa-modal">{selecionada.titulo}</h3>
                <p className={styles.artista}>{artista}</p>
                <p className={styles.album}>{[album, ano].filter(Boolean).join(" · ")}</p>
                <Link prefetch={false} className={styles.trackLink} onClick={fechar} href={`/buscar?categoria=faixas&termo=${encodeURIComponent((selecionada.titulo+" "+artista).slice(0,100))}`}>Find recording <UiIcon name="arrow-up-right" size={12}/></Link>
              </div>
            </>
          ) : <span id="titulo-faixa-modal" className={styles.oculto}>Track</span>}
        </div>
      </dialog>
    </>
  );
}

