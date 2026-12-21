import { LoadingState } from "@/components/estados-visuais";
export default function Loading() {
  return <main style={{maxWidth:"var(--lm-content)",margin:"0 auto",padding:"32px var(--lm-gutter)"}}><LoadingState label="Loading page…" kind="hero" count={3}/></main>;
}
