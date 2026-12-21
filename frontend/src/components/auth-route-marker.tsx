"use client";

import { usePathname } from "next/navigation";

const AUTH_ROUTES = new Set([
  "/entrar",
  "/cadastro",
  "/esqueci-senha",
  "/redefinir-senha",
  "/confirmar-email",
  "/reenviar-confirmacao",
]);

// The root layout stays mounted across navigations. Cached pages can remain
// hidden in the DOM, so only the current pathname may control shell visibility.
export function AuthRouteMarker() {
  const pathname = usePathname();
  return pathname && AUTH_ROUTES.has(pathname)
    ? <span hidden data-auth-route="true" />
    : null;
}
