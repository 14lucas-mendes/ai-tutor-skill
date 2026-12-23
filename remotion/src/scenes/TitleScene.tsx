import React from "react";
import { C, Enter, FONT_TEXT, PAD, Rich, StageWindow, text, useLabel, type SceneComponentProps } from "../style";

/** Opening: the lesson title and its sentence on the stage; the chalkboard already lists the ideas. */
export const TitleScene: React.FC<SceneComponentProps> = ({ scene, stage }) => {
  const label = useLabel();
  const title = text(scene.scene.title);
  const subtitle = text(scene.scene.subtitle);
  return (
    <StageWindow stage={stage} title={label("opening")}>
      <div style={{ position: "absolute", left: PAD * 2, right: PAD * 2, top: 0, bottom: 0, display: "flex", flexDirection: "column", justifyContent: "center", gap: 36, fontFamily: FONT_TEXT }}>
        <Enter at={0.3} dy={24} style={{ fontSize: 76, fontWeight: 800, lineHeight: 1.08, letterSpacing: "-0.03em", color: C.text }}>
          <Rich text={title} />
        </Enter>
        <div style={{ width: 120, height: 2, background: C.border }} />
        <Enter at={0.9} style={{ fontSize: 34, lineHeight: 1.4, color: C.muted }}>
          <Rich text={subtitle} />
        </Enter>
      </div>
    </StageWindow>
  );
};
