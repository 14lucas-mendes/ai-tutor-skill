import React from "react";
import { C, FONT_TEXT, PAD, Rich, StageCard, StageWindow, TYPE, stepAt, text, useSceneTime, type SceneComponentProps } from "../style";

type Side = { head: string; lines: string[]; tone: string };

const side = (value: unknown): Side => {
  const part = (value ?? {}) as Record<string, unknown>;
  return { head: text(part.head), lines: Array.isArray(part.lines) ? part.lines.map((line) => text(line)) : [], tone: text(part.tone) };
};

const FOOT_H = 112;

/**
 * Chalkboard comparison: two sides, each with a heading and lines, and the footer as the note below.
 * Each step's `show` adds one part; parts stay, and the newest one is bright.
 */
export const CompareScene: React.FC<SceneComponentProps> = ({ scene, stage }) => {
  const current = stepAt(scene.steps, useSceneTime());
  const order = scene.steps.map((step) => text(step.step.show));
  const shown = order.slice(0, current + 1);
  const newest = shown[shown.length - 1];
  const enter = (part: string) => scene.steps[order.indexOf(part)].start;
  const inner = stage.h - 56;
  const width = (stage.w - 3 * PAD) / 2;
  const height = inner - 2 * PAD - (scene.scene.footer ? FOOT_H + 32 : 0);
  return (
    <StageWindow stage={stage} title="lousa">
      {(["left", "right"] as const).map((key, index) => {
        if (!shown.includes(key)) return null;
        const part = side(scene.scene[key]);
        const bright = newest === key;
        const color = part.tone === "ok" ? C.green : C.text;
        return (
          <StageCard key={key} at={enter(key)} edge={bright ? (part.tone === "ok" ? C.green : C.muted) : undefined}
            style={{ left: PAD + index * (width + PAD), top: PAD, width, height, padding: "36px 40px" }}>
            <div style={{ fontFamily: FONT_TEXT, fontSize: 36, fontWeight: 700, color }}><Rich text={part.head} /></div>
            <div style={{ marginTop: 36, display: "flex", flexDirection: "column", gap: 24 }}>
              {part.lines.map((line, k) => (
                <div key={k} style={{ fontFamily: FONT_TEXT, fontSize: 30, lineHeight: 1.35, color: bright ? C.text : C.muted }}>
                  <Rich text={line} />
                </div>
              ))}
            </div>
          </StageCard>
        );
      })}
      {shown.includes("footer") ? (
        <StageCard at={enter("footer")} edge={C.amber}
          style={{ left: PAD, top: inner - PAD - FOOT_H, width: stage.w - 2 * PAD, height: FOOT_H, display: "flex", alignItems: "center", justifyContent: "center", padding: "0 32px" }}>
          <span style={{ fontFamily: FONT_TEXT, fontSize: 30, fontWeight: TYPE.label.weight, color: C.amber, textAlign: "center" }}>
            <Rich text={text(scene.scene.footer)} />
          </span>
        </StageCard>
      ) : null}
    </StageWindow>
  );
};
