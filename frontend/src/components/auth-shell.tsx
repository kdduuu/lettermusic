import Link from "next/link";
import type { ReactNode } from "react";
import styles from "@/app/autenticacao.module.css";

export function AuthShell({ children }: { children: ReactNode }) {
  return <main className={styles.authShell} data-auth-shell>
    <Link href="/" className={styles.homeLink}>← Discover</Link>
    <div className={styles.authArtwork} aria-hidden="true">
      <div className={styles.printLines}><i/><i/></div>
      <div className={styles.wordmark}>letter<br/>music<span>.</span></div>
    </div>
    <div className={styles.container}>{children}</div>
  </main>;
}
