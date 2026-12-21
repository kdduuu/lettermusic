"use client";
import { UiIcon } from "./ui-icon";
import { useRef } from "react";
import type { ReactNode } from "react";
import styles from "./album-shelf.module.css";

export function AlbumShelf({ children, label }: {children: ReactNode; label: string}) {
  const viewport = useRef<HTMLDivElement>(null);
  function move(direction: number) {
    const el = viewport.current;
    if (!el) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el.scrollBy({left: direction * el.clientWidth * .85, behavior: reduced?"instant":"smooth"});
  }
  return <div className={styles.shelf}>
    <div className={styles.controls}>
      <button type="button" onClick={()=>move(-1)} aria-label={`Previous ${label}`}><UiIcon name="arrow-left" inline/></button>
      <button type="button" onClick={()=>move(1)} aria-label={`Next ${label}`}><UiIcon name="arrow-right" inline/></button>
    </div>
    <div className={styles.viewport} ref={viewport} tabIndex={0} aria-label={label}>{children}</div>
  </div>;
}
