import React from "react";
import { C, FONT, Panel, Title, text, type SceneComponentProps } from "../style";

/** Drawn for a scene type that has no component yet, so the gap shows instead of breaking the render. */
export const Missing: React.FC<SceneComponentProps> = ({ scene }) => (
  <>
    <Title text={text(scene.scene.title)} at={0.1} />
    <Panel x={240} y={250} w={800} h={180} title={`scene ${scene.number}`} at={0.2} accent={C.red}>
      <div style={{ padding: 28, fontFamily: FONT, fontSize: 22, color: C.red }}>scene type {scene.type} not drawn yet</div>
    </Panel>
  </>
);
