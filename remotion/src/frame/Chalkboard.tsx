import React from "react";
import { interpolateColors } from "remotion";
import { C, FONT_TEXT, TYPE, useLabel, type LabelKey, type TimedScene } from "../style";
import { CHALKBOARD } from "./geometry";
import { IconCheck, IconDot, IconLight, IconLink, IconQuestion } from "./icons";
import { Rich } from "./text";

export type BoardBox = { kind: "question" | "analogy" | "think"; text: string };
export type Board = { label?: string; headline?: string; idea?: number; box?: BoardBox };

/** Where the lesson is in its ideas: the active one (-1 for none) and how many are done before it. */
export type IdeaState = { active: number; done: number };

/** One state per scene. A scene without `idea` keeps the one before; the closing questions mark every idea done. */
export const ideaStates = (scenes: TimedScene[], ideas: number): IdeaState[] => {
  let state: IdeaState = { active: -1, done: 0 };
  return scenes.map((scene) => {
    const board = (scene.scene.chalkboard ?? {}) as Board;
    if (scene.type === "questions") state = { active: -1, done: ideas };
    else if (typeof board.idea === "number") state = { active: board.idea - 1, done: board.idea - 1 };
    return state;
  });
};

type Look = { text: string; icon: string; bar: string; fill: string };
const LOOK: Record<"done" | "active" | "future", Look> = {
  done: { text: C.muted, icon: C.green, bar: "rgba(139,92,246,0)", fill: "rgba(139,92,246,0)" },
  active: { text: C.text, icon: C.purpleSoft, bar: C.purple, fill: "rgba(139,92,246,0.14)" },
  future: { text: C.faint, icon: C.faint, bar: "rgba(139,92,246,0)", fill: "rgba(139,92,246,0)" },
};
const kindOf = (index: number, state: IdeaState) =>
  index === state.active ? "active" : index < state.done ? "done" : "future";

const BOX: Record<BoardBox["kind"], { label: LabelKey; color: string; Icon: React.FC<{ color: string; size?: number }> }> = {
  question: { label: "question", color: C.amber, Icon: IconQuestion },
  think: { label: "think", color: C.amber, Icon: IconLight },
  analogy: { label: "analogy", color: C.blueSoft, Icon: IconLink },
};

const Label: React.FC<{ text: string; color?: string }> = ({ text, color = C.muted }) => (
  <div style={{ fontSize: TYPE.label.size, fontWeight: TYPE.label.weight, letterSpacing: "0.08em", color }}>{text}</div>
);

/**
 * The left column. The label, headline and foot box belong to the scene and fade with it (`opacity`);
 * the list of ideas stays, and only its items change state, with the emphasis token (`p`, 0 to 1).
 */
export const Chalkboard: React.FC<{
  board: Board; headline: string; ideas: string[]; state: IdeaState; before: IdeaState; p: number; opacity: number;
}> = ({ board, headline, ideas, state, before, p, opacity }) => {
  const label = useLabel();
  const box = board.box && BOX[board.box.kind] ? board.box : undefined;
  return (
    <div style={{
      position: "absolute", left: CHALKBOARD.x, top: CHALKBOARD.y, width: CHALKBOARD.w, height: CHALKBOARD.h,
      boxSizing: "border-box", padding: 32, display: "flex", flexDirection: "column", gap: 28,
      background: C.panel, border: `1px solid ${C.border}`, borderRadius: 22, fontFamily: FONT_TEXT, overflow: "hidden",
    }}>
      <div style={{ opacity, display: "flex", flexDirection: "column", gap: 18 }}>
        <Label text={board.label ?? label("board")} />
        {headline ? (
          <div style={{ fontSize: TYPE.headline.size, fontWeight: TYPE.headline.weight, lineHeight: 1.12, letterSpacing: "-0.02em", color: C.text, overflowWrap: "anywhere" }}>
            <Rich text={headline} />
          </div>
        ) : null}
      </div>
      {ideas.length ? (
        <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", gap: 10 }}>
          <Label text={label("ideas")} />
          {ideas.map((idea, index) => {
            const from = LOOK[kindOf(index, before)];
            const to = LOOK[kindOf(index, state)];
            const mix = (key: keyof Look) => interpolateColors(p, [0, 1], [from[key], to[key]]);
            const shown = p < 0.5 ? kindOf(index, before) : kindOf(index, state);
            return (
              <div key={index} style={{
                display: "flex", alignItems: "flex-start", gap: 12, padding: "8px 12px", borderRadius: 12,
                background: mix("fill"), boxShadow: `inset 4px 0 0 ${mix("bar")}`,
              }}>
                <div style={{ paddingTop: 2 }}>
                  {shown === "done" ? <IconCheck color={mix("icon")} /> : <IconDot color={mix("icon")} />}
                </div>
                <div style={{ fontSize: TYPE.item.size, lineHeight: 1.3, color: mix("text"), fontWeight: shown === "active" ? 700 : 400 }}>
                  {idea}
                </div>
              </div>
            );
          })}
        </div>
      ) : <div style={{ flex: 1 }} />}
      {box ? (
        <div style={{
          opacity, padding: "18px 20px", borderRadius: 16, border: `1px solid ${BOX[box.kind].color}55`,
          background: "rgba(230,235,245,0.03)", display: "flex", flexDirection: "column", gap: 10,
        }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            {React.createElement(BOX[box.kind].Icon, { color: BOX[box.kind].color })}
            <Label text={label(BOX[box.kind].label)} color={BOX[box.kind].color} />
          </div>
          <div style={{ fontSize: TYPE.item.size, lineHeight: 1.35, color: C.text }}><Rich text={box.text} /></div>
        </div>
      ) : null}
    </div>
  );
};
