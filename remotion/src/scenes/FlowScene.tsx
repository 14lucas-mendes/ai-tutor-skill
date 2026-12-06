import React from "react";
import { C, Card, FONT, Heading, Reveal, RichText, stepAt, text, useSceneTime, type SceneComponentProps } from "../style";

const BOX_W = 330;
const BOX_H = 230;
const GAP = 75;
const TOP = 190;

type Box = { label: string; detail: string };

/**
 * Up to three boxes joined by arrows. A step's `active` lights one box (0 lights all); the note
 * enters on the first step with `note` and stays.
 */
export const FlowScene: React.FC<SceneComponentProps> = ({ scene, theme }) => {
  const boxes: Box[] = (Array.isArray(scene.scene.boxes) ? scene.scene.boxes : []).map((box) => ({
    label: text((box as Record<string, unknown>).label),
    detail: text((box as Record<string, unknown>).detail),
  }));
  const current = stepAt(scene.steps, useSceneTime());
  const active = typeof scene.steps[current].step.active === "number" ? (scene.steps[current].step.active as number) : 0;
  const noteStep = scene.steps.findIndex((step) => Boolean(step.step.note));
  const width = boxes.length * BOX_W + (boxes.length - 1) * GAP;
  const left0 = (1280 - width) / 2;
  return (
    <>
      <Heading title={text(scene.scene.title)} />
      {boxes.map((box, index) => {
        const number = index + 1;
        const on = number === active;
        const lit = on || active === 0;
        const left = left0 + index * (BOX_W + GAP);
        return (
          <React.Fragment key={index}>
            <Card at={0.3 + 0.2 * index} edge={on ? theme.accent : undefined}
                  style={{ left, top: TOP, width: BOX_W, height: BOX_H, padding: "24px 24px" }}>
              <div style={{ fontFamily: FONT, fontSize: 24, fontWeight: 700, color: lit ? C.text : C.muted }}>{box.label}</div>
              <div style={{ marginTop: 22, display: "flex", flexDirection: "column", gap: 8 }}>
                {box.detail.split("\n").map((line, k) => {
                  const codeLike = line.includes(".") && !line.includes(" ");
                  return (
                    <div key={k} style={{ fontFamily: FONT, fontSize: 19, color: lit ? (codeLike ? C.amber : C.text) : C.faint }}>{line}</div>
                  );
                })}
              </div>
            </Card>
            {number < boxes.length ? (
              <Reveal at={0.4 + 0.2 * index} dy={0}
                      style={{ position: "absolute", left: left + BOX_W + 12, top: TOP + BOX_H / 2 - 10, width: GAP - 24, height: 20 }}>
                <div style={{ position: "absolute", left: 0, top: 8, width: GAP - 38, height: 4, borderRadius: 2, background: theme.accent }} />
                <div style={{ position: "absolute", right: 0, top: 0, width: 0, height: 0, borderTop: "10px solid transparent", borderBottom: "10px solid transparent", borderLeft: `14px solid ${theme.accent}` }} />
              </Reveal>
            ) : null}
          </React.Fragment>
        );
      })}
      {noteStep >= 0 && current >= noteStep ? (
        <Card at={scene.steps[noteStep].start} edge={C.red}
              style={{ left: left0, top: 480, width, height: 70, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <span style={{ fontFamily: FONT, fontSize: 21, fontWeight: 600 }}>
            <RichText text={text(scene.scene.note)} color={C.red} />
          </span>
        </Card>
      ) : null}
    </>
  );
};
