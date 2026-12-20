import { AuthShell } from "@/components/auth-shell";
import { LoadingState } from "@/components/estados-visuais";
import { Suspense } from "react";
import type { Metadata } from "next";
import { FormularioConfirmarEmail } from "@/components/formularios-recuperacao";
import styles from "../autenticacao.module.css";

export const metadata: Metadata = {
  title: "Confirm email | Lettermusic",
  referrer: "no-referrer",
  robots: { index: false, follow: false },
};

export default function ConfirmarEmailPage() {
  return (
    <AuthShell>
      <h1>Confirm email</h1>
      <p className={styles.introducao}>
        Confirm your email address.
      </p>
      <Suspense fallback={<LoadingState label="Loading confirmation…" kind="rows" count={1}/>}>
        <FormularioConfirmarEmail />
      </Suspense>
    </AuthShell>
  );
}

