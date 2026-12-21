"use client";

import { useId, useState } from "react";
import Link from "next/link";
import type { EstadoAlbum } from "@/lib/estado-album";
import type { ListaMusical } from "@/lib/listas";
import { FormularioInteracoes } from "./formulario-interacoes";
import { FormularioAvaliacao, FormularioReview } from "./formulario-avaliacao";
import { FormularioAdicionarAlbum } from "./formularios-listas";
import { UiIcon } from "./ui-icon";
import styles from "./social-actions.module.css";

export function AlbumActivity({id, estado, listas, erroListas}:{
  id:string; estado:EstadoAlbum; listas:ListaMusical[]; erroListas?:string;
}) {
  const [open, setOpen] = useState<"review"|"lists"|null>(null);
  const panelId = useId();
  const reviewTitle = estado.review===null?"Write a review":"Edit review";
  return <div className={styles.activity}>
    <FormularioInteracoes id={id} estado={estado}>
      <button type="button" className={styles.iconAction} data-active={estado.review!==null} aria-expanded={open==="review"} aria-controls={panelId+"-review"} title={reviewTitle} aria-label={reviewTitle} onClick={()=>setOpen(v=>v==="review"?null:"review")}><UiIcon name="pen" size={23}/></button>
      <button type="button" className={styles.iconAction} aria-expanded={open==="lists"} aria-controls={panelId+"-lists"} title="Add to a list" aria-label="Add to a list" onClick={()=>setOpen(v=>v==="lists"?null:"lists")}><UiIcon name="list-plus" size={23}/></button>
    </FormularioInteracoes>
    <FormularioAvaliacao id={id} estado={estado}/>
    {estado.nota===null && estado.review===null?<p className={styles.hint}>First rating or review logs a play.</p>:null}
    <div id={panelId+"-review"} hidden={open!=="review"}>
      <FormularioReview id={id} estado={estado}/>
    </div>
    <div id={panelId+"-lists"} hidden={open!=="lists"} className={styles.disclosure}>
      {listas.length?<FormularioAdicionarAlbum idMusicBrainz={id} listas={listas}/>:<p className={styles.hint}>{erroListas??"You have no lists yet."} <Link href="/listas">Manage lists</Link></p>}
    </div>
  </div>;
}
