// The contract of a custom scene (scene type "custom" in the script).
//
// A custom scene is one .tsx file next to the script, named by the scene's `component`
// (for example "cenas/molde.tsx"). The file:
//   - does `export default function Scene(props: CustomSceneProps)`;
//   - imports only from "react", "remotion" and "../style" (checked before the render);
//   - draws inside the stage of the frame, from 0,0 to `stage.width` x `stage.height` (px of
//     1080p), and keeps every element still after it enters (use Enter, StageWindow, the motion
//     tokens and the colors from "../style"); the frame around it belongs to the skill.
//   - records the style it was written for in the scene's `style_version`. A scene of style 1.x
//     was drawn for the older 1280x720 layout: it still works, scaled down to fit the stage.
// Times are seconds from the scene start; `useSceneTime()` gives the current one.

/** One step of the scene: what is said and when. Objects with `at` in `step` also have `at_s`. */
export type StepTiming = {
  id: string;
  say: string;
  start: number;
  speech: number;
  end: number;
  step: Record<string, unknown>;
};

/** What a custom scene receives: the script scene (without its steps) and its timed steps. */
export type CustomSceneProps = { scene: Record<string, unknown>; steps: StepTiming[]; stage: { width: number; height: number } };
