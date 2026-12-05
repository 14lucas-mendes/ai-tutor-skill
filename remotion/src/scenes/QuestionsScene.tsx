import React from "react";
import { C, FONT, Kicker, RADIUS, Reveal, Title, text, type SceneComponentProps } from "../style";

/** Numbered questions; a step's `show` says how many are on screen (all, when missing). */
export const QuestionsScene: React.FC<SceneComponentProps> = ({ scene, theme }) => {
  const items = Array.isArray(scene.scene.items) ? scene.scene.items.map((item) => text(item)) : [];
  // Each question appears at the start of the first step that shows it; several in one step come 0.3 s apart.
  const times: number[] = [];
  scene.steps.forEach((step) => {
    const show = typeof step.step.show === "number" ? step.step.show : items.length;
    for (let k = 0; times.length < Math.min(show, items.length); k += 1) {
      times.push(step.start + 0.3 * k);
    }
  });
  return (
    <>
      <Kicker text="PARA PENSAR" at={0.1} color={theme.accent} />
      <Title text={text(scene.scene.title)} at={0.2} />
      <div style={{ position: "absolute", left: 40, top: 178, width: 1060, display: "flex", flexDirection: "column", gap: 16 }}>
        {items.map((item, index) =>
          index < times.length ? (
            <Reveal key={index} at={times[index]} dy={16}>
              <div style={{ display: "flex", alignItems: "flex-start", gap: 18, padding: "16px 22px", borderRadius: RADIUS, background: C.panel, border: `1px solid ${C.border}` }}>
                <span style={{ fontFamily: FONT, fontSize: 18, fontWeight: 700, color: theme.accent, minWidth: 28 }}>{index + 1}</span>
                <span style={{ fontFamily: FONT, fontSize: 20, lineHeight: 1.5, color: C.text }}>{item}</span>
              </div>
            </Reveal>
          ) : null,
        )}
      </div>
    </>
  );
};
