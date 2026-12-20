"use client";
import { useEffect, useState, type CSSProperties } from "react";
import Link from "next/link";
import { CapaAlbum } from "./capa-album";
import { UiIcon } from "./ui-icon";
import styles from "./record-spotlight.module.css";
import { paletteFromImage, prefersDarkInk } from "@/lib/cover-palette";

type Record = {id:string;title:string;artist:string;cover:string|null;score?:number;ratings?:number};
export function RecordSpotlight({records}:{records:Record[]}) {
  const [index,setIndex]=useState(0);
  const [colors,setColors]=useState<{[id: string]: [number, number, number]}>({});
  const [paused,setPaused]=useState(false);
  const [hover,setHover]=useState(false);
  const [focused,setFocused]=useState(false);
  useEffect(()=>{
    if(paused||hover||focused||records.length<2)return;
    const timer=setInterval(()=>{
      if(!document.hidden&&!window.matchMedia("(prefers-reduced-motion: reduce)").matches) setIndex(i=>(i+1)%records.length);
    },9000);
    return ()=>clearInterval(timer);
  },[paused,hover,focused,records.length]);
  if(!records.length)return null;
  const currentIndex=index%records.length;
  const record=records[currentIndex];
  const color = colors[record.id] ?? [39, 39, 39];
  const darkInk = prefersDarkInk(color);
  const palette = {"--spotlight-bg": `rgb(${color.join(",")})`, "--spotlight-ink": darkInk ? "#000" : "#fff", "--spotlight-line": darkInk ? "#0005" : "#fff5"} as CSSProperties;
  function choose(i:number){setPaused(true);setIndex((i+records.length)%records.length);}
  return <section className={styles.spotlight} style={palette} aria-label="Album spotlight" onMouseEnter={()=>setHover(true)} onMouseLeave={()=>setHover(false)} onFocusCapture={()=>setFocused(true)} onBlurCapture={e=>{if(!e.currentTarget.contains(e.relatedTarget))setFocused(false);}}>
    <div className={styles.content}>
      <div className={styles.topline}><span>In rotation</span>{record.score!==undefined?<span>★ {record.score.toFixed(1)}{record.ratings!==undefined?<small> / {record.ratings} {record.ratings===1?"rating":"ratings"}</small>:null}</span>:null}</div>
      <div className={styles.copy} key={record.id}>
        <h2><Link href={`/albuns/${record.id}`}>{record.title}</Link></h2>
        <p>{record.artist}</p>
        <Link className={styles.action} href={`/albuns/${record.id}`}>Explore record <UiIcon name="arrow-up-right" size={18}/></Link>
      </div>
      {records.length>1?<div className={styles.controls}>
        {records.map((r,i)=><button type="button" key={r.id} aria-label={`Show ${r.title}`} aria-pressed={i===currentIndex} onClick={()=>choose(i)} className={styles.dot}/>)}
        <button type="button" className={styles.pause} onClick={()=>setPaused(p=>!p)} aria-label={paused?"Resume automatic rotation":"Pause automatic rotation"}>{paused?"▶":"Ⅱ"}</button>
        <span className={styles.counter}>{currentIndex+1} / {records.length}</span>
      </div>:null}
    </div>
    <Link className={styles.art} href={`/albuns/${record.id}`} aria-label={`Explore ${record.title}`}>
      <span className={styles.vinyl} aria-hidden="true"><i/></span>
      <CapaAlbum key={record.id} url={record.cover} titulo={record.title} className={styles.cover} sizes="(max-width:760px) 54vw, 280px" priority={currentIndex===0} onImageReady={image=>{
        const sampled = paletteFromImage(image);
        if (sampled) setColors(previous=>({...previous,[record.id]:sampled}));
      }}/>
    </Link>
  </section>;
}
