import React from "react";
import { C, DEADLINE_SHARE, FONT } from "./tokens";
import { Cursor } from "./primitives";
import { typed } from "./timing";
import type { Fields, TimedStep } from "./types";

// Terminal lines of `data` and `terminal` scenes. A command is typed and done by 75% of its step's
// speech (DEADLINE_SHARE); the output after it appears at once. A line with `at` starts no earlier than
// its cue.

export type TermEntry = { kind: "cmd" | "out" | "err"; text: string; from: number; to: number; step: number };

const KINDS = ["cmd", "out", "err"] as const;
const kindOf = (line: Fields) => KINDS.find((kind) => typeof line[kind] === "string");
const MIN_CPS = 12;
const MAX_CPS = 40;

/** When each terminal line of the scene appears (and, for a command, when its typing ends), in scene seconds. */
export const scheduleTerminal = (steps: TimedStep[]): TermEntry[] => {
  const entries: TermEntry[] = [];
  steps.forEach((step, index) => {
    const lines = Array.isArray(step.step.terminal) ? (step.step.terminal as Fields[]) : [];
    const deadline = step.start + DEADLINE_SHARE * step.speech;
    let t = step.start + 0.3;
    let left = lines.reduce((sum, line) => sum + (kindOf(line) === "cmd" ? String(line.cmd).length : 0), 0);
    let afterOutput = false;
    for (const line of lines) {
      const kind = kindOf(line);
      if (!kind) continue;
      const value = String(line[kind]);
      if (typeof line.at_s === "number") t = Math.max(t, step.start + line.at_s);
      if (kind === "cmd") {
        if (afterOutput) t += 0.3;
        const cps = Math.min(MAX_CPS, Math.max(MIN_CPS, left / Math.max(0.1, deadline - t)));
        const to = t + value.length / cps;
        entries.push({ kind, text: value, from: t, to, step: index });
        left -= value.length;
        t = to + 0.2;
        afterOutput = false;
      } else {
        entries.push({ kind, text: value, from: t, to: t, step: index });
        afterOutput = true;
      }
    }
  });
  return entries;
};

/** Scene second when the scene's terminal first has something to show, or null. */
export const terminalStart = (entries: TermEntry[], steps: TimedStep[]): number | null =>
  entries.length ? steps[entries[0].step].start : null;

const Prompt: React.FC<{ cwd: string }> = ({ cwd }) => (
  <>
    <span style={{ color: C.faint }}>➜</span> <span style={{ color: C.blueSoft }}>{cwd}</span>{" "}
  </>
);

/** The terminal at `now`: lines shown so far (after the last `clear_terminal`), the last `capacity` of them. */
export const TerminalView: React.FC<{
  entries: TermEntry[]; steps: TimedStep[]; now: number; cwd: string; capacity: number; fontSize: number; lineHeight: number;
}> = ({ entries, steps, now, cwd, capacity, fontSize, lineHeight }) => {
  let cleared = 0;
  steps.forEach((step, index) => {
    if (step.step.clear_terminal === true && step.start <= now + 1e-6) cleared = index;
  });
  const shown = entries.filter((entry) => entry.from <= now + 1e-6 && entry.step >= cleared);
  const typing = shown.find((entry) => entry.kind === "cmd" && now < entry.to);
  const rows: React.ReactNode[] = shown.map((entry, index) => {
    if (entry.kind === "cmd") {
      const p = entry.to > entry.from ? Math.min(1, (now - entry.from) / (entry.to - entry.from)) : 1;
      return (
        <div key={index}>
          <Prompt cwd={cwd} />
          <span style={{ color: C.text }}>{typed(entry.text, p)}</span>
          {entry === typing ? <Cursor solid h={fontSize} /> : null}
        </div>
      );
    }
    return <div key={index} style={{ color: entry.kind === "err" ? C.red : C.text }}>{entry.text}</div>;
  });
  if (!typing) {
    rows.push(<div key="prompt"><Prompt cwd={cwd} /><Cursor h={fontSize} /></div>);
  }
  return (
    <div style={{ fontFamily: FONT, fontSize, lineHeight: `${lineHeight}px`, whiteSpace: "pre-wrap", wordBreak: "break-all" }}>
      {rows.slice(-capacity)}
    </div>
  );
};
