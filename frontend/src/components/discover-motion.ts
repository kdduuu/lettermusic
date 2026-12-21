"use client";

import { useEffect, useState, type RefObject } from "react";

/** Rotation plays on arrival; only the section's pause control stops it.
 * Reduced motion is still respected by the individual visual transitions.
 */
export function useRotationPause() {
  const [paused, setPaused] = useState(false);
  const toggle = () => setPaused(previous => !previous);
  return { paused, toggle };
}

/**
 * Each section advances on its own clock. Keyboard focus, active pointer
 * interaction, the site opening and off-screen/hidden sections suspend the clock. A stationary
 * cursor never prevents rotation indefinitely.
 */
export function useDiscoverMotion<T extends HTMLElement>(
  ref: RefObject<T | null>, enabled: boolean, interval: number, advance: () => void,
) {
  useEffect(() => {
    const element = ref.current;
    if (!enabled || !element) return;

    let visible = true;
    const initialRect = element.getBoundingClientRect();
    visible = initialRect.bottom > 0 && initialRect.top < window.innerHeight;
    let nextAt = performance.now() + interval;
    let quietUntil = 0;

    const resetClock = () => { nextAt = performance.now() + interval; };
    const intro = document.querySelector<HTMLElement>("[data-site-intro]");
    let introducing = !!intro && window.getComputedStyle(intro).visibility !== "hidden";
    const finishIntro = () => {
      introducing = false;
      resetClock();
    };
    const onIntroEnd = (event: AnimationEvent) => {
      // The individual rings and words also emit animationend; only the
      // overlay's own exit completes the opening.
      if (event.target === intro && introducing) finishIntro();
    };
    if (introducing) intro?.addEventListener("animationend", onIntroEnd);
    const observer = "IntersectionObserver" in window
      ? new IntersectionObserver(entries => {
          const nextVisible = entries[0]?.isIntersecting ?? false;
          if (nextVisible !== visible) resetClock();
          visible = nextVisible;
        }, { threshold: 0 })
      : null;
    observer?.observe(element);

    const postpone = (event: Event) => {
      if (event.target instanceof Element && event.target.closest("[data-motion-content]")) {
        quietUntil = performance.now() + 1400;
      }
    };
    element.addEventListener("pointermove", postpone, { passive: true });
    element.addEventListener("pointerdown", postpone, { passive: true });
    element.addEventListener("wheel", postpone, { passive: true });
    element.addEventListener("click", resetClock);
    document.addEventListener("visibilitychange", resetClock);

    const timer = window.setInterval(() => {
      const now = performance.now();
      if (introducing) {
        // Handles a completed entrance even if its event was missed (for
        // example if the section hydrated during the fade-out).
        if (!intro?.isConnected || window.getComputedStyle(intro).visibility === "hidden") finishIntro();
        else return;
      }
      if (document.hidden || !visible) {
        nextAt = now + interval;
        return;
      }
      const focus = document.activeElement;
      if (focus && element.contains(focus) && focus.matches(":focus-visible") && focus.closest("[data-motion-content]")) {
        nextAt = now + interval;
        return;
      }
      if (now < nextAt || now < quietUntil) return;
      advance();
      nextAt = now + interval;
    }, 250);

    return () => {
      intro?.removeEventListener("animationend", onIntroEnd);
      observer?.disconnect();
      window.clearInterval(timer);
      element.removeEventListener("pointermove", postpone);
      element.removeEventListener("pointerdown", postpone);
      element.removeEventListener("wheel", postpone);
      element.removeEventListener("click", resetClock);
      document.removeEventListener("visibilitychange", resetClock);
    };
  }, [ref, enabled, interval, advance]);
}
