import { MemberAvatar } from "./member-avatar";
import Link from "next/link";
import { Suspense } from "react";
import { sair } from "@/app/acoes";
import { obterUsuarioAutenticado } from "@/lib/sessao";
import { UiIcon } from "./ui-icon";
import styles from "./site-header.module.css";
import { ContaLink, NavegacaoPrincipal, NavegacaoPrincipalEstatica } from "./navegacao-principal";

async function AreaConta() {
  const usuario=await obterUsuarioAutenticado();
  if(!usuario) return <div className={styles.conta}>
    <Link href="/entrar" className={styles.signin}>Sign in</Link>
    <Link href="/cadastro" className={styles.signup}><span>Join <span translate="no" className="notranslate">Lettermusic</span></span> <UiIcon name="arrow-up-right" size={16}/></Link>
  </div>;
  return <div className={styles.conta}>
    <div className={styles.personal}>
      <ContaLink href="/biblioteca"><UiIcon name="library" size={19}/> Library</ContaLink>
      <ContaLink href="/listas"><UiIcon name="bookmark" size={19}/> My lists</ContaLink>
      <ContaLink href={`/usuarios/${encodeURIComponent(usuario.username)}`}><MemberAvatar className={styles.initial} name={usuario.nome_exibicao} username={usuario.username}/><span>{usuario.nome_exibicao}</span></ContaLink>
    </div>
    <div className={styles.accountLinks}><ContaLink href="/conta">Settings</ContaLink><form action={sair}><button type="submit">Sign out</button></form></div>
  </div>;
}
export function SiteHeader(){
  return <aside className={styles.header} aria-label="Site navigation">
    <Link className={`${styles.brand} notranslate`} href="/" aria-label="Lettermusic home" translate="no"><span className={styles.logo} aria-hidden="true"><i/><i/><i/></span><span>letter<br/>music<span className={styles.period}>.</span></span></Link>
    <Suspense fallback={<NavegacaoPrincipalEstatica/>}><NavegacaoPrincipal/></Suspense>
    <div className={styles.bottom}>
      <Suspense fallback={<span className={styles.aguardando}>Account</span>}><AreaConta/></Suspense>
      <div className={styles.sideFoot}><a href="https://musicbrainz.org/" target="_blank" rel="noreferrer">Music data by MusicBrainz <UiIcon name="arrow-up-right" inline/></a></div>
    </div>
  </aside>;
}
