import React from "react";
import { C, Code, FONT, Panel, Title, stepAt, text, useSceneTime, type Fields, type SceneComponentProps } from "../style";

// The screens come from ide_scene.py (steps[].shots); this file only draws them. No timing here.

const EDITOR_LINES = 11;
const TERMINAL_LINES = 4;
const LINE_H = 27;
const FONT_SIZE = 17;
const TERM_H = 25;
const PANEL = { x: 60, y: 150, w: 1160 };
const BAR = 34;
const TABS = 32;
const EXPLORER = 180;
const EDITOR_H = 20 + EDITOR_LINES * LINE_H;
const TERMINAL_H = 40 + TERMINAL_LINES * TERM_H;

type TermLine = { kind: string; text: string; entry: string };
type Screen = {
  active: string;
  chars: [string, number][];
  highlight: number[];
  terminal: TermLine[];
  cursor: string;
  cursor_on: boolean;
};
type IdeFile = { name: string; code: string };

// Same as first_visible_line and editor_first_line in ide_scene.py (layout, not timing).
const firstVisibleLine = (total: number, cursorLine: number, capacity: number): number =>
  total <= capacity ? 1 : Math.max(1, cursorLine - capacity + 1);
const editorFirstLine = (total: number, highlight: number[], capacity: number): number =>
  highlight.length
    ? Math.min(Math.min(...highlight), firstVisibleLine(total, Math.max(...highlight), capacity))
    : firstVisibleLine(total, total, capacity);

const Block: React.FC<{ color: string }> = ({ color }) => (
  <span style={{ display: "inline-block", width: FONT_SIZE * 0.55, height: FONT_SIZE + 3, background: color, verticalAlign: "text-bottom", marginLeft: 1 }} />
);

/** An editor with one tab per file, an explorer and a terminal; it shows the screen of the current shot. */
export const IdeScene: React.FC<SceneComponentProps> = ({ scene, theme }) => {
  const now = useSceneTime();
  const step = scene.steps[stepAt(scene.steps, now)];
  const shots = step.shots ?? [];
  let shot = shots[0];
  for (const candidate of shots) if (candidate.t <= now - step.start + 1e-6) shot = candidate;
  const screen = (shot?.screen ?? {}) as unknown as Screen;
  const files: IdeFile[] = (Array.isArray(scene.scene.files) ? scene.scene.files : []).map((file) => ({
    name: text((file as Fields).name),
    code: text((file as Fields).code),
  }));
  const active = files.find((file) => file.name === screen.active) ?? files[0];
  const count = (screen.chars ?? []).find(([name]) => name === active?.name)?.[1] ?? 0;
  const lines = count ? active.code.slice(0, count).split("\n") : [];
  const highlight = screen.highlight ?? [];
  const marked = new Set(highlight);
  const first = editorFirstLine(lines.length, highlight, EDITOR_LINES);
  const editorCursor = screen.cursor === "editor";
  const terminal = (screen.terminal ?? []).slice(-TERMINAL_LINES);
  const height = BAR + TABS + EDITOR_H + TERMINAL_H;
  return (
    <>
      <Title text={text(scene.scene.title)} at={0.1} size={34} y={86} />
      <Panel x={PANEL.x} y={PANEL.y} w={PANEL.w} h={height} title={active ? active.name : "editor"} at={0.2} accent={theme.accent}>
        <div style={{ display: "flex", height: height - BAR }}>
          <div style={{ width: EXPLORER, borderRight: `1px solid ${C.border}`, padding: "14px 14px", fontFamily: FONT, fontSize: 14, color: C.muted }}>
            <div style={{ letterSpacing: "0.12em", marginBottom: 12 }}>EXPLORADOR</div>
            {files.map((file) => (
              <div key={file.name} style={{ padding: "4px 8px", marginBottom: 2, borderRadius: 4, color: file === active ? C.text : C.muted, background: file === active ? `${theme.accent}1F` : "transparent", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                {file.name}
              </div>
            ))}
          </div>
          <div style={{ flex: 1, display: "flex", flexDirection: "column" }}>
            <div style={{ height: TABS, display: "flex", alignItems: "flex-end", borderBottom: `1px solid ${C.border}` }}>
              {files.map((file) => (
                <div key={file.name} style={{ fontFamily: FONT, fontSize: 14, padding: "6px 16px", color: file === active ? C.text : C.faint, borderTop: `2px solid ${file === active ? theme.accent : "transparent"}`, background: file === active ? "rgba(255,255,255,0.03)" : "transparent" }}>
                  {file.name}
                </div>
              ))}
            </div>
            <div style={{ height: EDITOR_H, padding: "10px 0", fontFamily: FONT, fontSize: FONT_SIZE, lineHeight: `${LINE_H}px`, whiteSpace: "pre", overflow: "hidden" }}>
              {(lines.length ? lines : [""]).slice(first - 1, first - 1 + EDITOR_LINES).map((line, offset) => {
                const number = first + offset;
                const on = marked.has(number);
                const dim = marked.size > 0 && !on;
                const cursorHere = editorCursor && number === Math.max(1, lines.length);
                return (
                  <div key={number} style={{ display: "flex", height: LINE_H, background: on ? "rgba(224,175,104,0.10)" : cursorHere ? "rgba(255,255,255,0.035)" : "transparent", borderLeft: `3px solid ${on ? C.amber : "transparent"}` }}>
                    <span style={{ width: 52, textAlign: "right", paddingRight: 16, color: cursorHere ? C.text : C.faint }}>{lines.length ? number : ""}</span>
                    <span style={{ opacity: dim ? 0.4 : 1 }}><Code line={line} /></span>
                    {cursorHere && screen.cursor_on ? <Block color={theme.accent} /> : null}
                  </div>
                );
              })}
            </div>
            <div style={{ height: TERMINAL_H, borderTop: `1px solid ${C.border}`, background: "rgba(0,0,0,0.22)", padding: "8px 18px", fontFamily: FONT, fontSize: 15, lineHeight: `${TERM_H}px`, whiteSpace: "pre", overflow: "hidden" }}>
              <div style={{ fontSize: 14, letterSpacing: "0.14em", color: C.muted, lineHeight: "22px" }}>TERMINAL</div>
              {terminal.map((line, index) => (
                <div key={index}>
                  {line.kind === "cmd" ? <span style={{ color: C.green }}>➜ </span> : null}
                  <span style={{ color: line.kind === "err" ? C.red : C.text }}>{line.text}</span>
                  {line.entry ? <span style={{ color: theme.accent }}>{line.entry}</span> : null}
                  {screen.cursor === "terminal" && screen.cursor_on && index === terminal.length - 1 ? <Block color={C.text} /> : null}
                </div>
              ))}
            </div>
          </div>
        </div>
      </Panel>
    </>
  );
};
