import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { text, themeFor, useEmphasis, useFadeIn, type LessonProps } from "../style";
import { Band, type Key } from "./Band";
import { Chalkboard, ideaStates, type Board } from "./Chalkboard";
import { sceneAt } from "./geometry";
import { Header } from "./Header";

export * from "./geometry";

/**
 * The fixed computer frame: header, chalkboard and bottom band. Drawn once, outside the scene Sequences,
 * so it never fades; only what belongs to the current scene inside it fades in with the scene. A scene
 * without a key sentence has no band: the scene title is already on the chalkboard.
 */
export const Frame: React.FC<{ props: LessonProps }> = ({ props }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const index = sceneAt(props.scenes, frame / fps);
  const scene = props.scenes[index] ?? { number: 1, type: "title", scene: {}, start: 0, end: 0, steps: [] };
  const opacity = useFadeIn(scene.start);
  const states = ideaStates(props.scenes, props.ideas.length);
  const p = useEmphasis(scene.start);
  const title = text(scene.scene.title);
  const board = (scene.scene.chalkboard ?? {}) as Board;
  const key = scene.scene.key as Key | undefined;
  // The opening already has the title on the stage; the ideas are what the chalkboard adds.
  const headline = board.headline ?? (scene.type === "title" && props.ideas.length ? "" : title);
  const path = props.path.length ? props.path : [themeFor(props.theme).label];
  return (
    <>
      <Header title={props.title} path={path} current={index} total={props.scenes.length} />
      <Chalkboard board={board} headline={headline} ideas={props.ideas} state={states[index]}
        before={states[Math.max(0, index - 1)]} p={index === 0 ? 1 : p} opacity={opacity} />
      {key ? <Band keyText={key} opacity={opacity} /> : null}
    </>
  );
};
