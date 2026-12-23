import React from "react";
import {
  C, EDITOR_LINES, Editor, FONT_CODE, RunTag, StageWindow, TAB_H, TYPE, TerminalPane, editorFirst, notesOf, runMarks, stepAt, text,
  useSceneTime, type RunState, type SceneComponentProps, type TermRow, type TimedStep, type Token,
} from "../style";

/** Editor height: 10 rows of 48 px and 24 px above and below. */
export const EDITOR_H = 24 + EDITOR_LINES * TYPE.code.line + 24;

const lineList = (value: unknown): string[] => (Array.isArray(value) ? value.map((line) => text(line)) : []);

/** The terminal rows of a step: its `output`, after `$ <command>` unless the output starts with `$`. */
const terminalRows = (step: TimedStep, command: string): TermRow[] => {
  const output = lineList(step.step.output);
  if (!output.length) return [];
  const lines = output[0].startsWith("$") || !command ? output : [`$ ${command}`, ...output];
  const error = step.step.error === true;
  return lines.map((line) => (line.startsWith("$ ") ? { kind: "cmd", text: line.slice(2) } : { kind: error ? "err" : "out", text: line }));
};

const runOf = (step: TimedStep): RunState | undefined => step.step.run as RunState | undefined;

/** The tab of an editor window: a file icon and the name. */
export const FileTab: React.FC<{ name: string; active?: boolean }> = ({ name, active = true }) => (
  <span style={{ fontFamily: FONT_CODE, fontSize: TYPE.label.size, color: active ? C.text : C.faint, padding: "0 4px 6px", borderBottom: `2px solid ${active ? C.blueSoft : "transparent"}` }}>
    {name}
  </span>
);

/**
 * A file in the IDE, not typed. A step shows its first `visible` lines, its execution state (`run`) or
 * marks `highlight`, and its `output` in the terminal below.
 */
export const CodeScene: React.FC<SceneComponentProps> = ({ scene, stage }) => {
  const lines = text(scene.scene.code).split("\n");
  const command = text(scene.scene.command);
  const index = stepAt(scene.steps, useSceneTime());
  const step = scene.steps[index];
  const visible = typeof step.step.visible === "number" ? (step.step.visible as number) : lines.length;
  const highlight = Array.isArray(step.step.highlight) ? (step.step.highlight as number[]) : [];
  const run = runOf(step);
  const previous = index > 0 ? runOf(scene.steps[index - 1])?.line : undefined;
  const first = editorFirst(visible, runMarks(run, highlight, notesOf(step)));
  // A line enters at the start of the first step that shows it.
  const enterAt = (line: number) => {
    const at = scene.steps.findIndex((s) => (typeof s.step.visible === "number" ? (s.step.visible as number) : lines.length) >= line);
    return at >= 0 ? scene.steps[at].start + 0.25 : 0;
  };
  const hasTerminal = scene.steps.some((s) => terminalRows(s, command).length > 0);
  const room = stage.h - TAB_H;
  return (
    <StageWindow stage={stage} title={<FileTab name={text(scene.scene.file)} />} tag={<RunTag run={run} />}>
      <Editor box={{ x: 0, y: 0, w: stage.w, h: hasTerminal ? EDITOR_H : room }} lines={lines.slice(0, visible)}
        tokens={scene.scene.tokens as Token[][] | undefined} language={text(scene.scene.language)} first={first}
        run={run} highlight={highlight} previousLine={previous} since={step.start} enterAt={enterAt} notes={notesOf(step)} />
      {hasTerminal ? <TerminalPane box={{ x: 0, y: EDITOR_H, w: stage.w, h: room - EDITOR_H }} rows={terminalRows(step, command)} /> : null}
    </StageWindow>
  );
};
