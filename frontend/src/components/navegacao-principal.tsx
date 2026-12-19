"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { UiIcon, type IconName } from "./ui-icon";
import styles from "./site-header.module.css";

const rotas: {href:string;prefixo:string;titulo:string;icon:IconName}[] = [
  {href:"/",prefixo:"/",titulo:"Discover",icon:"compass"},
  {href:"/albuns",prefixo:"/albuns",titulo:"Albums",icon:"disc"},
  {href:"/reviews",prefixo:"/reviews",titulo:"Reviews",icon:"pen"},
  {href:"/listas/explorar",prefixo:"/listas",titulo:"Lists",icon:"list-plus"},
  {href:"/comunidade",prefixo:"/comunidade",titulo:"Community",icon:"users"},
];

function LinksPrincipais({pathname}:{pathname:string}) {
  return <nav className={styles.nav} aria-label="Main navigation">
    {rotas.map(({href,prefixo,titulo,icon})=>{
      const ativa=pathname===href||(prefixo!=="/"&&(pathname===prefixo||pathname.startsWith(prefixo+"/")));
      return <Link key={href} href={href} aria-current={ativa?pathname===href?"page":"location":undefined}><UiIcon name={icon} size={20}/><span>{titulo}</span></Link>;
    })}
  </nav>;
}
export function NavegacaoPrincipal(){return <LinksPrincipais pathname={usePathname()??""}/>;}
export function NavegacaoPrincipalEstatica(){return <LinksPrincipais pathname=""/>;}
