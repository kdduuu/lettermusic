export function MemberAvatar({ name, className }: {
  name: string;
  username: string;
  className?: string;
}) {
  return <span aria-hidden="true" className={["lm-member-avatar", className].filter(Boolean).join(" ")}
    data-avatar="graphite">
    {Array.from(name.trim())[0]?.toLocaleUpperCase("en-US") || "?"}
  </span>;
}
