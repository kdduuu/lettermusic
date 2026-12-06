// Cliente HTTP exclusivamente do servidor Next.js.
import { headers } from "next/headers";

export function enderecoBackend(): string {
  const endereco = (process.env.BACKEND_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");
  if (process.env.VERCEL === "1" && !endereco.startsWith("https://")) {
    throw new Error("Backend HTTPS obrigatorio na Vercel.");
  }
  return endereco;
}

export async function requisitarBackend(
  caminho: string,
  opcoes: RequestInit = {},
): Promise<Response> {
  if (!caminho.startsWith("/") || caminho.startsWith("//") || caminho.includes("\\")) {
    throw new Error("Caminho interno invalido.");
  }
  const cabecalhos = new Headers(opcoes.headers);
  if (opcoes.body && !cabecalhos.has("Content-Type")) {
    cabecalhos.set("Content-Type", "application/json");
  }

  // Nunca repassar cabecalhos de identidade interna vindos do navegador.
  cabecalhos.delete("X-Lettermusic-Service");
  cabecalhos.delete("X-Lettermusic-Client-IP");
  if (process.env.VERCEL === "1") {
    const segredo = process.env.BACKEND_SHARED_SECRET ?? "";
    if (!/^[0-9a-f]{64}$/.test(segredo)) throw new Error("Credencial interna ausente.");
    cabecalhos.set("X-Lettermusic-Service", segredo);
    const metodo = (opcoes.method ?? "GET").toUpperCase();
    // Apenas operacoes de escrita exigem IP nesta etapa. Leituras podem
    // ocorrer em renderizacao estatica, sem contexto de requisicao.
    if (metodo !== "GET" && metodo !== "HEAD") {
      const ip = (await headers()).get("x-vercel-forwarded-for");
      if (!ip || ip.includes(",")) throw new Error("Origem indisponivel.");
      cabecalhos.set("X-Lettermusic-Client-IP", ip);
    }
  }

  return fetch(`${enderecoBackend()}${caminho}`, {
    ...opcoes,
    headers: cabecalhos,
    cache: "no-store",
    redirect: "error",
    signal: opcoes.signal ?? AbortSignal.timeout(20_000),
  });
}
