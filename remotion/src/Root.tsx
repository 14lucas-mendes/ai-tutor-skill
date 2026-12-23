import React from "react";
import { Composition } from "remotion";
import { Lesson } from "./Lesson";
import { FPS, HEIGHT, WIDTH, type LessonProps } from "./style";

// Shown only in the Remotion studio; a real render always passes --props from Python.
const PREVIEW: LessonProps = {
  fps: FPS,
  width: WIDTH,
  height: HEIGHT,
  duration_frames: 90,
  audio: "",
  theme: "programacao",
  language: "pt",
  title: "Prévia",
  ideas: [],
  path: [],
  style_version: "2.0.0",
  scenes: [],
};

export const Root: React.FC = () => (
  <Composition
    id="Lesson"
    component={Lesson}
    durationInFrames={PREVIEW.duration_frames}
    fps={FPS}
    width={WIDTH}
    height={HEIGHT}
    defaultProps={PREVIEW}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.max(1, props.duration_frames) })}
  />
);
