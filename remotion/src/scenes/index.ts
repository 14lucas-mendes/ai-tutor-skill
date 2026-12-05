import type React from "react";
import type { SceneComponentProps } from "../style";
import { CodeScene } from "./CodeScene";
import { CompareScene } from "./CompareScene";
import { FlowScene } from "./FlowScene";
import { IdeScene } from "./IdeScene";
import { ListScene, QuestionsScene } from "./ListScene";
import { Missing } from "./Missing";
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
};

export { Missing };
