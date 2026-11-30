"use client";

import { useState, type ReactNode } from "react";
import styles from "./page.module.css";

export function AtividadesResponsivas({ total, children }: {
  total: number;
  children: ReactNode;
}) {
  const [expandido, setExpandido] = useState(false);

  return (
    <>
      <ul id="community-activity-list" className={styles.atividades} data-expanded={expandido}>
        {children}
      </ul>
      {total > 5 ? (
        <button
          type="button"
          className={styles.maisAtividades}
          aria-controls="community-activity-list"
          aria-expanded={expandido}
          onClick={() => setExpandido(valor => !valor)}
        >
          {expandido ? "Show less activity" : "Show more activity"}
        </button>
      ) : null}
    </>
  );
}
