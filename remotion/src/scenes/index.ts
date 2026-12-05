import type React from "react";
import type { SceneComponentProps } from "../style";
import { BoardScene } from "./BoardScene";
import { CodeScene } from "./CodeScene";
import { CompareScene } from "./CompareScene";
import { DataScene } from "./DataScene";
import { FlowScene } from "./FlowScene";
import { IdeScene } from "./IdeScene";
import { ListScene, QuestionsScene } from "./ListScene";
import { Missing } from "./Missing";
import { TerminalScene } from "./TerminalScene";
import { TitleScene } from "./TitleScene";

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
};

export { Missing };
