import { visualSeed } from "@/lib/visual-identity";
import styles from "./vitrine-lista.module.css";

type Props = { listaId: number; titulo: string; compacta?: boolean; ampla?: boolean };

// Original, deterministic sleeves: independent of album order and pagination.
export function VitrineLista({ listaId, titulo, compacta = false, ampla = false }: Props) {
  const seed = visualSeed(String(listaId));
  return (
    <div className={styles.arte} data-size={compacta ? "compact" : ampla ? "full" : "sleeve"}
      data-color={seed % 8} data-pattern={Math.floor(seed / 8) % 8} aria-hidden="true">
      <div className={styles.print}>
        <div className={styles.pattern}><i/><i/><i/><i/></div>
        {!compacta ? <span className={styles.title}>{titulo}</span> : null}
      </div>
    </div>
  );
}
