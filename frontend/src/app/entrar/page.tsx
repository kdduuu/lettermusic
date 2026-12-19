import { FormularioLogin } from "@/components/formularios-acesso";
import styles from "../autenticacao.module.css";

export default function EntrarPage() {
  return (
    <main className={styles.authShell}>
      <div className={styles.authArtwork}>
        <span aria-hidden="true" className={styles.recordArt}><i/></span>
        <p>Make music<br/>yours<span>.</span></p>
        <small>Log albums, discover music and share your favorites.</small>
      </div>
      <div className={styles.container}>
      <h1>Sign in</h1>
      
      <FormularioLogin />
      </div>
    </main>
  );
}
