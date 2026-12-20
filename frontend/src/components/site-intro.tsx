"use client";

import { useEffect, useRef } from "react";
import styles from "./site-intro.module.css";

const INTRO_KEY = "lettermusic_intro_seen";
let shownInDocument = false;

/** Uma abertura curta por aba, independente da sessao de autenticacao. */
export function SiteIntro() {
  const overlay = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const element = overlay.current;
    if (!element || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let timeout: ReturnType<typeof setTimeout> | undefined;
    let dismissed = false;
    const dismiss = () => { dismissed = true; element.hidden = true; };

    // Aguarda um frame para nao marcar a abertura no ciclo de teste do StrictMode.
    const frame = window.requestAnimationFrame(() => {
      if (dismissed || shownInDocument || document.hidden) return;
      try {
        if (sessionStorage.getItem(INTRO_KEY)) return;
        sessionStorage.setItem(INTRO_KEY, "1");
      } catch { /* storage indisponivel: apenas uma vez neste documento */ }
      shownInDocument = true;
      element.hidden = false;
      timeout = setTimeout(dismiss, 1450);
    });
    // A abertura nunca impede uma interacao ou a navegacao normal.
    window.addEventListener("pointerdown", dismiss, { passive: true });
    window.addEventListener("keydown", dismiss);
    window.addEventListener("scroll", dismiss, { passive: true });
    return () => {
      window.cancelAnimationFrame(frame);
      if (timeout) clearTimeout(timeout);
      window.removeEventListener("pointerdown", dismiss);
      window.removeEventListener("keydown", dismiss);
      window.removeEventListener("scroll", dismiss);
      dismiss();
    };
  }, []);

  return <div ref={overlay} hidden aria-hidden="true" className={styles.intro}>
    <div className={styles.brand}>
      <span className={styles.disc}><i/><i/><i/></span>
      <span className={styles.wordmark}>letter<br/>music<span>.</span></span>
    </div>
  </div>;
}
