// The fixed boxes of the frame, in px of 1080p (spec of 2026-12-17, section 5): 40 px side margins,
// 24 px between columns, 28 px between bands. They never move nor change size.
import type { Box, TimedScene } from "../style";

export const HEADER: Box = { x: 0, y: 0, w: 1920, h: 88 };
export const CHALKBOARD: Box = { x: 40, y: 116, w: 440, h: 808 };
export const STAGE_WIDE: Box = { x: 504, y: 116, w: 1376, h: 808 };
export const STAGE_TOOLS: Box = { x: 504, y: 116, w: 1012, h: 808 };
export const TOOLS: Box = { x: 1540, y: 116, w: 340, h: 808 };
export const BAND: Box = { x: 40, y: 952, w: 1840, h: 100 };

const TOOL_FIELDS = ["vars", "stack", "exception"];

/** A code scene shows the tools panel when any of its steps has vars, stack or exception (has_tools in Python). */
export const hasTools = (scene: TimedScene): boolean =>
  (scene.type === "code" || scene.type === "ide") &&
  scene.steps.some((step) => TOOL_FIELDS.some((field) => field in step.step));

export const stageFor = (scene: TimedScene): Box => (hasTools(scene) ? STAGE_TOOLS : STAGE_WIDE);

/** Index of the scene playing at `seconds` (lesson time). */
export const sceneAt = (scenes: TimedScene[], seconds: number): number => {
  let current = 0;
  scenes.forEach((scene, index) => {
    if (scene.start <= seconds + 1e-6) current = index;
  });
  return current;
};
