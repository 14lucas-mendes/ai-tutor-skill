import React from "react";
import { C, Code, FONT, Heading, Panel, Reveal, stepAt, text, useSceneTime, type SceneComponentProps, type TimedStep } from "../style";

const LEFT = 60;
const WIDTH = 1160;
const TOP = 160;
const BOTTOM = 690;
const BAR = 34;

const lineList = (value: unknown): string[] => (Array.isArray(value) ? value.map((line) => text(line)) : []);

/** The terminal lines of a step: its `output`, after `$ <command>` unless the output starts with `$`. */
const terminalLines = (step: TimedStep, command: string): string[] => {
  const output = lineList(step.step.output);
  if (!output.length) return [];
  return output[0].startsWith("$") ? output : [`$ ${command}`, ...output];
};

/**
 * A file in an editor. A step shows its first `visible` lines, marks `highlight` (the rest dims) and,
 * with `output`, a terminal below; `error` paints the output red.
 */
export const CodeScene: React.FC<SceneComponentProps> = ({ scene, theme }) => {
  const lines = text(scene.scene.code).split("\n");
  const command = text(scene.scene.command);
  const current = stepAt(scene.steps, useSceneTime());
  const step = scene.steps[current];
  const visible = typeof step.step.visible === "number" ? (step.step.visible as number) : lines.length;
  const marked = new Set(Array.isArray(step.step.highlight) ? (step.step.highlight as number[]) : []);
  const terminal = terminalLines(step, command);
  // Sizes fixed for the whole scene, so nothing jumps between steps.
  const maxTerminal = Math.max(0, ...scene.steps.map((s) => terminalLines(s, command).length));
  const terminalH = maxTerminal ? BAR + 22 + 26 * maxTerminal : 0;
  const room = BOTTOM - TOP - BAR - 28 - (terminalH ? terminalH + 18 : 0);
  const lineH = Math.max(20, Math.min(29, Math.floor(room / lines.length)));
  const fontSize = Math.round(lineH * 0.66);
  const editorH = BAR + 28 + lineH * lines.length;
  // A line enters at the start of the first step that shows it.
  const enter = lines.map((_, index) => {
    const first = scene.steps.findIndex((s) => (typeof s.step.visible === "number" ? (s.step.visible as number) : lines.length) > index);
    return first >= 0 ? scene.steps[first].start + 0.25 : 0;
  });
  return (
    <>
      <Heading title={text(scene.scene.title)} />
      <Panel x={LEFT} y={TOP} w={WIDTH} h={editorH} title={text(scene.scene.file)} at={0.2} accent={theme.accent}>
        <div style={{ padding: "14px 0", fontFamily: FONT, fontSize, lineHeight: `${lineH}px`, whiteSpace: "pre" }}>
          {lines.slice(0, visible).map((line, index) => {
            const number = index + 1;
            const on = marked.has(number);
            const dim = marked.size > 0 && !on;
            return (
              <Reveal key={index} at={enter[index]} dy={6}
                      style={{ display: "flex", height: lineH, background: on ? "rgba(224,175,104,0.10)" : "transparent", borderLeft: `4px solid ${on ? C.amber : "transparent"}` }}>
                <span style={{ width: 56, textAlign: "right", paddingRight: 18, color: C.faint }}>{number}</span>
                <span style={{ opacity: dim ? 0.4 : 1 }}><Code line={line} /></span>
              </Reveal>
            );
          })}
        </div>
      </Panel>
      {terminal.length ? (
        <Panel key={step.id} x={LEFT} y={TOP + editorH + 18} w={WIDTH} h={BAR + 22 + 26 * terminal.length} title="terminal" at={step.start + 0.2} accent={step.step.error ? C.red : C.green}>
          <div style={{ padding: "11px 22px", fontFamily: FONT, fontSize: 17, lineHeight: "26px", whiteSpace: "pre" }}>
            {terminal.map((line, k) => (
              <div key={k} style={{ color: line.startsWith("$") ? theme.accent : step.step.error ? C.red : C.text }}>{line}</div>
            ))}
          </div>
        </Panel>
      ) : null}
    </>
  );
};
