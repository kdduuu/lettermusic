"use client";
import { UiIcon } from "@/components/ui-icon";
import { TentarNovamente } from "@/components/tentar-novamente";
import Link from "next/link";
export default function ErrorPage() {
  return <main style={{maxWidth:680,margin:"64px auto",padding:"0 20px"}}>
    <div className="lm-status" role="alert">
      <span className="lm-status-icon" aria-hidden="true"><UiIcon name="refresh-ccw" inline/></span>
      <h1 style={{fontSize:40}}>Something went wrong.</h1>
      <p>We couldn’t load this page. Try again or return to Discover.</p>
      <TentarNovamente/><Link href="/">Discover</Link>
    </div>
  </main>;
}
