"use client";
import Image from "next/image";
import { useState } from "react";

type CapaAlbumProps = {
  url: string | null; titulo: string; className: string;
  sizes?: string; priority?: boolean; onImageReady?: (image: HTMLImageElement) => void;
};
type ModoCapa = "otimizada" | "direta" | "indisponivel";

export function CapaAlbum(props: CapaAlbumProps) {
  return <ImagemCapa key={props.url ?? "sem-capa"} {...props}/>;
}
function ImagemCapa({url,titulo,className,sizes="(max-width: 700px) 46vw, 220px",priority=false,onImageReady}: CapaAlbumProps) {
  const [modo,setModo] = useState<ModoCapa>("otimizada");
  const [carregada,setCarregada] = useState(false);
  const indisponivel = !url || modo === "indisponivel";
  const edition = [...titulo].reduce((a,c)=>(a*31+c.charCodeAt(0))%4,0);
  return <div className={className+" lm-cover"} data-edition={edition} data-cover={indisponivel?"missing":carregada?"ready":"loading"}
    role={indisponivel?"img":undefined} aria-label={indisponivel?`Cover unavailable: ${titulo}`:undefined}>
    {indisponivel ? <span className="lm-cover-mark" aria-hidden="true">♪</span> :
      <Image key={modo} src={url} alt={`Cover of ${titulo}`} fill sizes={sizes}
        loading={priority?"eager":"lazy"} fetchPriority={priority?"high":undefined}
        unoptimized={modo === "direta"}
        onLoad={event=>{setCarregada(true);onImageReady?.(event.currentTarget);}}
        onError={()=>{setCarregada(false);setModo(modo==="otimizada"?"direta":"indisponivel");}} />}
  </div>;
}
