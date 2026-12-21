import { UiIcon } from "./ui-icon";
import Link from "next/link";
import { TentarNovamente } from "./tentar-novamente";

export function LoadingState({ label = "Loading…", kind = "grid", count = 5 }: {
  label?: string; kind?: "grid" | "rows" | "hero"; count?: number;
}) {
  return <div className="lm-skeleton" data-kind={kind} role="status" aria-busy="true">
    <span className="lm-skeleton-label">{label}</span>
    <div className="lm-skeleton-grid" aria-hidden="true">
      {Array.from({length: count}, (_, i) => <div key={i} className="lm-skeleton-item">
        <span className="lm-skeleton-piece lm-skeleton-art"/>
        <span className="lm-skeleton-piece lm-skeleton-line"/>
        <span className="lm-skeleton-piece lm-skeleton-line short"/>
      </div>)}
    </div>
  </div>;
}

export function ErrorState({ message, retry = true, compact = false }: {message: string; retry?: boolean; compact?: boolean}) {
  return <div className="lm-status" data-compact={compact} role="alert">
    <span className="lm-status-icon" aria-hidden="true"><UiIcon name="refresh-ccw" inline/></span>
    {!compact && <strong>Couldn’t load this section</strong>}
    <p>{message}</p>
    {retry ? <TentarNovamente/> : null}
  </div>;
}
export function EmptyState({ title, message, href, action }: {
  title: string; message?: string; href?: string; action?: string;
}) {
  return <div className="lm-status">
    <span className="lm-status-icon" aria-hidden="true">◎</span>
    <strong>{title}</strong>
    {message ? <p>{message}</p> : null}
    {href && action ? <Link href={href}>{action} <UiIcon name="arrow-up-right" inline/></Link> : null}
  </div>;
}
