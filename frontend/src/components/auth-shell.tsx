import { UiIcon } from "./ui-icon";
import Link from "next/link";
import { VinylDisc } from "./vinyl-disc";
import type { ReactNode } from "react";
import styles from "@/app/autenticacao.module.css";

export function AuthShell({ children }: { children: ReactNode }) {
  return <main className={styles.authShell}>
    <Link href="/" className={styles.homeLink}><UiIcon name="arrow-left" inline/> Discover</Link>
    <div className={styles.authArtwork} aria-hidden="true">
      <div className={styles.printLines}><VinylDisc className={styles.authRecord}/></div>
      <div className={`${styles.wordmark} notranslate`} translate="no">letter<br/>music<span>.</span></div>
    </div>
    <div className={styles.container}>{children}</div>
  </main>;
}
