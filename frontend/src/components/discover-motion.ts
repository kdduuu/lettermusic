"use client";

import { useEffect, type RefObject } from "react";

/**
 * Keep each section independent. Stop changing when reading, on hidden tabs,
 * when off screen, or if the user has disabled motion. Controls are not
 * considered content, so pressing Resume can actually restart the timer.
 */
export function useDiscoverMotion<T extends HTMLElement>(
  ref: RefObject<T | null>, enabled: boolean, interval: number, advance: () => void,
) {
  useEffect(() => {
    const element = ref.current;
    if (!enabled || !element) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    const mouse = window.matchMedia("(hover: hover)");
    let visible = !("IntersectionObserver" in window);
    const observer = "IntersectionObserver" in window
      ? new IntersectionObserver(entries => { visible = entries[0]?.isIntersecting ?? false; }, { threshold: 0.15 })
      : null;
    observer?.observe(element);
    const timer = window.setInterval(() => {
      if (document.hidden || !visible || reduced.matches) return;
      const interaction = Array.from(element.querySelectorAll<HTMLElement>("[data-motion-content]"))
        .some(content => content.contains(document.activeElement) || (mouse.matches && content.matches(":hover")));
      if (!interaction) advance();
    }, interval);
    return () => { observer?.disconnect(); window.clearInterval(timer); };
  }, [ref, enabled, interval, advance]);
}
