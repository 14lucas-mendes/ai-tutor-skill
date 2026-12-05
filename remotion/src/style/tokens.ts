// The fixed look of every lesson video (approved in the v3 test). Never animate these.
import "@fontsource/geist-mono/400.css";
import "@fontsource/geist-mono/500.css";
import "@fontsource/geist-mono/600.css";
import "@fontsource/geist-mono/700.css";

/** One typeface for everything, SVG text included. Bundled locally: no network at render time. */
export const FONT = "'Geist Mono', ui-monospace, monospace";

export const C = {
  bg: "#17181b",
  text: "#ECEDEF",
  muted: "#8D919B",
  faint: "#5C616B",
  panel: "rgba(30,32,37,0.92)",
  panel2: "#1d1f24",
  border: "rgba(255,255,255,0.09)",
  purple: "#A78BFA",
  blue: "#7AA2F7",
  green: "#9ECE6A",
  red: "#F7768E",
  amber: "#E0AF68",
  teal: "#5EBABE",
  orange: "#FF9E64",
  yellow: "#F2CC8F",
};

export const FPS = 30;
export const WIDTH = 1920;
export const HEIGHT = 1080;
/** Everything is laid out at 1280x720 and scaled 1.5x, like SCALE in the Pillow renderer. */
export const LAYOUT_W = 1280;
export const LAYOUT_H = 720;
export const SCALE = 1.5;

export const GRID = 48;
export const RADIUS = 14;
/** The scene change: a fade of this many frames, nothing else. */
export const TRANSITION_FRAMES = 12;
/** An element slides at most this far while it enters, then stays still. */
export const MAX_SLIDE = 24;
/** What moves in a step is done by this share of the speech (DEADLINE_SHARE in ide_scene.py). */
export const DEADLINE_SHARE = 0.75;
