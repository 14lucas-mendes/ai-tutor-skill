// Movement of the explainer template: everything is a function of the lesson time `t`, so any frame can be
// drawn alone. Pieces travel and change; nothing blinks and nothing keeps moving while there is code to read.

type Ease = (x: number) => number;
export const clamp = (v: number, low = 0, high = 1): number => Math.min(high, Math.max(low, v));
export const inOut: Ease = (x) => (x < 0.5 ? 4 * x ** 3 : 1 - (2 - 2 * x) ** 3 / 2);
export const out: Ease = (x) => 1 - (1 - x) ** 3;
export const linear: Ease = (x) => x;
/** Arrives a little past its size and settles. */
export const pop: Ease = (x) => 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2;

/** 0 before `from`, 1 after `to`, eased between. */
export const ramp = (t: number, from: number, to: number, ease: Ease = inOut): number =>
  ease(clamp((t - from) / Math.max(1e-6, to - from)));
export const mix = (a: number, b: number, p: number): number => a + (b - a) * p;
