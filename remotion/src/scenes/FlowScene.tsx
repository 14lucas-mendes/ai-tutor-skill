import React from "react";
import { C, Enter, FONT_CODE, FONT_TEXT, PAD, Rich, StageCard, StageWindow, stepAt, text, useLabel, useSceneTime, type SceneComponentProps } from "../style";

const GAP = 96;
const BOX_H = 340;
const NOTE_H = 104;

type FlowBox = { label: string; detail: string };

/**
 * Up to three boxes joined by arrows. A step's `active` lights one box in amber (0 lights all, none in
 * amber); the note enters on the first step with `note` and stays.
 */
export const FlowScene: React.FC<SceneComponentProps> = ({ scene, stage }) => {
  const label = useLabel();
  const boxes: FlowBox[] = (Array.isArray(scene.scene.boxes) ? scene.scene.boxes : []).map((box) => ({
    label: text((box as Record<string, unknown>).label),
    detail: text((box as Record<string, unknown>).detail),
  }));
  const current = stepAt(scene.steps, useSceneTime());
  const active = typeof scene.steps[current].step.active === "number" ? (scene.steps[current].step.active as number) : 0;
  const noteStep = scene.steps.findIndex((step) => Boolean(step.step.note));
  const inner = stage.h - 56;
  const boxW = Math.min(380, (stage.w - 2 * PAD - (boxes.length - 1) * GAP) / Math.max(1, boxes.length));
  const width = boxes.length * boxW + (boxes.length - 1) * GAP;
  const left0 = (stage.w - width) / 2;
  const top = (inner - BOX_H - (scene.scene.note ? NOTE_H + 48 : 0)) / 2;
  return (
    <StageWindow stage={stage} title={label("stage")}>
      {boxes.map((box, index) => {
        const number = index + 1;
        const on = number === active;
        const lit = on || active === 0;
        const left = left0 + index * (boxW + GAP);
        return (
          <React.Fragment key={index}>
            <StageCard at={0.3 + 0.2 * index} edge={on ? C.amber : undefined}
              style={{ left, top, width: boxW, height: BOX_H, padding: "30px 28px", overflowWrap: "anywhere" }}>
              <div style={{ fontFamily: FONT_TEXT, fontSize: 32, lineHeight: 1.2, fontWeight: 700, color: lit ? C.text : C.faint }}>{box.label}</div>
              <div style={{ marginTop: 24, display: "flex", flexDirection: "column", gap: 12 }}>
                {box.detail.split("\n").map((line, k) => {
                  const codeLike = line.includes(".") && !line.includes(" ");
                  return (
                    <div key={k} style={{ fontFamily: codeLike ? FONT_CODE : FONT_TEXT, fontSize: 26, lineHeight: 1.25, color: lit ? C.muted : C.faint }}>{line}</div>
                  );
                })}
              </div>
            </StageCard>
            {number < boxes.length ? (
              <Enter at={0.4 + 0.2 * index} dy={0} style={{ position: "absolute", left: left + boxW + 16, top: top + BOX_H / 2 - 12, width: GAP - 32, height: 24 }}>
                <svg width={GAP - 32} height={24} style={{ display: "block" }}>
                  <path d={`M2 12 H${GAP - 36} M${GAP - 46} 4 L${GAP - 36} 12 L${GAP - 46} 20`} stroke={C.muted} strokeWidth={2} fill="none" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </Enter>
            ) : null}
          </React.Fragment>
        );
      })}
      {noteStep >= 0 && current >= noteStep ? (
        <StageCard at={scene.steps[noteStep].start} edge={C.red}
          style={{ left: PAD, top: top + BOX_H + 48, width: stage.w - 2 * PAD, height: NOTE_H, display: "flex", alignItems: "center", justifyContent: "center", padding: "0 28px" }}>
          <span style={{ fontFamily: FONT_TEXT, fontSize: 30, fontWeight: 700, color: C.red, textAlign: "center" }}>
            <Rich text={text(scene.scene.note)} />
          </span>
        </StageCard>
      ) : null}
    </StageWindow>
  );
};
