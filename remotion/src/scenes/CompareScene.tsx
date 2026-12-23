import React from "react";
import { C, FONT_TEXT, PAD, Rich, StageCard, StageWindow, TYPE, stepAt, text, useLabel, useSceneTime, type SceneComponentProps } from "../style";

type Side = { head: string; lines: string[]; tone: string };

const side = (value: unknown): Side => {
  const part = (value ?? {}) as Record<string, unknown>;
  return { head: text(part.head), lines: Array.isArray(part.lines) ? part.lines.map((line) => text(line)) : [], tone: text(part.tone) };
};

const FOOT_H = 112;
/** Lines this short and this few are drawn larger (they fit in one row at the larger size). */
const LARGE = { lines: 3, chars: 26 };

/**
 * Chalkboard comparison: two sides, each with a heading and lines, and the footer as the note below.
 * Each step's `show` adds one part; parts stay, and the newest one is bright. The cards are as tall as their
 * text and the block is centered; a part not shown yet keeps its place, so nothing moves when it enters.
 */
export const CompareScene: React.FC<SceneComponentProps> = ({ scene, stage }) => {
  const label = useLabel();
  const current = stepAt(scene.steps, useSceneTime());
  const order = scene.steps.map((step) => text(step.step.show));
  const shown = order.slice(0, current + 1);
  const newest = shown[shown.length - 1];
  const enter = (part: string) => scene.steps[order.indexOf(part)]?.start ?? 0;
  const sides = { left: side(scene.scene.left), right: side(scene.scene.right) };
  const large = Object.values(sides).every(({ lines }) => lines.length <= LARGE.lines && lines.every((line) => line.length <= LARGE.chars));
  const place = (part: string): React.CSSProperties => ({ position: "relative", visibility: shown.includes(part) ? "visible" : "hidden" });
  return (
    <StageWindow stage={stage} title={label("stage")}>
      <div style={{ position: "absolute", inset: PAD, display: "flex", flexDirection: "column", justifyContent: "center", gap: 32 }}>
        <div style={{ display: "flex", gap: PAD, alignItems: "stretch" }}>
          {(["left", "right"] as const).map((key) => {
            const part = sides[key];
            const bright = newest === key;
            const color = part.tone === "ok" ? C.green : C.text;
            return (
              <StageCard key={key} at={enter(key)} edge={bright ? (part.tone === "ok" ? C.green : C.muted) : undefined}
                style={{ ...place(key), flex: "1 1 0", minWidth: 0, overflowWrap: "anywhere", padding: bright ? "35px 39px" : "36px 40px" }}>
                <div style={{ fontFamily: FONT_TEXT, fontSize: large ? 44 : 36, lineHeight: 1.2, fontWeight: 700, color }}><Rich text={part.head} /></div>
                <div style={{ marginTop: large ? 36 : 28, display: "flex", flexDirection: "column", gap: large ? 28 : 20 }}>
                  {part.lines.map((line, k) => (
                    <div key={k} style={{ fontFamily: FONT_TEXT, fontSize: large ? 38 : 30, lineHeight: 1.3, color: bright ? C.text : C.muted }}>
                      <Rich text={line} />
                    </div>
                  ))}
                </div>
              </StageCard>
            );
          })}
        </div>
        {scene.scene.footer ? (
          <StageCard at={enter("footer")} edge={C.amber}
            style={{ ...place("footer"), height: FOOT_H, flexShrink: 0, display: "flex", alignItems: "center", justifyContent: "center", padding: "0 32px" }}>
            <span style={{ fontFamily: FONT_TEXT, fontSize: 30, fontWeight: TYPE.label.weight, color: C.amber, textAlign: "center" }}>
              <Rich text={text(scene.scene.footer)} />
            </span>
          </StageCard>
        ) : null}
      </div>
    </StageWindow>
  );
};
