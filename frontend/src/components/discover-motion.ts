"use client";

import { useEffect, useState, useSyncExternalStore, type RefObject } from "react";

const REDUCED_MOTION = "(prefers-reduced-motion: reduce)";

function subscribeMotionPreference(notify: () => void) {
  const media = window.matchMedia(REDUCED_MOTION);
  media.addEventListener("change", notify);
  return () => media.removeEventListener("change", notify);
}

function readMotionPreference() {
  return window.matchMedia(REDUCED_MOTION).matches;
}

/** Reduced motion starts paused; the listener can explicitly resume rotation. */
export function useRotationPause() {
  const reduced = useSyncExternalStore(subscribeMotionPreference, readMotionPreference, () => false);
  const [override, setOverride] = useState<boolean | null>(null);
  const paused = override ?? reduced;
  const toggle = () => setOverride(previous => !(previous ?? reduced));
  return { paused, toggle };
}

/**
 * Each section advances on its own clock. Keyboard focus, active pointer
 * interaction and off-screen/hidden sections suspend the clock. A stationary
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
        quietUntil = performance.now() + 2200;
      }
    };
    element.addEventListener("pointermove", postpone, { passive: true });
    element.addEventListener("pointerdown", postpone, { passive: true });
    element.addEventListener("wheel", postpone, { passive: true });
    element.addEventListener("click", resetClock);
    document.addEventListener("visibilitychange", resetClock);

    const timer = window.setInterval(() => {
      const now = performance.now();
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
