"use client";

import Image from "next/image";
import { useState } from "react";

type CapaAlbumProps = {
  url: string | null;
  titulo: string;
  className: string;
};

type ModoCapa = "otimizada" | "direta" | "indisponivel";

export function CapaAlbum(props: CapaAlbumProps) {
  // Reinicia as tentativas quando a URL da capa muda.
  return <ImagemCapa key={props.url ?? "sem-capa"} {...props} />;
}

function ImagemCapa({ url, titulo, className }: CapaAlbumProps) {
  const [modo, setModo] = useState<ModoCapa>("otimizada");

  if (!url || modo === "indisponivel") {
    return (
      <div className={className} role="img" aria-label={`Cover unavailable: ${titulo}`}>
        ♪
      </div>
    );
  }

  return (
    <div className={className}>
      <Image
        key={modo}
        src={url}
        alt={`Cover of ${titulo}`}
        fill
        sizes="(max-width: 700px) 100vw, 340px"
        unoptimized={modo === "direta"}
        onError={() => setModo(modo === "otimizada" ? "direta" : "indisponivel")}
      />
    </div>
  );
}
