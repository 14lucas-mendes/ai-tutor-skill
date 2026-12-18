import React from "react";
import { LAYOUT_H, LAYOUT_W, type SceneComponentProps } from "../style";
import { custom } from "../custom/registry";
import { BoardScene } from "./BoardScene";
import { ClipScene } from "./ClipScene";
import { CodeScene } from "./CodeScene";
import { CompareScene } from "./CompareScene";
import { DataScene } from "./DataScene";
import { FlowScene } from "./FlowScene";
import { IdeScene } from "./IdeScene";
import { ListScene, QuestionsScene } from "./ListScene";
import { Missing } from "./Missing";
import { TerminalScene } from "./TerminalScene";
import { TitleScene } from "./TitleScene";

/**
 * Transition only: a scene still drawn for the older 1280x720 layout, scaled down to fit the stage
 * and centred in it. Each scene leaves this wrapper once it is redrawn for the stage.
 */
export const LegacyStage: React.FC<{ stage: SceneComponentProps["stage"]; children: React.ReactNode }> = ({ stage, children }) => {
  const scale = Math.min(stage.w / LAYOUT_W, stage.h / LAYOUT_H);
  const left = (stage.w - LAYOUT_W * scale) / 2;
  const top = (stage.h - LAYOUT_H * scale) / 2;
  return (
    <div style={{ position: "absolute", left, top, width: LAYOUT_W, height: LAYOUT_H, transform: `scale(${scale})`, transformOrigin: "0 0" }}>
      {children}
    </div>
  );
};

const legacy = (Scene: React.FC<SceneComponentProps>): React.FC<SceneComponentProps> => (props) => (
  <LegacyStage stage={props.stage}><Scene {...props} /></LegacyStage>
);

/** A custom scene: the file copied for this scene number, or `Missing` when it is not there. */
const CustomScene: React.FC<SceneComponentProps> = (props) => {
  const Scene = custom[`scene_${String(props.scene.number).padStart(2, "0")}`];
  if (!Scene) return <Missing {...props} />;
  return <LegacyStage stage={props.stage}><Scene scene={props.scene.scene} steps={props.scene.steps} /></LegacyStage>;
};

/** Scene type → component. A type missing here is drawn by `Missing`. */
export const SCENES: Record<string, React.FC<SceneComponentProps>> = {
  title: legacy(TitleScene),
  list: legacy(ListScene),
  questions: legacy(QuestionsScene),
  flow: legacy(FlowScene),
  code: legacy(CodeScene),
  compare: legacy(CompareScene),
  ide: legacy(IdeScene),
  data: legacy(DataScene),
  terminal: legacy(TerminalScene),
  board: legacy(BoardScene),
  custom: CustomScene,
  clip: legacy(ClipScene),
};

export { Missing };
