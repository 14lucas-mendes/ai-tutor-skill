import React from "react";
import {
  C, Enter, FONT_CODE, FONT_TEXT, MAX_SLIDE, PAD, RADIUS, StageWindow, TYPE, TerminalView, cueTime, itemTimes, scheduleTerminal,
  terminalStart, text, useLabel, useEnterMotion, useSceneTime, type Fields, type SceneComponentProps,
} from "../style";

// Measures match STAGE_* in scripts/editorial_scenes.py: rows at 24 px in a 600 px card; the terminal
// at 22 px in the right column, 5 rows; the stat in the right column (value 96, label 24, detail 21).
const CARD_W = 600;
const ROW_FONT = 24;
const TERM_H = 260;
const TERM_LINE = 36;

type Row = { key: string; value: string; error: boolean; at: number };

const valueColor = (value: string, error: boolean): string => {
  if (error) return C.red;
  if (/^["']/.test(value)) return C.string;
  if (/^-?\d/.test(value)) return C.number;
  return C.text;
};

/** One key/value row; an `error` row is red. It enters once and stays. */
const DataRow: React.FC<{ row: Row; compact: boolean }> = ({ row, compact }) => {
  const p = useEnterMotion(row.at);
  return (
    <div style={{
      display: "flex", justifyContent: "space-between", alignItems: "center", height: compact ? 46 : 54, padding: "0 16px",
      marginBottom: compact ? 8 : 10, borderRadius: RADIUS.tag, boxSizing: "border-box",
      background: row.error ? "rgba(248,113,113,0.10)" : "rgba(230,235,245,0.03)", border: `1px solid ${row.error ? C.red : C.border}`,
      opacity: p, transform: `translateX(${(1 - p) * -MAX_SLIDE}px)`, fontFamily: FONT_CODE, fontSize: ROW_FONT, whiteSpace: "nowrap", overflow: "hidden",
    }}>
      <span style={{ color: row.error ? C.red : C.text }}>"{row.key}"</span>
      <span style={{ color: valueColor(row.value, row.error) }}>{row.value}</span>
    </div>
  );
};

/**
 * A data card (a dict-like object) on the left; on the right a terminal and a big number below it.
 * Rows enter one by one, at their cue or 0.35 s apart from the start of their step.
 */
export const DataScene: React.FC<SceneComponentProps> = ({ scene, stage }) => {
  const label = useLabel();
  const now = useSceneTime();
  const name = text(scene.scene.name);
  const rows: Row[] = [];
  scene.steps.forEach((step) => {
    const list = Array.isArray(step.step.rows) ? (step.step.rows as Fields[]) : [];
    const times = itemTimes(step, list, 0.35);
    list.forEach((row, index) => {
      rows.push({ key: text(row.key), value: text(row.value), error: row.error === true, at: times[index] });
    });
  });
  const compact = rows.length > 5;
  const noteStep = scene.steps.find((step) => step.step.note);
  const note = noteStep ? (noteStep.step.note as Fields) : null;
  const entries = scheduleTerminal(scene.steps);
  const termAt = terminalStart(entries, scene.steps);
  const statStep = scene.steps.find((step) => step.step.stat);
  const stat = statStep ? (statStep.step.stat as Fields) : null;
  const statAt = statStep
    ? typeof stat?.at_s === "number"
      ? cueTime(statStep, stat)
      : Math.max(statStep.start + 0.3, ...entries.filter((e) => scene.steps[e.step] === statStep).map((e) => e.to + 0.4))
    : 0;
  const right = PAD + CARD_W + PAD;
  const rightW = stage.w - right - PAD;
  const statTop = termAt === null ? PAD : PAD + TERM_H + PAD;
  const cardH = stage.h - 56 - 2 * PAD - (note ? 80 : 0);
  return (
    <StageWindow stage={stage} title={scene.scene.label ? `${label("stage")} · ${text(scene.scene.label)}` : label("stage")}>
      <Enter at={0.2} style={{ position: "absolute", left: PAD, top: PAD, width: CARD_W, height: cardH, boxSizing: "border-box", padding: "24px 24px", borderRadius: RADIUS.card, background: C.panel, border: `1px solid ${C.border}` }}>
        <div style={{ fontFamily: FONT_CODE, fontSize: ROW_FONT, color: C.muted, marginBottom: 16 }}>{name} = {"{"}</div>
        {rows.filter((row) => row.at <= now + 0.5).map((row, index) => <DataRow key={index} row={row} compact={compact} />)}
        <div style={{ fontFamily: FONT_CODE, fontSize: ROW_FONT, color: C.muted }}>{"}"}</div>
      </Enter>
      {note && noteStep ? (
        <Enter at={cueTime(noteStep, note)} dy={8} style={{ position: "absolute", left: PAD, top: PAD + cardH + 24, width: CARD_W, fontFamily: FONT_TEXT, fontSize: TYPE.item.size, lineHeight: 1.4, color: C.red }}>
          ↳ {text(note.text)}
        </Enter>
      ) : null}
      {termAt !== null ? (
        <Enter at={termAt} style={{ position: "absolute", left: right, top: PAD, width: rightW, height: TERM_H, boxSizing: "border-box", padding: "20px 24px", borderRadius: RADIUS.card, background: C.terminal, border: `1px solid ${C.border}` }}>
          <TerminalView entries={entries} steps={scene.steps} now={now} cwd="~" capacity={5} fontSize={TYPE.terminal.size} lineHeight={TERM_LINE} />
        </Enter>
      ) : null}
      {stat ? (
        <Enter at={statAt} style={{ position: "absolute", left: right, top: statTop, width: rightW, display: "flex", alignItems: "center", gap: 24 }}>
          <div style={{ fontFamily: FONT_CODE, fontSize: 96, fontWeight: 700, lineHeight: 1, color: C.text }}>{text(stat.value)}</div>
          <div>
            <div style={{ fontFamily: FONT_TEXT, fontSize: TYPE.item.size, fontWeight: 700, color: C.text }}>{text(stat.label)}</div>
            {stat.detail ? <div style={{ fontFamily: FONT_TEXT, fontSize: TYPE.label.size, color: C.muted, marginTop: 8 }}>{text(stat.detail)}</div> : null}
          </div>
        </Enter>
      ) : null}
    </StageWindow>
  );
};
