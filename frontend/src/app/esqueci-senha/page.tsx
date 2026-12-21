import { AuthShell } from "@/components/auth-shell";
import { FormularioEsqueci } from "@/components/formularios-recuperacao";
import styles from "../autenticacao.module.css";

export default function EsqueciSenhaPage() {
  return (
    <AuthShell>
      <h1>Reset password</h1>
      <p className={styles.introducao}>
        Enter your email address to receive a reset link.
      </p>
      <FormularioEsqueci />
    </AuthShell>
  );
}

