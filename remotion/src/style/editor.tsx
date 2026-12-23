import React from "react";
import { C, FONT_CODE, MONO_CHAR, RADIUS, TYPE } from "./tokens";
import { useEmphasis, useEnterMotion } from "./motion";
import { Code } from "./primitives";
import { Annotation, type Note } from "./annotate";
import { useLabel } from "./labels";
import type { Box, Token } from "./types";

// The editor shared by the `code` and `ide` scenes (spec of 2026-12-17, section 7): 10 lines of
// 30 px Geist Mono on 48 px rows, the execution state of the step, and positions measured by
// character (Geist Mono is MONO_CHAR em wide), so annotations find their text without the browser.

export const EDITOR_LINES = 10;
const PAD_TOP = 24;
/** Left edge of the code: the line numbers, then a gap. */
const CODE_X = 104;
const CHAR = MONO_CHAR * TYPE.code.size;

export type Condition = { line: number; text: string; value: boolean };
export type RunState = {
  line?: number;
  skipped?: number[];
  conditions?: Condition[];
  error_line?: number;
  cause_line?: number;
};

/** Top of `line` (1-based, in the file) in the editor drawn from line `first`. */
export const lineTop = (box: Box, first: number, line: number): number => box.y + PAD_TOP + (line - first) * TYPE.code.line;

/** Left of character `column` (0-based) of a line in the editor. */
export const columnLeft = (box: Box, column: number): number => box.x + CODE_X + column * CHAR;

/** Width of `count` characters of code. */
export const codeWidth = (count: number): number => count * CHAR;

/** First line to show so the lines that matter are in view (editor_first_line in ide_scene.py). */
export const editorFirst = (total: number, marks: number[], capacity = EDITOR_LINES): number => {
  const last = (line: number) => (total <= capacity ? 1 : Math.max(1, line - capacity + 1));
  return marks.length ? Math.min(Math.min(...marks), last(Math.max(...marks))) : last(total);
};

/**
 * Every line the step draws on, for scrolling: the run state, its conditions and skipped lines, the
 * highlight and the notes (frame_fields.py checks they fit in one window of EDITOR_LINES).
 */
export const runMarks = (run: RunState | undefined, highlight: number[] = [], notes: { line: number }[] = []): number[] =>
  [run?.line, run?.error_line, run?.cause_line, ...(run?.skipped ?? []), ...(run?.conditions ?? []).map((c) => c.line),
    ...highlight, ...notes.map((n) => n.line)].filter((n): n is number => typeof n === "number");

/** The label on the file tab: running (amber) or stopped with an error (red). */
export const RunTag: React.FC<{ run?: RunState }> = ({ run }) => {
  const label = useLabel();
  const error = run?.error_line;
  const line = error ?? run?.line;
  if (typeof line !== "number") return null;
  const color = error ? C.red : C.amber;
  return (
    <span style={{ fontFamily: FONT_CODE, fontSize: TYPE.label.size, color, border: `1px solid ${color}`, borderRadius: RADIUS.tag, padding: "2px 12px" }}>
      {label(error ? "stopped" : "running", { n: line })}
    </span>
  );
};

/** A condition's value as the language writes it: True in Python, TRUE in R and SQL, true elsewhere. */
const truth = (value: boolean, language: string): string =>
  /^py/i.test(language) ? (value ? "True" : "False") : /sql|^r$/i.test(language) ? String(value).toUpperCase() : String(value);

const indentOf = (line: string) => Math.floor((line.length - line.trimStart().length) / 4);

/**
 * The code of a step. `lines` are the lines shown (already cut to what was typed); the window starts at
 * line `first`. `previousLine` is the running line of the step before, so the running bar moves from
 * there with the emphasis token, from `since` (scene seconds) on. `tokens` are the colors of the whole file.
 */
