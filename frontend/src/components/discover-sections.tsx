"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type CSSProperties } from "react";
import { CapaAlbum } from "./capa-album";
import { VitrineLista } from "./vitrine-lista";
import { UiIcon } from "./ui-icon";
import { useDiscoverMotion, useRotationPause } from "./discover-motion";
import type { ListaDescoberta } from "@/lib/listas-publicas";
import styles from "@/app/page.module.css";

export type DiscoverRecord = { id: string; title: string; artist: string; cover: string | null; year?: string };

function PauseControl({ paused, toggle, label }: { paused: boolean; toggle: () => void; label: string }) {
  return <button type="button" className={styles.motionButton} onClick={toggle}
    aria-label={`${paused ? "Resume" : "Pause"} ${label}`} aria-pressed={paused}
    title={`${paused ? "Resume" : "Pause"} ${label}`}>{paused ? "▶" : "Ⅱ"}</button>;
}

function NextControl({ onClick, label, reverse = false, disabled = false }: {
  onClick: () => void; label: string; reverse?: boolean; disabled?: boolean;
}) {
  return <button type="button" className={styles.motionButton} onClick={onClick}
    aria-label={label} title={label} disabled={disabled}>
    <span className={reverse ? styles.reverseArrow : undefined}><UiIcon name="chevron-right" size={18}/></span>
  </button>;
}

export function DiscoverShelves({ records }: { records: DiscoverRecord[] }) {
  const section = useRef<HTMLElement>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [index, setIndex] = useState(0);
  const [moving, setMoving] = useState(false);
  const { paused, toggle } = useRotationPause();
  const visibleCount = Math.min(5, records.length);
  const canRotate = records.length > visibleCount;
  const advance = useCallback(() => {
    if (!canRotate || timer.current !== null) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setIndex(i => (i + 1) % records.length);
      return;
    }
    setMoving(true);
    timer.current = setTimeout(() => {
      timer.current = null;
      setIndex(i => (i + 1) % records.length);
      setMoving(false);
    }, 440);
  }, [canRotate, records.length]);
  useEffect(() => () => { if (timer.current !== null) clearTimeout(timer.current); timer.current = null; }, []);
  useDiscoverMotion(section, canRotate && !paused, 5000, advance);
  const rows = Array.from({ length: visibleCount + (canRotate ? 1 : 0) }, (_, offset) => records[(index + offset) % records.length]);

  return <section ref={section} className={styles.chart} aria-labelledby="from-shelves">
    <div className={styles.sectionHead}>
      <h2 id="from-shelves">From the shelves</h2>
      <div className={styles.sectionActions}>
        {canRotate && <>
          <PauseControl paused={paused} toggle={toggle} label="shelf rotation"/>
          <NextControl onClick={advance} label="Next shelf record" disabled={moving}/>
        </>}
        <Link href="/albuns" aria-label="Browse albums"><UiIcon name="arrow-up-right" size={20}/></Link>
      </div>
    </div>
    <div className={styles.chartWindow} style={{ "--visible-rows": visibleCount } as CSSProperties} data-motion-content>
      <ul className={`${styles.chartList} ${styles.rollingChart}`} data-moving={moving}>
        {rows.map((record, offset) => <li key={record.id} aria-hidden={offset >= visibleCount || undefined} inert={offset >= visibleCount}>
          <Link prefetch={false} href={`/albuns/${record.id}`} className={styles.chartLink}>
            <CapaAlbum url={record.cover} titulo={record.title} className={styles.chartCover} sizes="56px"/>
            <div className={styles.chartCopy}><strong>{record.title}</strong><small>{record.artist}</small></div>
            <span className={styles.chartCount}>{record.year}</span>
          </Link>
        </li>)}
      </ul>
    </div>
  </section>;
}

export function DiscoverYears({ records }: { records: DiscoverRecord[] }) {
  const section = useRef<HTMLElement>(null);
  const rail = useRef<HTMLUListElement>(null);
  const { paused, toggle } = useRotationPause();
  const [canScroll, setCanScroll] = useState(records.length > 6);
  useEffect(() => {
    const element = rail.current;
    if (!element) return;
    const measure = () => setCanScroll(element.scrollWidth - element.clientWidth > 2);
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    const frame = requestAnimationFrame(measure);
    return () => { observer.disconnect(); cancelAnimationFrame(frame); };
  }, [records.length]);
  const shift = useCallback((direction: number) => {
    const element = rail.current;
    if (!element || element.children.length < 2) return;
    const max = element.scrollWidth - element.clientWidth;
    if (max <= 2) return;
    const step = element.children[1].getBoundingClientRect().left - element.children[0].getBoundingClientRect().left;
    if (step <= 0) return;
    const wrap = direction > 0 ? element.scrollLeft >= max - 2 : element.scrollLeft <= 2;
    const left = wrap ? (direction > 0 ? 0 : max) : Math.max(0, Math.min(max, element.scrollLeft + step * direction));
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    element.scrollTo({ left, behavior: wrap || reduceMotion ? "auto" : "smooth" });
  }, []);
  const advance = useCallback(() => shift(1), [shift]);
  useDiscoverMotion(section, canScroll && !paused, 6500, advance);

  return <section ref={section} className={styles.recordSection} aria-labelledby="across-years">
    <div className={styles.sectionHead}>
      <h2 id="across-years">Across the years</h2>
      <div className={styles.sectionActions}>
        {canScroll && <>
          <PauseControl paused={paused} toggle={toggle} label="album rotation"/>
          <NextControl onClick={() => shift(-1)} label="Previous album" reverse/>
          <NextControl onClick={advance} label="Next album"/>
        </>}
        <Link href="/albuns">Explore albums <UiIcon name="arrow-up-right" size={16}/></Link>
      </div>
    </div>
    <ul ref={rail} className={`${styles.recordGrid} ${styles.yearsRail}`} data-motion-content>
      {records.map(record => <li key={record.id}>
        <Link prefetch={false} href={`/albuns/${record.id}`} className={styles.recordLink}>
          <CapaAlbum url={record.cover} titulo={record.title} className={styles.recordCover} sizes="(max-width:760px) 31vw, 230px"/>
          <strong>{record.title}</strong>
          <small>{[record.artist, record.year].filter(Boolean).join(" · ")}</small>
        </Link>
      </li>)}
    </ul>
  </section>;
}

export function DiscoverCollections({ lists }: { lists: ListaDescoberta[] }) {
  const [index, setIndex] = useState(0);
  const items = Array.from({ length: Math.min(4, lists.length) }, (_, offset) => lists[(index + offset) % lists.length]);
  return <section className={styles.homeLists}>
    <div className={styles.sectionHead}>
      <h2>Record collections</h2>
      <div className={styles.sectionActions}>
        {lists.length > 4 && <NextControl label="More collections" onClick={() => setIndex(i => (i + 4) % lists.length)}/>}
        <Link href="/listas/explorar">All lists <UiIcon name="arrow-up-right" size={16}/></Link>
      </div>
    </div>
    <ul key={index} className={`${styles.homeListGrid} ${index ? styles.collectionReveal : ""}`}>
      {items.map(list => <li key={list.id}>
        <Link href={`/listas/${list.id}`} className={styles.homeListLink}>
          <VitrineLista listaId={list.id} titulo={list.titulo}/><strong>{list.titulo}</strong>
        </Link>
        <p><Link href={`/usuarios/${encodeURIComponent(list.username)}`}>{list.nome_exibicao}</Link> · {list.total_itens} albums</p>
      </li>)}
    </ul>
  </section>;
}
