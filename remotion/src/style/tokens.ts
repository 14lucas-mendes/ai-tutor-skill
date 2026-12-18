// The fixed look of every lesson video: the navy "classroom in a PC" (spec of 2026-12-17). Never animate these.
import "@fontsource/geist/400.css";
import "@fontsource/geist/700.css";
import "@fontsource/geist/800.css";
import "@fontsource/geist-mono/400.css";
import "@fontsource/geist-mono/500.css";
import "@fontsource/geist-mono/600.css"; // older scenes, until they are redrawn
import "@fontsource/geist-mono/700.css";

/** Text: Geist. Code, terminal and variable names: Geist Mono. Bundled locally: no network at render time. */
export const FONT_TEXT = "'Geist', ui-sans-serif, sans-serif";
export const FONT_CODE = "'Geist Mono', ui-monospace, monospace";
/** The older single typeface; custom scenes of style 1.x still import it. */
export const FONT = FONT_CODE;

/** Each color has one meaning: purple = where we are, green = right / value delivered, red = error,
 * amber = attention / question / line running, blue = interface / analogy. Flat backgrounds only. */
export const C = {
  bg: "#070B16",
  panel: "#0D1424",
  stage: "#0B1120",
  terminal: "#080D19",
  border: "#1C2741",
  text: "#E6EBF5",
  muted: "#AAB4C8",
  faint: "#8A95AB",
  purple: "#8B5CF6",
  purpleSoft: "#A78BFA",
  green: "#34D399",
  red: "#F87171",
  amber: "#FBBF24",
  blue: "#3B82F6",
  blueSoft: "#60A5FA",
  // syntax
  keyword: "#C792EA",
  func: "#7FB0FF",
  string: "#A6E3A1",
  number: "#FF9E64",
  // older keys, kept for scenes and custom scenes of style 1.x: the nearest meaning color
  panel2: "#0B1120",
  teal: "#60A5FA",
  orange: "#FBBF24",
  yellow: "#FBBF24",
};

export type Tone = "here" | "ok" | "error" | "attention" | "interface";
export const TONE: Record<Tone, string> = {
  here: C.purple,
  ok: C.green,
  error: C.red,
  attention: C.amber,
  interface: C.blue,
};

/** Type sizes in px of 1080p (nothing under 21 px). */
export const TYPE = {
  headline: { size: 44, weight: 800 },
  header: { size: 30, weight: 700 },
  band: { size: 32, weight: 400, mark: 700 },
  code: { size: 30, line: 48 },
  item: { size: 24 },
  terminal: { size: 22 },
  label: { size: 21, weight: 700 },
};
/** Width of one Geist Mono character, in em: text can be measured without the browser. */
export const MONO_CHAR = 0.6;

export const RADIUS = { panel: 22, card: 16, tag: 10 };

export const FPS = 30;
export const WIDTH = 1920;
export const HEIGHT = 1080;
/** Everything is laid out at 1280x720 and scaled 1.5x, like SCALE in the Pillow renderer. */
export const LAYOUT_W = 1280;
export const LAYOUT_H = 720;
export const SCALE = 1.5;

export const GRID = 48;
/** The scene change: a fade of this many frames, nothing else (FADE_FRAMES in motion.ts). */
export const TRANSITION_FRAMES = 12;
/** An element slides at most this far while it enters, then stays still. */
export const MAX_SLIDE = 24;
/** What moves in a step is done by this share of the speech (DEADLINE_SHARE in ide_scene.py). */
export const DEADLINE_SHARE = 0.75;