export const Editor: React.FC<{
  box: Box; lines: string[]; tokens?: Token[][]; language?: string; first: number; run?: RunState; highlight?: number[]; previousLine?: number; since?: number;
  cursorLine?: number; cursorOn?: boolean; enterAt?: (line: number) => number; notes?: (Note & { at: number })[];
  children?: React.ReactNode;
}> = ({ box, lines, tokens, language = "", first, run, highlight = [], previousLine, since = 0, cursorLine, cursorOn, enterAt, notes = [], children }) => {
  const p = useEmphasis(since);
  const shown = lines.slice(first - 1, first - 1 + EDITOR_LINES);
  const skipped = new Set(run?.skipped ?? []);
  const marked = new Set(highlight);
  const running = run?.line;
  const stateful = running !== undefined || run?.error_line !== undefined;
  const rowTop = (line: number) => lineTop(box, first, line) - box.y;
  const barFrom = previousLine !== undefined && previousLine !== running ? previousLine : running;
  const barTop = running !== undefined && barFrom !== undefined ? rowTop(barFrom) + (rowTop(running) - rowTop(barFrom)) * p : 0;
  const fill = (line: number): [string, string] | null => {
    if (line === run?.error_line) return ["rgba(248,113,113,0.14)", C.red];
    if (line === run?.cause_line) return ["rgba(251,191,36,0.12)", C.amber];
    if (!stateful && marked.has(line)) return ["rgba(251,191,36,0.10)", C.amber];
    return null;
  };
  const opacity = (line: number): number => {
    if (skipped.has(line)) return 0.3;
    if (running !== undefined && line > running) return 0.6;
    if (!stateful && marked.size > 0 && !marked.has(line)) return 0.45;
    return 1;
  };
  return (
    <div style={{ position: "absolute", left: box.x, top: box.y, width: box.w, height: box.h, overflow: "hidden", fontFamily: FONT_CODE, fontSize: TYPE.code.size, whiteSpace: "pre" }}>
      {running !== undefined && running >= first && running < first + EDITOR_LINES ? (
        <div style={{ position: "absolute", left: 0, top: barTop, width: box.w, height: TYPE.code.line, background: "rgba(251,191,36,0.12)", boxShadow: `inset 6px 0 0 ${C.amber}` }} />
      ) : null}
      {shown.map((line, offset) => {
        const number = first + offset;
        const marks = fill(number);
        const conditions = (run?.conditions ?? []).filter((c) => c.line === number);
        return (
          <Row key={number} top={rowTop(number)} at={enterAt ? enterAt(number) : -1} width={box.w}
            background={marks?.[0]} bar={marks?.[1]}>
            <span style={{ position: "absolute", left: 0, width: CODE_X - 32, textAlign: "right", color: number === running ? C.text : C.faint, fontSize: 24 }}>{number}</span>
            {Array.from({ length: indentOf(line) }, (_, k) => (
              <span key={k} style={{ position: "absolute", left: CODE_X + k * 4 * CHAR + 2, top: 0, width: 1, height: TYPE.code.line, background: C.border }} />
            ))}
            <span style={{ position: "absolute", left: CODE_X, opacity: opacity(number) }}>
              <Code line={line} tokens={tokens?.[number - 1]} />
              {cursorLine === number && cursorOn ? <span style={{ display: "inline-block", width: CHAR, height: 34, background: C.text, verticalAlign: "middle", marginLeft: 2 }} /> : null}
            </span>
            {conditions.length ? (
              // measured in frame_fields.py (_condition_warnings)
              <span style={{ position: "absolute", left: CODE_X + (line.length + 3) * CHAR, top: 6, display: "flex", gap: 16 }}>
                {conditions.map((c, k) => (
                  <span key={k} style={{
                    fontSize: 22, lineHeight: "34px", padding: "0 12px", borderRadius: RADIUS.tag,
                    color: c.value ? C.green : C.red, border: `1px solid ${c.value ? C.green : C.red}`,
                  }}>
                    {c.text} → {truth(c.value, language)}
                  </span>
                ))}
              </span>
            ) : null}
          </Row>
        );
      })}
      {notes.map((note, k) => {
        const line = lines[note.line - 1];
        const column = line === undefined ? -1 : line.indexOf(note.mark);
        if (column < 0 || note.line < first || note.line >= first + EDITOR_LINES) return null;
        const local = { x: 0, y: 0, w: box.w, h: box.h };
        return (
          <Annotation key={k} box={local} note={note} at={note.at} left={columnLeft(local, column)} top={rowTop(note.line)}
            width={codeWidth(note.mark.length)} lineEnd={columnLeft(local, line.length)} rowH={TYPE.code.line}
            taken={notes.filter((other) => other.line !== note.line).map((other) => rowTop(other.line))} />
        );
      })}
      {children}
    </div>
  );
};

/** The notes of a step with their scene second: the cue (`at_s`), else 0.3 s into the step. */
export const notesOf = (step: { start: number; step: Record<string, unknown> }): (Note & { at: number })[] =>
  (Array.isArray(step.step.notes) ? (step.step.notes as (Note & { at_s?: number })[]) : []).map((note) => ({
    ...note, at: step.start + (typeof note.at_s === "number" ? note.at_s : 0.3),
  }));

const Row: React.FC<{ top: number; at: number; width: number; background?: string; bar?: string; children: React.ReactNode }> = ({ top, at, width, background, bar, children }) => {
  const p = useEnterMotion(at < 0 ? -10 : at);
  return (
    <div style={{
      position: "absolute", left: 0, top, width, height: TYPE.code.line, lineHeight: `${TYPE.code.line}px`, opacity: p,
      background, boxShadow: bar ? `inset 6px 0 0 ${bar}` : undefined, color: C.text,
    }}>
      {children}
    </div>
  );
};

export type TermRow = { kind: string; text: string; entry?: string };

const TerminalLabel: React.FC = () => <>{useLabel()("terminal")}</>;

/** The terminal under the editor: 22 px, last `capacity` rows; errors (the real traceback) in red. */
export const TerminalPane: React.FC<{ box: Box; rows: TermRow[]; capacity?: number; cursorOn?: boolean }> = ({ box, rows, capacity = 4, cursorOn }) => (
  <div style={{
    position: "absolute", left: box.x, top: box.y, width: box.w, height: box.h, boxSizing: "border-box", padding: "16px 32px",
    background: C.terminal, borderTop: `1px solid ${C.border}`, fontFamily: FONT_CODE, fontSize: TYPE.terminal.size, lineHeight: "36px", whiteSpace: "pre", overflow: "hidden",
  }}>
    <div style={{ fontSize: TYPE.label.size, fontWeight: TYPE.label.weight, letterSpacing: "0.08em", color: C.muted, lineHeight: "30px", marginBottom: 4 }}><TerminalLabel /></div>
    {rows.slice(-capacity).map((row, index, list) => (
      <div key={index}>
        {row.kind === "cmd" ? <span style={{ color: C.faint }}>➜ </span> : null}
        <span style={{ color: row.kind === "err" ? C.red : C.text }}>{row.text}</span>
        {row.entry ? <span style={{ color: C.blueSoft }}>{row.entry}</span> : null}
        {cursorOn && index === list.length - 1 ? <span style={{ display: "inline-block", width: 13, height: 26, background: C.text, verticalAlign: "middle", marginLeft: 2 }} /> : null}
      </div>
    ))}
  </div>
);
