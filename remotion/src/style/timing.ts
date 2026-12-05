import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { TimedStep } from "./types";

/** Seconds since the scene started (inside its Sequence). */
export const useSceneTime = (): number => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return frame / fps;
};

/** 0 to 1 with a soft spring (no overshoot) starting at `seconds` into the scene; then it stays at 1. */
export const useEnter = (seconds: number): number => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - Math.round(seconds * fps), fps, config: { damping: 18, mass: 0.7 } });
};

/** Linear 0 to 1 between two scene seconds, clamped. */
export const useProgress = (from: number, to: number): number => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (to <= from) return frame >= Math.round(from * fps) ? 1 : 0;
  return interpolate(frame, [from * fps, to * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};

/** Index of the step being spoken at `seconds` (scene time). */
export const stepAt = (steps: TimedStep[], seconds: number): number => {
  let current = 0;
  steps.forEach((step, index) => {
    if (step.start <= seconds + 1e-6) current = index;
  });
  return current;
};

/** Scene second when an element of a step appears: the step start plus its `at_s`, if any. */
export const cueTime = (step: TimedStep, item?: unknown): number => {
  const at = item && typeof item === "object" ? (item as { at_s?: unknown }).at_s : undefined;
  return step.start + (typeof at === "number" ? at : 0);
};

/** The part of `value` already typed at progress `p` (0 to 1). */
export const typed = (value: string, p: number): string => value.slice(0, Math.round(value.length * p));

/**
 * Scene seconds of a step's items, in order: each at its cue (`at_s`), else `gap` s after the item
 * before it (the first one 0.3 s into the step). So an item never jumps ahead of the one listed before it.
 */
export const itemTimes = (step: TimedStep, items: unknown[], gap: number): number[] => {
  let previous = step.start + 0.3 - gap;
  return items.map((item) => {
    const at = item && typeof item === "object" ? (item as { at_s?: unknown }).at_s : undefined;
    previous = typeof at === "number" ? step.start + at : previous + gap;
    return previous;
  });
};
