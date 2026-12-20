import styles from "./vitrine-lista.module.css";

type Props = { listaId: number; titulo: string; compacta?: boolean; ampla?: boolean };

// Eight fixed graphic sleeves, reused as-is. No interpretation of list contents.
const sleeves = ["eclipse", "stairs", "spindle", "arch", "fold", "pendulum", "aperture", "ripple"] as const;

export function VitrineLista({ listaId, compacta = false, ampla = false }: Props) {
  const sleeve = sleeves[((listaId % sleeves.length) + sleeves.length) % sleeves.length];
  return (
    <div className={styles.arte} data-size={compacta ? "compact" : ampla ? "full" : "sleeve"} data-sleeve={sleeve} aria-hidden="true">
      <div className={styles.print}><i/><i/><i/><i/></div>
    </div>
  );
}
