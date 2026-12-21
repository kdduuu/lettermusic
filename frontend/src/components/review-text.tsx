"use client";

import { UiIcon } from "./ui-icon";
import { useEffect, useId, useRef, useState } from "react";

export function ReviewText({ text, className, lines = 5 }: {
  text: string;
  className?: string;
  lines?: 3 | 4 | 5 | 6;
}) {
  const [expanded, setExpanded] = useState(false);
  const [overflow, setOverflow] = useState(false);
  const ref = useRef<HTMLParagraphElement>(null);
  const id = useId();

  useEffect(() => {
    const element = ref.current;
    if (!element || expanded) return;
    const measure = () => setOverflow(element.scrollHeight > element.clientHeight + 1);
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    const frame = requestAnimationFrame(measure);
    return () => { observer.disconnect(); cancelAnimationFrame(frame); };
  }, [text, expanded, lines]);

  return <div className="lm-review-text">
    <p id={id} ref={ref} className={className} data-lines={lines} data-expanded={expanded}>{text}</p>
    {(overflow || expanded) && <button type="button" aria-controls={id} aria-expanded={expanded}
      onClick={() => setExpanded(value => !value)} className="lm-review-toggle">
      {expanded ? "Show less" : "Read more"} <UiIcon name={expanded ? "arrow-up" : "arrow-down"} inline/>
    </button>}
  </div>;
}
