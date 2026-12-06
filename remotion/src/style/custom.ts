// The contract of a custom scene (scene type "custom" in the script).
//
// A custom scene is one .tsx file next to the script, named by the scene's `component`
// (for example "cenas/molde.tsx"). The file:
//   - does `export default function Scene(props: CustomSceneProps)`;
//   - imports only from "react", "remotion" and "../style" (checked before the render);
//   - draws inside the 1280x720 layout, like any catalog scene, and keeps every element
//     still after it enters (use Reveal, useEnter and the tokens from "../style").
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
export type CustomSceneProps = { scene: Record<string, unknown>; steps: StepTiming[] };
