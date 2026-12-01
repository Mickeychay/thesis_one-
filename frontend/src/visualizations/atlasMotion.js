/**
 * Motion presets for the Evidence Atlas. All timing collapses to instant
 * renders when the user prefers reduced motion — values stay readable and no
 * transition may block access to a recorded number.
 */
import { useEffect, useRef, useState } from 'react';
import { animate, useReducedMotion } from 'framer-motion';

export function useAtlasMotion() {
  const reduced = useReducedMotion();
  return { reduced: Boolean(reduced) };
}

export const atlasViewTransition = {
  initial: { opacity: 0, y: 10, filter: 'blur(3px)' },
  animate: { opacity: 1, y: 0, filter: 'blur(0px)' },
  exit: { opacity: 0, y: -8, filter: 'blur(3px)' },
  transition: { duration: 0.26, ease: 'easeOut' },
};

export const atlasReducedViewTransition = {
  initial: false,
  animate: { opacity: 1, y: 0, filter: 'none' },
  exit: { opacity: 1, y: 0, filter: 'none' },
  transition: { duration: 0 },
};

export const atlasReveal = (delay = 0) => ({
  initial: { opacity: 0, y: 14 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.45, delay, ease: 'easeOut' },
});

/**
 * Animated counter for a finite, recorded value. Tweens smoothly from the
 * previously displayed number (starting at 0 on first mount), guards against
 * null transitions, and snaps immediately when reduced motion is active.
 */
export function useCountUp(target, { digits = 0, duration = 700, reduced = false } = {}) {
  const usable = Number.isFinite(target);
  const previousRef = useRef(usable && !reduced ? 0 : null);
  const [shown, setShown] = useState(() => (usable && !reduced ? 0 : target));

  useEffect(() => {
    if (!usable) {
      previousRef.current = null;
      return undefined;
    }
    if (reduced) {
      previousRef.current = target;
      return undefined;
    }
    const startValue = Number.isFinite(previousRef.current) ? previousRef.current : 0;
    const controls = animate(startValue, target, {
      duration: duration / 1000,
      ease: [0.22, 1, 0.36, 1],
      onUpdate: (value) => {
        previousRef.current = value;
        setShown(value);
      },
      onComplete: () => {
        previousRef.current = target;
        setShown(target);
      },
    });
    return () => controls.stop();
  }, [target, duration, reduced, usable]);

  if (!usable) return null;
  if (reduced) return target;
  const activeValue = Number.isFinite(shown) ? shown : target;
  return Number(activeValue.toFixed(digits));
}