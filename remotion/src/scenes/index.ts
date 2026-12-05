import type React from "react";
import type { SceneComponentProps } from "../style";
import { Missing } from "./Missing";
import { QuestionsScene } from "./QuestionsScene";
import { TitleScene } from "./TitleScene";

/** Scene type → component. A type missing here is drawn by `Missing`. */
export const SCENES: Record<string, React.FC<SceneComponentProps>> = {
  title: TitleScene,
  questions: QuestionsScene,
};

export { Missing };
