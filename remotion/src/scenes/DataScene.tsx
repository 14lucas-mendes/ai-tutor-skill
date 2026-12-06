import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import {
  C, FONT, Kicker, MAX_SLIDE, Panel, Reveal, TerminalView, Title, cueTime, itemTimes, scheduleTerminal, terminalStart, text,
  useEnter, useSceneTime, type Fields, type SceneComponentProps,
} from "../style";

type Row = { key: string; value: string; error: boolean; at: number };

const valueColor = (value: string, error: boolean): string => {
  if (error) return C.red;
  if (/^["']/.test(value)) return C.green;
  if (/^-?\d/.test(value)) return C.amber;
  return C.text;
};

/** One key/value row. An `error` row is red and shakes once as it enters, then stays still. */
const DataRow: React.FC<{ row: Row; compact: boolean }> = ({ row, compact }) => {
  const p = useEnter(row.at);
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame - Math.round(row.at * fps) - 6;
  const shake = row.error && t > 0 ? Math.sin(t * 1.3) * 9 * Math.exp(-t / 7) : 0;
  return (
    <div style={{
      display: "flex", justifyContent: "space-between", alignItems: "center", padding: compact ? "6px 16px" : "10px 16px", marginBottom: compact ? 6 : 8,
      borderRadius: 9, background: row.error ? "rgba(247,118,142,0.10)" : "rgba(255,255,255,0.03)",
      border: `1px solid ${row.error ? `${C.red}88` : C.border}`, boxShadow: row.error ? `0 0 18px ${C.red}33` : "none",
      opacity: p, transform: `translateX(${(1 - p) * -MAX_SLIDE + shake}px)`, fontFamily: FONT, fontSize: compact ? 15 : 17,
    }}>
      <span style={{ color: row.error ? C.red : C.text }}>"{row.key}"</span>
      <span style={{ color: valueColor(row.value, row.error) }}>{row.value}</span>
    </div>
  );
};

/**
 * A data card (a dict-like object) on the left, a terminal on the right and a big number below it.
 * Rows enter one by one, at their cue or 0.35 s apart from the start of their step.
 */
export const DataScene: React.FC<SceneComponentProps> = ({ scene }) => {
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
  const statTop = termAt === null ? 200 : 420;
  return (
    <>
      {scene.scene.label ? <Kicker text={text(scene.scene.label).toUpperCase()} at={0.1} /> : null}
      <Title text={text(scene.scene.title)} at={0.2} size={36} />
      <Panel x={70} y={180} w={500} h={390} title={name} at={0.3}>
        <div style={{ padding: "16px 18px 6px", fontFamily: FONT, fontSize: 15, color: C.muted }}>{name} = {"{"}</div>
        <div style={{ padding: "0 18px" }}>
          {rows.filter((row) => row.at <= now + 0.5).map((row, index) => <DataRow key={index} row={row} compact={compact} />)}
        </div>
        <div style={{ padding: "2px 18px", fontFamily: FONT, fontSize: 15, color: C.muted }}>{"}"}</div>
      </Panel>
      {note && noteStep ? (
        <Reveal at={cueTime(noteStep, note)} dy={8} style={{ position: "absolute", left: 70, top: 586, width: 500, fontFamily: FONT, fontSize: 15, lineHeight: 1.5, color: C.red }}>
          ↳ {text(note.text)}
        </Reveal>
      ) : null}
      {termAt !== null ? (
        <Panel x={630} y={180} w={580} h={200} title="terminal" at={termAt} accent={C.green}>
          <div style={{ padding: "14px 18px" }}>
            <TerminalView entries={entries} steps={scene.steps} now={now} cwd="~" capacity={5} fontSize={15} lineHeight={27} />
          </div>
        </Panel>
      ) : null}
      {stat ? (
        <Reveal at={statAt} dy={16} style={{ position: "absolute", left: 640, top: statTop, display: "flex", alignItems: "center", gap: 24 }}>
          <div style={{ fontFamily: FONT, fontSize: 104, fontWeight: 700, lineHeight: 1, color: C.text }}>{text(stat.value)}</div>
          <div>
            <div style={{ fontFamily: FONT, fontSize: 21, fontWeight: 600, color: C.text }}>{text(stat.label)}</div>
            {stat.detail ? <div style={{ fontFamily: FONT, fontSize: 15, color: C.muted, marginTop: 8 }}>{text(stat.detail)}</div> : null}
          </div>
        </Reveal>
      ) : null}
    </>
  );
};
