import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useVideoConfig } from "remotion";
import { Frame, stageFor } from "./frame";
import { Missing, SCENES } from "./scenes";
import { Background, FONT_TEXT, themeFor, useFadeIn, type LessonProps, type LocalScene, type TimedScene } from "./style";

/** Scene and step times relative to the scene start, so every scene counts from 0. */
const localize = (scene: TimedScene): LocalScene => ({
  ...scene,
  steps: scene.steps.map((step) => ({ ...step, start: step.start - scene.start, end: step.end - scene.start })),
});

/** The stage content of one scene: it fades in (the exit token) inside its box; the frame around it does not. */
const Stage: React.FC<{ scene: TimedScene; children: React.ReactNode }> = ({ scene, children }) => {
  const box = stageFor(scene);
  const opacity = useFadeIn(0);
  return (
    <div style={{ position: "absolute", left: box.x, top: box.y, width: box.w, height: box.h, overflow: "hidden", opacity }}>
      {children}
    </div>
  );
};

export const Lesson: React.FC<LessonProps> = (props) => {
  const { fps } = useVideoConfig();
  const theme = themeFor(props.theme);
  const last = props.scenes.length - 1;
  return (
    <AbsoluteFill style={{ fontFamily: FONT_TEXT }}>
      <Background />
      <Frame props={props} />
      {props.scenes.map((scene, index) => {
        const from = Math.round(scene.start * fps);
        const to = index === last ? props.duration_frames : Math.round(props.scenes[index + 1].start * fps);
        const Drawn = SCENES[scene.type] ?? Missing;
        const box = stageFor(scene);
        return (
          <Sequence key={scene.number} from={from} durationInFrames={Math.max(1, to - from)} name={`${scene.number} ${scene.type}`}>
            <Stage scene={scene}>
              <Drawn scene={localize(scene)} theme={theme} lessonTitle={props.title} stage={{ x: 0, y: 0, w: box.w, h: box.h }} />
            </Stage>
          </Sequence>
        );
      })}
      {props.audio ? <Audio src={staticFile(props.audio)} /> : null}
    </AbsoluteFill>
  );
};
