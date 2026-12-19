import React from "react";
import { C, Enter, FONT_TEXT, StageWindow, TONE, type CustomSceneProps } from "../style";

/** A small custom scene on the stage: a window with the step's text and a label that enters at the cue. */
export default function Scene({ steps, stage }: CustomSceneProps) {
  const step = steps[0];
  const mark = (step.step.mark ?? {}) as { text?: string; at_s?: number };
  const markAt = step.start + (typeof mark.at_s === "number" ? mark.at_s : 0.6);
  return (
    <StageWindow stage={{ x: 0, y: 0, w: stage.width, h: stage.height }} title="cena livre">
      <Enter at={step.start + 0.4} style={{ position: "absolute", left: 80, top: 120, right: 80, fontFamily: FONT_TEXT, fontSize: 40, lineHeight: 1.35, color: C.text }}>
        {step.say}
      </Enter>
      <Enter at={markAt} style={{ position: "absolute", left: 80, top: 360 }}>
        <span style={{ fontFamily: FONT_TEXT, fontSize: 28, fontWeight: 700, color: TONE.ok, border: `2px solid ${TONE.ok}`, borderRadius: 10, padding: "8px 18px" }}>
          {String(mark.text ?? "")}
        </span>
      </Enter>
    </StageWindow>
  );
}
