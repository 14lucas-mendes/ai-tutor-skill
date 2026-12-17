import React from "react";
import type { SceneComponentProps } from "../style";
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

/** A custom scene: the file copied for this scene number, or `Missing` when it is not there. */
const CustomScene: React.FC<SceneComponentProps> = (props) => {
  const Scene = custom[`scene_${String(props.scene.number).padStart(2, "0")}`];
  if (!Scene) return <Missing {...props} />;
  return <Scene scene={props.scene.scene} steps={props.scene.steps} />;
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
