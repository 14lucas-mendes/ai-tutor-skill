import React from "react";
import { interpolateColors } from "remotion";
import { FONT_CODE, FONT_TEXT } from "../style";
import { lookAt, pulseAt, type Look, type Piece, type Pose } from "./film";
import { mix, ramp } from "./motion";
import { P, SYNTAX, TONES } from "./palette";

// The drawings of the explainer template, in SVG. Each one is drawn around its own middle.

const PRE = { whiteSpace: "pre" } as const;
const MONO = 0.6; // width of a Geist Mono character, in font sizes

const Text: React.FC<{ look: Look; size: number; fill: string; weight: number; opacity: number }> = ({ look, size, fill, weight, opacity }) =>
  opacity <= 0.003 ? null : (
    <text textAnchor="middle" dominantBaseline="central" fontFamily={look.mono ? FONT_CODE : FONT_TEXT} fontSize={size} fontWeight={look.mono ? 500 : weight} fill={fill} opacity={opacity} style={PRE}>
      {look.text}
    </text>
  );

/** The text of a piece; when it changes, the old one fades into the new one. */
const Words: React.FC<{ piece: Piece; t: number; weight: number; white?: boolean }> = ({ piece, t, weight, white }) => {
  const { now, before, p } = lookAt(piece.looks, t);
  const fill = white ? P.text : interpolateColors(p, [0, 1], [TONES[before.tone], TONES[now.tone]]);
  const same = before.text === now.text && before.mono === now.mono;
  return (
    <>
      {same ? null : <Text look={before} size={piece.size} fill={fill} weight={weight} opacity={1 - p} />}
      <Text look={now} size={piece.size} fill={fill} weight={weight} opacity={same ? 1 : p} />
    </>
  );
};

const Code: React.FC<{ piece: Piece; pose: Pose; t: number }> = ({ piece, pose, t }) => {
  const lines = piece.tokens ?? [];
  const row = piece.row ?? 60;
  const columns = Math.max(...lines.map((line) => line.reduce((sum, [, words]) => sum + words.length, 0)));
  const passed = piece.lines.filter((mark) => t >= mark.t);
  const now = passed[passed.length - 1];
  const before = passed[passed.length - 2]?.line ?? 0;
  const marked = now?.line ?? 0;
  const p = now ? ramp(t, now.t, now.t + now.d) : 1;
  const bar = marked && before ? mix(before, marked, p) : marked || before;
  const level = marked ? (before ? 1 : p) : before ? 1 - p : 0;
  const y = (line: number) => (line - (lines.length + 1) / 2) * row;
  const dim = (index: number, target: number) => (target === 0 || target === index + 1 ? 1 : 0.42);
  return (
    <>
      <rect x={-pose.w / 2 + 22} y={y(bar) - row / 2 + 1} width={pose.w - 44} height={row - 2} rx={14} fill={P.amber} opacity={0.15 * level} />
      {lines.map((line, index) => (
        <text key={index} x={(-columns * MONO * piece.size) / 2} y={y(index + 1)} dominantBaseline="central" fontFamily={FONT_CODE} fontSize={piece.size} opacity={mix(dim(index, before), dim(index, marked), p)} style={PRE}>
          {line.map(([kind, words], n) => <tspan key={n} fill={SYNTAX[kind] ?? P.text}>{words}</tspan>)}
        </text>
      ))}
    </>
  );
};

const Shape: React.FC<{ piece: Piece; pose: Pose; t: number }> = ({ piece, pose, t }) => {
  const { w, h } = pose;
  if (piece.kind === "code") return <Code piece={piece} pose={pose} t={t} />;
  if (piece.kind === "word") return <Words piece={piece} t={t} weight={500} />;
  if (piece.kind === "sign") return <Words piece={piece} t={t} weight={700} />;
  const { now, before, p } = lookAt(piece.looks, t);
  const tone = interpolateColors(p, [0, 1], [TONES[before.tone], TONES[now.tone]]);
  if (piece.kind === "chip") {
    return (
      <>
        <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={h / 2} fill={P.card} stroke={tone} strokeWidth={4} />
        <Words piece={piece} t={t} weight={800} white />
      </>
    );
  }
  const pulse = pulseAt(piece.pulses, t);
  const wider = 14 * pulse;
  return (
    <>
      <rect x={-w / 2 - wider} y={-h / 2 - wider} width={w + 2 * wider} height={h + 2 * wider} rx={52 + wider} fill="none" stroke={tone} strokeWidth={3} opacity={0.6 * pulse} />
      <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={52} fill={P.deep} stroke={tone} strokeWidth={5} />
    </>
  );
};

export const Drawn: React.FC<{ piece: Piece; pose: Pose; t: number }> = ({ piece, pose, t }) => {
  const scale = pose.s * (1 + 0.07 * pulseAt(piece.pulses, t) * (piece.kind === "sign" ? 5 : 1));
  return (
    <g transform={`translate(${pose.x} ${pose.y}) scale(${scale})`} opacity={pose.o}>
      <Shape piece={piece} pose={pose} t={t} />
    </g>
  );
};

/** A line between two pieces; it goes with them and is drawn behind them. */
export const Joint: React.FC<{ a: Pose; b: Pose; p: number }> = ({ a, b, p }) => {
  const flat = Math.abs(b.x - a.x) >= Math.abs(b.y - a.y);
  const side = Math.sign(flat ? b.x - a.x : b.y - a.y);
  const from = flat ? [a.x + (side * a.w * a.s) / 2, a.y] : [a.x, a.y + (side * a.h * a.s) / 2];
  const to = flat ? [b.x - (side * b.w * b.s) / 2, b.y] : [b.x, b.y - (side * b.h * b.s) / 2];
  const middle = flat ? (from[0] + to[0]) / 2 : (from[1] + to[1]) / 2;
  const path = flat ? `C${middle} ${from[1]} ${middle} ${to[1]}` : `C${from[0]} ${middle} ${to[0]} ${middle}`;
  if (side * (flat ? to[0] - from[0] : to[1] - from[1]) < 8) return null; // they already touch
  return <path d={`M${from[0]} ${from[1]}${path} ${to[0]} ${to[1]}`} fill="none" stroke={P.gray} strokeWidth={4} strokeLinecap="round" pathLength={1} strokeDasharray={`${p} 2`} opacity={0.5 * Math.min(a.o, b.o)} />;
};
