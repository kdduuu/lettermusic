import { visualSeed } from "@/lib/visual-identity";

export function MemberAvatar({ name, username, className }: {
  name: string;
  username: string;
  className?: string;
}) {
  return <span aria-hidden="true" className={["lm-member-avatar", className].filter(Boolean).join(" ")}
    data-tone={visualSeed(username.toLowerCase()) % 6}>
    {Array.from(name.trim())[0]?.toLocaleUpperCase("en-US") || "♪"}
  </span>;
}
