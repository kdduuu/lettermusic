import styles from "./site-intro.module.css";

/**
 * The root layout persists during navigation. CSS runs on a new document
 * (including a refresh), without waiting for hydration, storage or the API.
 * The overlay becomes invisible and never intercepts input.
 */
export function SiteIntro() {
  return <div aria-hidden="true" className={styles.intro}>
    <div className={styles.brand}>
      <span className={styles.disc}><i/><i/><i/></span>
      <span className={styles.wordmark}>letter<br/>music<span>.</span></span>
    </div>
  </div>;
}
