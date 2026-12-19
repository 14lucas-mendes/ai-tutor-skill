// The three movements of a lesson (spec of 2026-12-17, "Movimento: três tokens"). Scenes never call
// spring() or interpolate() to move something: they use these. Each one arrives and stops, never overshoots.
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

/** Exit: the scene change, a fade of the stage content only (the frame never fades). */
export const FADE_FRAMES = 12;

const useSpringAt = (seconds: number, config: { damping: number; mass: number; stiffness?: number }): number => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (!Number.isFinite(seconds)) return 0;
  return spring({ frame: frame - Math.round(seconds * fps), fps, config: { ...config, overshootClamping: true } });
};

/** Entrance: 0 to 1 from `seconds` (scene time), a soft spring; pair it with a slide of up to MAX_SLIDE px. */
export const useEnterMotion = (seconds: number): number => useSpringAt(seconds, { damping: 18, mass: 0.7 });

/** Emphasis: the running line, an annotation being drawn, the active chalkboard item. Firmer and shorter. */
export const useEmphasis = (seconds: number): number =>
  useSpringAt(seconds, { damping: 24, stiffness: 180, mass: 0.5 });

/** Exit token, seen from the scene that arrives: 0 to 1 over FADE_FRAMES from `seconds` (lesson or scene time). */
export const useFadeIn = (seconds: number): number => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return interpolate(frame - Math.round(seconds * fps), [0, FADE_FRAMES], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};
