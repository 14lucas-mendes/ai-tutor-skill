// The props Python writes (scripts/remotion_render.py, build_props). Times are seconds.
import type { Effect, Link, Piece } from "../explainer/film";

export type Fields = Record<string, unknown>;

/** A piece of a code line and what it is (scripts/code_colors.py). */
export type Token = [kind: string, text: string];

export type IdeShot = { t: number; screen: Fields };

export type TimedStep = {
  id: string;
  say: string;
  start: number;
  speech: number;
  end: number;
  /** The script step; every object with `at` also has `at_s`, seconds into the step. */
  step: Fields;
  shots?: IdeShot[];
};

export type TimedScene = {
  number: number;
  type: string;
  /** The script scene without its steps. */
  scene: Fields;
  start: number;
  end: number;
  steps: TimedStep[];
};

/** A scene as its component sees it: step times count from the scene start. */
export type LocalScene = TimedScene;

export type LessonProps = {
  fps: number;
  width: number;
  height: number;
  duration_frames: number;
  audio: string;
  theme: string;
  /** The language of the fixed texts (a key of labels.json). */
  language: string;
  title: string;
  /** The lesson's ideas (chalkboard list) and the header path; empty when the script has none. */
  ideas: string[];
  path: string[];
  style_version: string;
  scenes: TimedScene[];
  /** Only in the explainer template (scripts/story.py). */
  template?: "explainer";
  music?: boolean;
  pieces?: Piece[];
  links?: Link[];
  effects?: Effect[];
  /** When everything stops floating, because there is code to read. */
  still?: number[][];
};

export type Theme = { id: string; accent: string };

/** A rectangle in px of 1080p. */
export type Box = { x: number; y: number; w: number; h: number };

/** `stage` is the scene's drawing area; its coordinates start at 0,0 (the stage's own top left). */
export type SceneComponentProps = { scene: LocalScene; theme: Theme; lessonTitle: string; stage: Box };

/** Text from the script, or a fallback when the field is missing. */
export const text = (value: unknown, fallback = ""): string => (typeof value === "string" ? value : fallback);
