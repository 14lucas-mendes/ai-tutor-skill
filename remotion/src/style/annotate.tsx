import React from "react";
import { C, FONT_TEXT, RADIUS, TYPE } from "./tokens";
import { useEmphasis } from "./motion";
import type { Box } from "./types";

// An annotation tied to a piece of a line, not to coordinates: the script says which line and which
// text (`mark`), and the position is measured by character (Geist Mono is MONO_CHAR em wide), so the
// circle never cuts a letter. The stroke is drawn with the emphasis token from `at`, then stays.

export type Note = { line: number; mark: string; shape: "circle" | "underline" | "arrow" | "note"; text?: string };

const STROKE = 3;
const NOTE_FONT = 24;
const EDGE = 16;

/**
 * `box` is the editor's own drawing area (origin 0,0); `left`/`top`/`width` place the marked text, as
 * columnLeft/lineTop/codeWidth give them. `taken` are the tops of other lines marked in the step, so the
 * note never covers them.
 */
export const Annotation: React.FC<{
  box: Box; note: Note; at: number; left: number; top: number; width: number; lineEnd: number; rowH: number; taken: number[];
}> = ({ box, note, at, left, top, width, lineEnd, rowH, taken }) => {
  const p = useEmphasis(at);
  const dash = { pathLength: 1, strokeDasharray: 1, strokeDashoffset: 1 - p };
  const cx = left + width / 2;
  const cy = top + rowH / 2;
  const rx = width / 2 + 18;
  const ry = rowH / 2 + 4;
  let shape: React.ReactNode = null;
  if (note.shape === "circle") {
    // A hand-drawn ellipse: two cubic halves (controls at 4/3 of the radius reach the full width), ending a
    // little past the start, like a pen that overshoots the join.
    const k = 4 / 3;
    shape = (
      <path {...dash} fill="none" stroke={C.amber} strokeWidth={STROKE} strokeLinecap="round"
        d={`M ${cx - rx * 0.1} ${cy - ry} C ${cx + rx * k} ${cy - ry * 1.04}, ${cx + rx * k} ${cy + ry}, ${cx} ${cy + ry}
            C ${cx - rx * k} ${cy + ry * 1.02}, ${cx - rx * k} ${cy - ry * 1.06}, ${cx + rx * 0.18} ${cy - ry * 1.02}`} />
    );
  } else if (note.shape === "underline") {
    const y = top + rowH - 6;
    const waves = Math.max(2, Math.round(width / 24));
    const step = width / waves;
    const d = Array.from({ length: waves }, (_, k) => `Q ${left + step * (k + 0.5)} ${y + (k % 2 ? -5 : 5)} ${left + step * (k + 1)} ${y}`).join(" ");
    shape = <path {...dash} fill="none" stroke={C.amber} strokeWidth={STROKE} strokeLinecap="round" d={`M ${left} ${y} ${d}`} />;
  } else if (note.shape === "arrow") {
    const x0 = lineEnd + 120;
    const x1 = left + width + 12;
    shape = (
      <path {...dash} fill="none" stroke={C.amber} strokeWidth={STROKE} strokeLinecap="round" strokeLinejoin="round"
        d={`M ${x0} ${cy} L ${x1} ${cy} M ${x1 + 14} ${cy - 10} L ${x1} ${cy} L ${x1 + 14} ${cy + 10}`} />
    );
  }
  // The note: right of the code when it fits, else below the line (or above it, if a marked line is there).
  let card: React.ReactNode = null;
  if (note.text) {
    const cardW = Math.ceil(note.text.length * NOTE_FONT * 0.56) + 40;
    const cardH = NOTE_FONT * 1.4 + 20;
    const right = (note.shape === "arrow" ? lineEnd + 140 : lineEnd + 40);
    let x = right;
    let y = cy - cardH / 2;
    if (x + cardW > box.w - EDGE) {
      x = Math.min(Math.max(EDGE, left), box.w - EDGE - cardW);
      const below = top + rowH + 8;
      const blocked = taken.some((t) => t >= top + rowH - 1 && t < below + cardH);
      y = blocked ? top - cardH - 8 : below;
    }
    card = (
      <div style={{
        position: "absolute", left: x, top: Math.max(EDGE, Math.min(y, box.h - EDGE - cardH)), height: cardH, boxSizing: "border-box",
        padding: "10px 20px", borderRadius: RADIUS.tag, border: `2px solid ${C.amber}`, background: C.panel, opacity: p,
        fontFamily: FONT_TEXT, fontSize: NOTE_FONT, lineHeight: 1.4, fontWeight: TYPE.label.weight, color: C.amber, whiteSpace: "nowrap",
      }}>
        {note.text}
      </div>
    );
  }
  return (
    <>
      {shape ? <svg width={box.w} height={box.h} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>{shape}</svg> : null}
      {card}
    </>
  );
};
