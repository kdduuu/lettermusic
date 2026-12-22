import styles from "./site-intro.module.css";

/**
 * The root layout persists during navigation. CSS runs on a new document
 * (including a refresh), without waiting for hydration, storage or the API.
 * Discover's clocks wait until this overlay has finished its entrance.
 */
export function SiteIntro() {
  return <div data-site-intro aria-hidden="true" className={styles.intro}>
    <div className={styles.brand}>
      <span className={styles.disc}><i/><i/><i/></span>
      <span className={`${styles.wordmark} notranslate`} translate="no">
        <span className={styles.wordline}>letter</span>
        <span className={styles.wordline}>music<span className={styles.period}>.</span></span>
      </span>
    </div>
  </div>;
}
