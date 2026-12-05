// The props Python writes (scripts/remotion_render.py, build_props). Times are seconds.

export type Fields = Record<string, unknown>;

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
  title: string;
  style_version: string;
  scenes: TimedScene[];
};

export type Theme = { id: string; label: string; accent: string };

export type SceneComponentProps = { scene: LocalScene; theme: Theme; lessonTitle: string };

/** Text from the script, or a fallback when the field is missing. */
export const text = (value: unknown, fallback = ""): string => (typeof value === "string" ? value : fallback);
