import React from "react";
import {
  C, FONT_CODE, FONT_TEXT, RADIUS, TYPE, stepAt, text, useEmphasis, useLabel, useSceneTime, type Box, type Fields, type LocalScene, type TimedStep,
} from "../style";

type Var = { scope: string; name: string; value: string };
type Exception = { type: string; message: string };

const varsOf = (step: TimedStep | undefined): Var[] =>
  (Array.isArray(step?.step.vars) ? (step!.step.vars as Fields[]) : []).map((v) => ({ scope: text(v.scope), name: text(v.name), value: text(v.value) }));

/** The program's output in a step: `output` of a code scene (without `$` lines), `out` rows of an ide terminal. */
const outputOf = (scene: LocalScene, step: TimedStep): string[] => {
  if (scene.type === "code") {
    return (Array.isArray(step.step.output) ? step.step.output.map((line) => text(line)) : []).filter((line) => !line.startsWith("$"));
  }
  const shots = step.shots ?? [];
  const last = shots[shots.length - 1]?.screen as { terminal?: { kind: string; text: string; entry?: string }[] } | undefined;
  return (last?.terminal ?? []).filter((row) => row.kind === "out").map((row) => `${row.text}${row.entry ?? ""}`);
};

const valueColor = (value: string): string => (/^["']/.test(value) ? C.string : /^-?\d/.test(value) ? C.number : C.text);

const Label: React.FC<{ text: string; color?: string }> = ({ text: label, color = C.muted }) => (
  <div style={{ fontFamily: FONT_TEXT, fontSize: TYPE.label.size, fontWeight: TYPE.label.weight, letterSpacing: "0.08em", color, marginBottom: 12 }}>{label}</div>
);

/** A variable; when its value changed since the step before, it enters with the emphasis token. */
const VarRow: React.FC<{ item: Var; changedAt: number | null }> = ({ item, changedAt }) => {
  const p = useEmphasis(changedAt ?? -10);
  return (
    <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", columnGap: 12, padding: "4px 0", fontFamily: FONT_CODE, fontSize: 22, opacity: changedAt === null ? 1 : p }}>
      <span style={{ color: C.text }}>{item.name}</span>
      <span style={{ color: valueColor(item.value) }}>{item.value}</span>
    </div>
  );
};

/** The tools panel of a code scene: variables, the call stack, and the output or the exception of the step. */
export const Tools: React.FC<{ scene: LocalScene; box: Box }> = ({ scene, box }) => {
  const label = useLabel();
  const index = stepAt(scene.steps, useSceneTime());
  const step = scene.steps[index];
  const before = new Map(varsOf(scene.steps[index - 1]).map((v) => [`${v.scope}\u0000${v.name}`, v.value]));
  const vars = varsOf(step);
  const scopes = [...new Set(vars.map((v) => v.scope))];
  const stack = Array.isArray(step.step.stack) ? step.step.stack.map((call) => text(call)) : [];
  const exception = step.step.exception as Exception | undefined;
  const output = outputOf(scene, step);
  return (
    <div style={{
      position: "absolute", left: box.x, top: box.y, width: box.w, height: box.h, boxSizing: "border-box", padding: 28,
      display: "flex", flexDirection: "column", gap: 32, background: C.panel, border: `1px solid ${C.border}`, borderRadius: RADIUS.panel, overflow: "hidden",
    }}>
      <div>
        <Label text={label("variables")} />
        {scopes.length ? scopes.map((scope) => (
          <div key={scope} style={{ marginBottom: 14 }}>
            <div style={{ fontFamily: FONT_CODE, fontSize: TYPE.label.size, color: C.faint, marginBottom: 4 }}>{scope}</div>
            {vars.filter((v) => v.scope === scope).map((v) => {
              const old = before.get(`${v.scope}\u0000${v.name}`);
              return <VarRow key={v.name} item={v} changedAt={index > 0 && old !== v.value ? step.start : null} />;
            })}
          </div>
        )) : <div style={{ fontFamily: FONT_TEXT, fontSize: 22, color: C.faint }}>{label("no_variables")}</div>}
      </div>
      <div>
        <Label text={label("calls")} />
        {stack.length ? stack.map((call, k) => {
          const current = k === stack.length - 1;
          return (
            <div key={k} style={{
              fontFamily: FONT_CODE, fontSize: 22, padding: "6px 12px", marginBottom: 6, borderRadius: RADIUS.tag,
              color: current ? C.amber : C.muted, border: `1px solid ${current ? C.amber : C.border}`,
            }}>{call}</div>
          );
        }) : <div style={{ fontFamily: FONT_TEXT, fontSize: 22, color: C.faint }}>—</div>}
      </div>
      {exception ? (
        <div>
          <Label text={label("exception")} color={C.red} />
          <div style={{ fontFamily: FONT_CODE, fontSize: 24, fontWeight: 700, color: C.red }}>{text(exception.type)}</div>
          <div style={{ fontFamily: FONT_CODE, fontSize: 21, lineHeight: 1.4, color: C.muted, marginTop: 8 }}>{text(exception.message)}</div>
        </div>
      ) : (
        <div>
          <Label text={label("output")} />
          {output.length ? output.map((line, k) => (
            <div key={k} style={{ fontFamily: FONT_CODE, fontSize: 22, color: C.text, whiteSpace: "pre-wrap", wordBreak: "break-all" }}>{line}</div>
          )) : <div style={{ fontFamily: FONT_TEXT, fontSize: 22, color: C.faint }}>—</div>}
        </div>
      )}
    </div>
  );
};
