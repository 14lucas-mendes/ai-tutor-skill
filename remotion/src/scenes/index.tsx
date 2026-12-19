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

/** The older 1280x720 layout, scaled down to fit the stage and centred in it (custom scenes of style 1.x). */
const OldLayout: React.FC<{ stage: SceneComponentProps["stage"]; children: React.ReactNode }> = ({ stage, children }) => {
  const scale = Math.min(stage.w / LAYOUT_W, stage.h / LAYOUT_H);
  return (
    <div style={{ position: "absolute", left: (stage.w - LAYOUT_W * scale) / 2, top: (stage.h - LAYOUT_H * scale) / 2, width: LAYOUT_W, height: LAYOUT_H, transform: `scale(${scale})`, transformOrigin: "0 0" }}>
      {children}
    </div>
  );
};

/** A custom scene: the file copied for this scene number, or `Missing` when it is not there. */
const CustomScene: React.FC<SceneComponentProps> = (props) => {
  const Scene = custom[`scene_${String(props.scene.number).padStart(2, "0")}`];
  if (!Scene) return <Missing {...props} />;
  const version = typeof props.scene.scene.style_version === "string" ? props.scene.scene.style_version : "";
  const drawn = <Scene scene={props.scene.scene} steps={props.scene.steps} stage={{ width: props.stage.w, height: props.stage.h }} />;
  return version.startsWith("1.") ? <OldLayout stage={props.stage}>{drawn}</OldLayout> : drawn;
};

/** Scene type → component. A type missing here is drawn by `Missing`. */
export const SCENES: Record<string, React.FC<SceneComponentProps>> = {
  title: TitleScene,
  list: ListScene,
  questions: QuestionsScene,
  flow: FlowScene,
  code: CodeScene,
  compare: CompareScene,
  ide: IdeScene,
  data: DataScene,
  terminal: TerminalScene,
  board: BoardScene,
  custom: CustomScene,
  clip: ClipScene,
};

export { Missing };
