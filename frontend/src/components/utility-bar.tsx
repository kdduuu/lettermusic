"use client";
import Link from "next/link";
import {Suspense} from "react";
import {usePathname} from "next/navigation";
import {UiIcon} from "./ui-icon";
import styles from "./site-header.module.css";

function Bar({path}:{path:string}){
  return <header className={styles.utility}>
    {path==="/buscar"?<Link href="/albuns" className={styles.contextLink}><UiIcon name="disc" size={19}/> Community catalog</Link>:<form action="/buscar" method="get" role="search" className={styles.search}>
      <label htmlFor="busca-cabecalho" className={styles.srOnly}>Search music</label><UiIcon name="search" size={19}/>
      <input id="busca-cabecalho" name="termo" type="search" minLength={2} maxLength={100} required placeholder="Find an album, artist or track"/>
      <button type="submit" aria-label="Search" title="Search"><UiIcon name="arrow-right" size={21}/></button>
    </form>}
    {path!=="/buscar"?<Link className={styles.browseLink} href="/buscar" aria-label="Full catalog search"><UiIcon name="disc" size={18}/> Full catalog <UiIcon name="arrow-up-right" size={15}/></Link>:null}
  </header>;
}

function DynamicBar(){return <Bar path={usePathname()??""}/>;}
export function UtilityBar(){return <Suspense fallback={<Bar path=""/>}><DynamicBar/></Suspense>;}
