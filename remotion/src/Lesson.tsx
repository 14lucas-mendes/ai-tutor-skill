import React from "react";
import { AbsoluteFill, Audio, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Missing, SCENES } from "./scenes";
import {
  Background, Breadcrumb, C, FONT, LAYOUT_H, LAYOUT_W, SCALE, TRANSITION_FRAMES, themeFor,
  type LessonProps, type LocalScene, type TimedScene,
} from "./style";

/** Scene and step times relative to the scene start, so every scene counts from 0. */
const localize = (scene: TimedScene): LocalScene => ({
  ...scene,
  steps: scene.steps.map((step) => ({ ...step, start: step.start - scene.start, end: step.end - scene.start })),
});

/** The only scene change: a fade in of TRANSITION_FRAMES over the fixed background. */
const FadeIn: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [0, TRANSITION_FRAMES], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ opacity }}>{children}</AbsoluteFill>;
};

export const Lesson: React.FC<LessonProps> = (props) => {
  const { fps } = useVideoConfig();
  const theme = themeFor(props.theme);
  const last = props.scenes.length - 1;
  return (
    <AbsoluteFill style={{ background: C.bg, fontFamily: FONT }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: LAYOUT_W, height: LAYOUT_H, transform: `scale(${SCALE})`, transformOrigin: "0 0", overflow: "hidden" }}>
        <Background />
        <Breadcrumb label={theme.label} title={props.title} accent={theme.accent} />
        {props.scenes.map((scene, index) => {
          const from = Math.round(scene.start * fps);
          const to = index === last ? props.duration_frames : Math.round(props.scenes[index + 1].start * fps);
          const Drawn = SCENES[scene.type] ?? Missing;
          return (
            <Sequence key={scene.number} from={from} durationInFrames={Math.max(1, to - from)} name={`${scene.number} ${scene.type}`}>
              <FadeIn>
                <Drawn scene={localize(scene)} theme={theme} lessonTitle={props.title} />
              </FadeIn>
            </Sequence>
          );
        })}
      </div>
      {props.audio ? <Audio src={staticFile(props.audio)} /> : null}
    </AbsoluteFill>
  );
};
