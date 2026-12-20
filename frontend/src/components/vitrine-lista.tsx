import { VinylDisc, vinylLabels } from "./vinyl-disc";
import styles from "./vitrine-lista.module.css";

type Props = { listaId: number; titulo: string; compacta?: boolean; ampla?: boolean };

// Fixed selection, stable for each list; it never depends on genre or content.
export function VitrineLista({ listaId, compacta = false, ampla = false }: Props) {
  const label = vinylLabels[((listaId % vinylLabels.length) + vinylLabels.length) % vinylLabels.length];
  return <div className={styles.arte} data-size={compacta ? "compact" : ampla ? "full" : "sleeve"} aria-hidden="true">
    <VinylDisc label={label} className={styles.record}/>
  </div>;
}
