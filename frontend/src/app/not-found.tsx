import { EmptyState } from "@/components/estados-visuais";
export default function NotFound() {
  return <main style={{maxWidth:680,margin:"64px auto",padding:"0 20px"}}>
    <EmptyState title="Page not found" message="This page may have moved or is no longer available." href="/" action="Back to Discover"/>
  </main>;
}
