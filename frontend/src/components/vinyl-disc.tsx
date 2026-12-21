import styles from "./vinyl-disc.module.css";

export const vinylLabels = ["orange", "red", "lavender", "cream", "olive", "graphite", "gold"] as const;
export type VinylLabel = typeof vinylLabels[number];

export function VinylDisc({ label = "orange", className, variant = "list" }: { label?: VinylLabel; className?: string; variant?: "list" | "album" }) {
  return <span aria-hidden="true" className={[styles.disc, className].filter(Boolean).join(" ")} data-label={label} data-variant={variant}>
    <span className={styles.label}><i/></span>
  </span>;
}
