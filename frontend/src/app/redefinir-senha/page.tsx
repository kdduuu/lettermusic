import { AuthShell } from "@/components/auth-shell";
import { LoadingState } from "@/components/estados-visuais";
import { Suspense } from "react";
import type { Metadata } from "next";
import { FormularioRedefinicao } from "@/components/formularios-recuperacao";

export const metadata: Metadata = {
  title: "Reset password | Lettermusic",
  referrer: "no-referrer",
  robots: { index: false, follow: false },
};

export default function RedefinirSenhaPage() {
  return (
    <AuthShell>
      <h1>New password</h1>
      <Suspense fallback={<LoadingState label="Loading form…" kind="rows" count={1}/>}>
        <FormularioRedefinicao />
      </Suspense>
    </AuthShell>
  );
}

