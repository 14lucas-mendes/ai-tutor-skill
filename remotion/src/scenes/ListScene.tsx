import React from "react";
import {
  C, FONT_TEXT, PAD, Rich, StageCard, StageWindow, TYPE, stepAt, text, useSceneTime, type LocalScene, type SceneComponentProps,
} from "../style";

/** How many items each step shows: its `show`, or all of them. */
const shownPerStep = (scene: LocalScene, total: number): number[] =>
  scene.steps.map((step) => (typeof step.step.show === "number" ? Math.min(step.step.show, total) : total));

/**
 * `list` and `questions`, as large cards on the stage, one per step. In `list` only the newest card is
 * bright; questions are all bright, numbered in amber (a question is attention).
 */
const ListLike: React.FC<SceneComponentProps & { numbered: boolean }> = ({ scene, stage, numbered }) => {
  const items = Array.isArray(scene.scene.items) ? scene.scene.items.map((item) => text(item)) : [];
  const shown = shownPerStep(scene, items.length);
  const current = stepAt(scene.steps, useSceneTime());
  const enter: number[] = [];
  shown.forEach((count, index) => {
    for (let k = 0; enter.length < count; k += 1) enter.push(scene.steps[index].start + 0.3 * k);
  });
  const compact = items.length > 5;
  const size = compact ? 28 : 34;
  const row = compact ? 92 : 116;
  return (
    <StageWindow stage={stage} title={numbered ? "perguntas" : "lousa"}>
      {items.slice(0, shown[current]).map((item, index) => {
        const bright = numbered || index === shown[current] - 1;
        return (
          <StageCard key={index} at={enter[index]} edge={bright && !numbered ? C.muted : undefined}
            style={{ left: PAD, top: PAD + index * row, width: stage.w - 2 * PAD, height: row - 20, display: "flex", alignItems: "center", gap: 24, padding: "0 32px" }}>
            {numbered ? (
              <span style={{ width: 44, height: 44, borderRadius: 22, border: `2px solid ${C.amber}`, color: C.amber, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: FONT_TEXT, fontSize: TYPE.item.size, fontWeight: 700, flexShrink: 0 }}>
                {index + 1}
              </span>
            ) : (
              <span style={{ width: 12, height: 12, borderRadius: 6, background: bright ? C.text : C.faint, flexShrink: 0 }} />
            )}
            <span style={{ fontFamily: FONT_TEXT, fontSize: size, lineHeight: 1.3, color: bright ? C.text : C.muted }}>
              <Rich text={item} />
            </span>
          </StageCard>
        );
      })}
    </StageWindow>
  );
};

export const ListScene: React.FC<SceneComponentProps> = (props) => <ListLike {...props} numbered={false} />;
export const QuestionsScene: React.FC<SceneComponentProps> = (props) => <ListLike {...props} numbered />;
