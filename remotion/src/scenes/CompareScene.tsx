import React from "react";
import { C, Card, FONT, Heading, RichText, stepAt, text, useSceneTime, type SceneComponentProps } from "../style";

type Side = { head: string; lines: string[]; tone: string };

const side = (value: unknown): Side => {
  const part = (value ?? {}) as Record<string, unknown>;
  return { head: text(part.head), lines: Array.isArray(part.lines) ? part.lines.map((line) => text(line)) : [], tone: text(part.tone) };
};

/**
 * Two columns and a footer. Each step's `show` adds one part ("left", "right" or "footer"); parts stay,
 * and the newest one is bright.
 */
export const CompareScene: React.FC<SceneComponentProps> = ({ scene, theme }) => {
  const current = stepAt(scene.steps, useSceneTime());
  const order = scene.steps.map((step) => text(step.step.show));
  const shown = order.slice(0, current + 1);
  const newest = shown[shown.length - 1];
  const enter = (part: string) => scene.steps[order.indexOf(part)].start;
  return (
    <>
      <Heading title={text(scene.scene.title)} />
      {(["left", "right"] as const).map((key, index) => {
        if (!shown.includes(key)) return null;
        const part = side(scene.scene[key]);
        const color = part.tone === "ok" ? C.green : theme.accent;
        const bright = newest === key;
        return (
          <Card key={key} at={enter(key)} edge={bright ? color : undefined}
                style={{ left: 60 + index * 600, top: 170, width: 560, height: 300, padding: "26px 28px" }}>
            <div style={{ fontFamily: FONT, fontSize: 22, fontWeight: 600, color }}>{part.head}</div>
            <div style={{ marginTop: 26, display: "flex", flexDirection: "column", gap: 16 }}>
              {part.lines.map((line, k) => (
                <div key={k} style={{ fontFamily: FONT, fontSize: 20, lineHeight: 1.4 }}>
                  <RichText text={line} dim={!bright} />
                </div>
              ))}
            </div>
          </Card>
        );
      })}
      {shown.includes("footer") ? (
        <Card at={enter("footer")} edge={C.amber}
              style={{ left: 60, top: 500, width: 1160, height: 76, display: "flex", alignItems: "center", justifyContent: "center", padding: "0 24px" }}>
          <span style={{ fontFamily: FONT, fontSize: 21, fontWeight: 600, textAlign: "center" }}>
            <RichText text={text(scene.scene.footer)} color={C.amber} />
          </span>
        </Card>
      ) : null}
    </>
  );
};
