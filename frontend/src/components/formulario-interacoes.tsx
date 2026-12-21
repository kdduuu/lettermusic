"use client";
import { useActionState, type ReactNode } from "react";
import { registrarEscuta, registrarInteracao } from "@/app/acoes";
import { ESTADO_INICIAL } from "@/lib/estado-acoes";
import type { EstadoAlbum } from "@/lib/estado-album";
import { UiIcon, type IconName } from "@/components/ui-icon";
import styles from "./social-actions.module.css";

type Tipo = "ouvida" | "favorito" | "quero-ouvir";
function Acao({ id, tipo, ativo, label, icon }: { id:string; tipo:Tipo; ativo:boolean; label:string; icon:IconName }) {
  const [r, action, pending] = useActionState(registrarInteracao, ESTADO_INICIAL);
  const done = tipo === "ouvida" && ativo;
  const title = done ? "Already listened" : ativo ? (tipo === "favorito" ? "Remove from favorites" : "Remove from want to listen") : label;
  return <form action={action} className={styles.action} title={done?title:undefined}>
    <input type="hidden" name="id_musicbrainz" value={id}/>
    <input type="hidden" name="tipo" value={tipo}/>
    <input type="hidden" name="operacao" value={ativo ? "remover":"adicionar"}/>
    <button type="submit" disabled={pending || done} aria-pressed={ativo} aria-label={title} title={title} className={styles.iconAction}><UiIcon name={icon} size={23}/></button>
    {r.mensagem ? <p role="status" className={r.sucesso ? styles.srOnly : styles.error}>{r.mensagem}</p>:null}
  </form>;
}
export function FormularioInteracoes({id,estado,children}:{id:string;estado:EstadoAlbum;children?:ReactNode}) {
  const [r,action,pending]=useActionState(registrarEscuta,ESTADO_INICIAL);
  return <div role="group" aria-label="Your album activity" className={styles.actionGrid}>
    <Acao id={id} tipo="ouvida" ativo={estado.ouvida} label="Mark as listened" icon="check-circle"/>
    <Acao id={id} tipo="favorito" ativo={estado.favorito} label="Add to favorites" icon="heart"/>
    <Acao id={id} tipo="quero-ouvir" ativo={estado.quero_ouvir} label="Add to want to listen" icon="bookmark"/>
    <form action={action} className={styles.action}>
      <input type="hidden" name="id_musicbrainz" value={id}/>
      <button type="submit" disabled={pending} className={styles.iconAction} aria-label={`Log a play (${estado.quantidade_escutas} logged)`} title={`Log a play · ${estado.quantidade_escutas} ${estado.quantidade_escutas===1?"play":"plays"}`}>
        <UiIcon name="headphones" size={23}/>{estado.quantidade_escutas>0?<span className={styles.count}>{estado.quantidade_escutas}</span>:null}
      </button>
      {r.mensagem ? <p role="status" className={r.sucesso ? styles.srOnly : styles.error}>{r.mensagem}</p>:null}
    </form>
    {children}
  </div>;
}
