import { CapaAlbum } from "./capa-album";
import { enderecoCapaAlbum } from "@/lib/catalogo";
import styles from "./vitrine-lista.module.css";

type ObraLista = { id_musicbrainz: string | null; titulo: string | null };
type Props = { listaId: number; titulo?: string; compacta?: boolean; albuns?: ObraLista[] };
function ArteDaLista({listaId,titulo,compacta=false,albuns=[],ampla=false}: Props & {ampla?:boolean}) {
  const obras = albuns.filter(o=>o.id_musicbrainz).slice(0,4);
  return <div role="img" aria-label={`Cover for list ${titulo ?? "music"}`}
    data-edition={Math.abs(listaId)%4} className={[styles.arte,ampla?styles.ampla:compacta?styles.compacta:styles.miniatura].join(" ")}>
    {obras.length ? <div className={styles.colagem} data-count={obras.length} aria-hidden="true">
      {obras.map(o=><CapaAlbum key={o.id_musicbrainz} url={enderecoCapaAlbum(o.id_musicbrainz!)} className={styles.capa} titulo={o.titulo??"Album"} sizes="160px"/>)}
    </div> : <div className={styles.grafismo} aria-hidden="true"><span>{compacta? (titulo??"Music").slice(0,1).toUpperCase() : titulo??"Music"}</span></div>}
  </div>;
}
export function VitrineLista(props: Props) {return <ArteDaLista {...props}/>;}
export function ColagemEditorialLista(props: Props) {return <ArteDaLista {...props} ampla/>;}
