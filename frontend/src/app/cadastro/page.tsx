import { AuthShell } from "@/components/auth-shell";
import { FormularioCadastro } from "@/components/formularios-acesso";

export default function CadastroPage() {
  return (
    <AuthShell>
      <h1>Sign up</h1>
      
      <FormularioCadastro />
    </AuthShell>
  );
}
