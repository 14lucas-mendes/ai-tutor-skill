import React from "react";
import {
  Editor, RunTag, StageWindow, TAB_H, TerminalPane, editorFirst, notesOf, runMarks, stepAt, text, useSceneTime,
  type Fields, type RunState, type SceneComponentProps, type TermRow, type Token,
} from "../style";
import { EDITOR_H, FileTab } from "./CodeScene";

// The screens come from ide_scene.py (steps[].shots); this file only draws them. No timing here.

type Screen = {
  active: string;
  chars: [string, number][];
  highlight: number[];
  terminal: TermRow[];
  cursor: string;
  cursor_on: boolean;
};
type IdeFile = { name: string; code: string; language: string; tokens?: Token[][] };

/** The IDE: one tab per file, the code typed so far with the execution state, and the terminal. */
export const IdeScene: React.FC<SceneComponentProps> = ({ scene, stage }) => {
  const now = useSceneTime();
  const index = stepAt(scene.steps, now);
  const step = scene.steps[index];
  const shots = step.shots ?? [];
  let shot = shots[0];
  for (const candidate of shots) if (candidate.t <= now - step.start + 1e-6) shot = candidate;
  const screen = (shot?.screen ?? {}) as unknown as Screen;
  const files: IdeFile[] = (Array.isArray(scene.scene.files) ? scene.scene.files : []).map((file) => ({
    name: text((file as Fields).name),
    code: text((file as Fields).code),
    language: text((file as Fields).language),
    tokens: (file as Fields).tokens as Token[][] | undefined,
  }));
  const active = files.find((file) => file.name === screen.active) ?? files[0];
  const count = (screen.chars ?? []).find(([name]) => name === active?.name)?.[1] ?? 0;
  const lines = count ? active.code.slice(0, count).split("\n") : [];
  const highlight = screen.highlight ?? [];
  const run = step.step.run as RunState | undefined;
  const previous = index > 0 ? (scene.steps[index - 1].step.run as RunState | undefined)?.line : undefined;
  const first = editorFirst(lines.length, runMarks(run, highlight, notesOf(step)));
  const room = stage.h - TAB_H;
  return (
    <StageWindow stage={stage} tag={<RunTag run={run} />} title={
      <span style={{ display: "flex", gap: 28 }}>
        {files.map((file) => <FileTab key={file.name} name={file.name} active={file === active} />)}
      </span>
    }>
      <Editor box={{ x: 0, y: 0, w: stage.w, h: EDITOR_H }} lines={lines.length ? lines : [""]} tokens={active?.tokens} language={active?.language} first={first} run={run}
        highlight={highlight} previousLine={previous} since={step.start} notes={notesOf(step)}
        cursorLine={screen.cursor === "editor" ? Math.max(1, lines.length) : undefined} cursorOn={screen.cursor_on} />
      <TerminalPane box={{ x: 0, y: EDITOR_H, w: stage.w, h: room - EDITOR_H }} rows={screen.terminal ?? []}
        cursorOn={screen.cursor === "terminal" && screen.cursor_on} />
    </StageWindow>
  );
};
