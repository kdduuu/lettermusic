import { UiIcon } from "./ui-icon";
import styles from "./capa-artista.module.css";

export function CapaArtista({ tamanho = "mini" }: {
  nome: string;
  id: string;
  tamanho?: "mini" | "grande";
}) {
  return <div className={styles.capa + " " + styles[tamanho]} aria-hidden="true">
    <span><UiIcon name="users" size={24}/></span>
  </div>;
}
