"use client";
import { useState } from "react";
import controles from "./controles.module.css";

export function TentarNovamente() {
  const [pendente, setPendente] = useState(false);
  return <button type="button" className={controles.retry} disabled={pendente}
    onClick={() => { setPendente(true); window.location.reload(); }}>
    {pendente ? "Retrying…" : "Try again"}
  </button>;
}
