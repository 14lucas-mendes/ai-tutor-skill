import React from "react";
import {
  C, FONT_TEXT, PAD, Rich, StageCard, StageWindow, TAB_H, TYPE, stepAt, text, useLabel, useSceneTime, type LocalScene, type SceneComponentProps,
} from "../style";

/** How many items each step shows: its `show`, or all of them. */
const shownPerStep = (scene: LocalScene, total: number): number[] =>
  scene.steps.map((step) => (typeof step.step.show === "number" ? Math.min(step.step.show, total) : total));

/**
 * `list` and `questions`, as large cards on the stage, one per step. In `list` only the newest card is
 * bright; questions are all bright, numbered in amber (a question is attention). The block is centered and
 * sized for every item from the start, so nothing moves when the next one enters; up to 3 items are larger.
 */
const ListLike: React.FC<SceneComponentProps & { numbered: boolean }> = ({ scene, stage, numbered }) => {
  const label = useLabel();
  const items = Array.isArray(scene.scene.items) ? scene.scene.items.map((item) => text(item)) : [];
  const shown = shownPerStep(scene, items.length);
  const current = stepAt(scene.steps, useSceneTime());
  const enter: number[] = [];
  shown.forEach((count, index) => {
    for (let k = 0; enter.length < count; k += 1) enter.push(scene.steps[index].start + 0.3 * k);
  });
  const large = items.length <= 3;
  const gap = 24;
  const room = stage.h - TAB_H - 2 * PAD;
  const height = Math.min(large ? 150 : 124, (room - gap * (items.length - 1)) / items.length);
  return (
    <StageWindow stage={stage} title={label(numbered ? "questions" : "stage")}>
      {items.slice(0, shown[current]).map((item, index) => {
        const bright = numbered || index === shown[current] - 1;
        const top = PAD + (room - items.length * height - (items.length - 1) * gap) / 2 + index * (height + gap);
        return (
          <StageCard key={index} at={enter[index]} edge={bright && !numbered ? C.muted : undefined}
            style={{ left: PAD, top, width: stage.w - 2 * PAD, height, display: "flex", alignItems: "center", gap: large ? 32 : 24, padding: large ? "0 40px" : "0 32px" }}>
            {numbered ? (
              <span style={{ width: 44, height: 44, borderRadius: 22, border: `2px solid ${C.amber}`, color: C.amber, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: FONT_TEXT, fontSize: TYPE.item.size, fontWeight: 700, flexShrink: 0 }}>
                {index + 1}
              </span>
            ) : (
              <span style={{ width: 12, height: 12, borderRadius: 6, background: bright ? C.text : C.faint, flexShrink: 0 }} />
            )}
            <span style={{ fontFamily: FONT_TEXT, fontSize: large ? 42 : 30, lineHeight: 1.25, overflowWrap: "anywhere", minWidth: 0, color: bright ? C.text : C.muted }}>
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
