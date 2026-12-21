import { AuthShell } from "@/components/auth-shell";
import { FormularioLogin } from "@/components/formularios-acesso";

export default function EntrarPage() {
  return (
    <AuthShell>
      <h1>Sign in</h1>
      
      <FormularioLogin />
    </AuthShell>
  );
}
