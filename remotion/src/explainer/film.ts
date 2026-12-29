// The story as Python sends it (scripts/story.py): pieces with every movement they make, in lesson seconds and
// screen pixels. Here they become "where is it at time t". Nothing in this file draws.
import type { Token } from "../style";
import { inOut, mix, out, pop, ramp } from "./motion";

/** Middle, scale, opacity, size and how far it floats. */
export type Pose = { x: number; y: number; s: number; o: number; w: number; h: number; f: number };
type Stop = Pose & { t: number; d: number; ease: "inOut" | "out" | "pop"; arc: number };
export type Look = { t: number; d: number; text: string; tone: string; mono: boolean };
export type Piece = {
  id: string;
  name: string;
  kind: "chip" | "word" | "sign" | "block" | "code";
  t: number;
  size: number;
  from: Pose;
  stops: Stop[];
  looks: Look[];
  pulses: number[];
  lines: { t: number; d: number; line: number }[];
  /** The block that it belongs to: its name, its symbol or its code. */
  of?: string;
  row?: number;
  tokens?: Token[][];
};
export type Link = { a: string; b: string; t: number; d: number };
export type Effect = { name: string; t: number };

const EASE = { inOut, out, pop };
const CHANNELS = ["x", "y", "s", "o", "w", "h", "f"] as const;

/** Everything floats, and stops while there is code to read. */
export const floatAt = (still: number[][], t: number): number =>
  still.reduce((level, [from, to]) => Math.min(level, 1 - ramp(t, from - 0.3, from + 0.7) * (1 - ramp(t, to, to + 1))), 1);

/** Each movement starts from wherever the piece is, so a new one in the middle of another never jumps. */
export const poseOf = (piece: Piece, level: number, t: number): Pose | null => {
  if (t < piece.t) return null;
  let pose = piece.from;
  let arc = 0;
  for (const stop of piece.stops) {
    if (t < stop.t) break;
    const p = ramp(t, stop.t, stop.t + stop.d, EASE[stop.ease]);
    const from = pose;
    pose = Object.fromEntries(CHANNELS.map((c) => [c, mix(from[c], stop[c], c === "o" ? Math.min(1, p * 1.4) : p)])) as Pose;
    arc += stop.arc * Math.sin(Math.PI * Math.min(1, p));
  }
  if (pose.o < 0.003) return null;
  const phase = Number.parseInt(piece.of ?? piece.id, 10);
  const drift = pose.f * level;
  return {
    ...pose,
    x: pose.x + 0.8 * drift * Math.sin(0.8 * t + 2.1 * phase),
    y: pose.y - arc + drift * Math.sin(1.05 * t + 1.3 * phase),
  };
};

/** 0 to 1 and back, each time something reaches the piece. */
export const pulseAt = (pulses: number[], t: number): number =>
  pulses.reduce((level, at) => Math.max(level, t > at && t < at + 0.5 ? Math.sin((Math.PI * (t - at)) / 0.5) : 0), 0);

/** The look now, the one before it, and how far the change is. */
export const lookAt = (looks: Look[], t: number): { now: Look; before: Look; p: number } => {
  let index = 0;
  while (index + 1 < looks.length && t >= looks[index + 1].t) index += 1;
  const now = looks[index];
  return { now, before: looks[Math.max(0, index - 1)], p: index ? ramp(t, now.t, now.t + now.d) : 1 };
};
