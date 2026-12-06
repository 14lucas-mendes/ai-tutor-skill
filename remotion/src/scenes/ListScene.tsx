import React from "react";
import {
  C, Card, FONT, Heading, RichText, stepAt, text, useSceneTime, type LocalScene, type SceneComponentProps,
} from "../style";

/** How many items each step shows: its `show`, or all of them. */
const shownPerStep = (scene: LocalScene, total: number): number[] =>
  scene.steps.map((step) => (typeof step.step.show === "number" ? Math.min(step.step.show, total) : total));

/**
 * `list` and `questions`. A step shows the first `show` items; an item enters when it first shows,
 * several in one step 0.3 s apart. In `list` only the newest item is bright; questions are all bright
 * and numbered.
 */
const ListLike: React.FC<SceneComponentProps & { numbered: boolean }> = ({ scene, theme, numbered }) => {
  const items = Array.isArray(scene.scene.items) ? scene.scene.items.map((item) => text(item)) : [];
  const shown = shownPerStep(scene, items.length);
  const current = stepAt(scene.steps, useSceneTime());
  const enter: number[] = [];
  shown.forEach((count, index) => {
    for (let k = 0; enter.length < count; k += 1) enter.push(scene.steps[index].start + 0.3 * k);
  });
  const compact = items.length > 5;
  const size = compact ? 17 : 20;
  const row = compact ? 54 : 70;
  return (
    <>
      <Heading title={text(scene.scene.title)} kicker={numbered ? "PARA PENSAR" : undefined} accent={theme.accent} />
      {items.slice(0, shown[current]).map((item, index) => {
        const bright = numbered || index === shown[current] - 1;
        return (
          <Card key={index} at={enter[index]} edge={bright && !numbered ? theme.accent : undefined}
                style={{ left: 40, top: 178 + index * row, width: 1060, minHeight: row - 14, display: "flex", alignItems: "center", gap: 18, padding: "0 22px" }}>
            <span style={{ fontFamily: FONT, fontSize: size - 2, fontWeight: 700, minWidth: 26, color: bright ? theme.accent : C.faint }}>
              {numbered ? index + 1 : "●"}
            </span>
            <span style={{ fontFamily: FONT, fontSize: size, lineHeight: 1.4 }}>
              <RichText text={item} dim={!bright} />
            </span>
          </Card>
        );
      })}
    </>
  );
};

export const ListScene: React.FC<SceneComponentProps> = (props) => <ListLike {...props} numbered={false} />;
export const QuestionsScene: React.FC<SceneComponentProps> = (props) => <ListLike {...props} numbered />;
