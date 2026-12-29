// The story as the drawing reads it: Python sends the events (scripts/story.py); here they become
// "what is where at time t". Nothing in this file draws.
import type { Token } from "../style";
import { clamp, inOut, linear, mix, out, ramp } from "./motion";
import STAGE from "./stage.json";

export type StoryEvent = {
  do: "enter" | "move" | "change" | "leave" | "feed" | "deliver" | "go" | "mood";
  t: number;
  d: number;
  /** Index in `places`; one past the last is the place of the questions. */
  place: number;
  piece?: string;
  kind?: string;
  text?: string;
  slot?: string;
  from?: string[];
  tokens?: Token[][];
  line?: number;
  mono?: boolean;
  show?: string;
  mood?: string;
};

type Slot = { x: number; y: number; scale?: number; tone?: string; many?: number; lean?: number };
type Place = { robot: number; slots: Record<string, Slot> };
export const PLACES = STAGE.places as unknown as Record<string, Place>;
const EVERYWHERE = STAGE.everywhere as unknown as Record<string, Slot>;
export const GAP = STAGE.gap;

export const slotOf = (places: string[], event: StoryEvent): Slot =>
  PLACES[places[event.place]]?.slots[event.slot ?? ""] ?? EVERYWHERE[event.slot ?? ""] ?? { x: 960, y: 540 };
export const isEverywhere = (slot: string | undefined): boolean => slot !== undefined && slot in EVERYWHERE;

/** One piece from its entrance to its exit; a name may be used again after its piece left. */
export type Life = {
  id: string;
  kind: string;
  birth: StoryEvent;
  /** Where it has been: its birth and each move. */
  stops: StoryEvent[];
  changes: StoryEvent[];
  /** When it leaves, or becomes part of the code in `into`. */
  end?: { t: number; d: number; into?: StoryEvent };
};

export const livesOf = (events: StoryEvent[]): Life[] => {
  const lives: Life[] = [];
  const alive = new Map<string, Life>();
  events.forEach((event, index) => {
    const name = event.piece ?? "";
    if (event.do === "enter" || event.do === "deliver") {
      for (const part of event.from ?? []) {
        const life = alive.get(part);
        if (life) life.end = { t: event.t, d: event.d, into: event };
        alive.delete(part);
      }
      const life: Life = { id: `${name}-${index}`, kind: event.kind ?? "paper", birth: event, stops: [event], changes: [] };
      lives.push(life);
      alive.set(name, life);
    } else if (event.do === "move") alive.get(name)?.stops.push(event);
    else if (event.do === "change") alive.get(name)?.changes.push(event);
    else if (event.do === "leave") {
      const life = alive.get(name);
      if (life) life.end = { t: event.t, d: event.d };
      alive.delete(name);
    }
  });
  return lives;
};

export type Pose = { x: number; y: number; scale: number; turn: number; opacity: number };

/** Papers on the pile lie down, one over the other. */
const rest = (places: string[], kind: string, stop: StoryEvent, order: number): Pose => {
  const slot = slotOf(places, stop);
  const x = slot.x + (isEverywhere(stop.slot) ? 0 : stop.place * GAP);
  return stop.slot === "pile"
    ? { x: x + (order % 2) * 8, y: slot.y - 34 - 8 * order, scale: 0.72, turn: 88 + (order % 3) * 3, opacity: 1 }
    : { x, y: slot.y, scale: slot.scale ?? 1, turn: kind === "paper" ? (slot.lean ?? 0) : 0, opacity: 1 };
};

export const BELT = { in: 420, machine: 820, out: 1100, end: 1530, y: 700 };

/** Where a piece is at `t`, or null when it is not on screen. Its own drawing handles code and labels. */
export const poseOf = (places: string[], life: Life, pile: Map<StoryEvent, number>, t: number): Pose | null => {
  const { birth, end } = life;
  if (t < birth.t || (end && t >= end.t + end.d)) return null;
  const order = (stop: StoryEvent) => pile.get(stop) ?? 0;
  let pose = rest(places, life.kind, birth, order(birth));
  if (birth.do === "deliver") {
    const off = birth.t + birth.d - 0.55;
    const ride = ramp(t, birth.t, off, linear);
    const hop = ramp(t, off, off + 0.55);
    const base = birth.place * GAP;
    pose = { ...pose, x: mix(base + mix(BELT.out, BELT.end, ride), pose.x, hop), y: mix(BELT.y, pose.y, hop) - 90 * Math.sin(Math.PI * hop) };
  } else {
    const p = ramp(t, birth.t, birth.t + birth.d, out);
    pose = { ...pose, y: pose.y - 110 * (1 - p), opacity: clamp(p * 1.6) };
  }
  for (const stop of life.stops.slice(1)) {
    const p = ramp(t, stop.t, stop.t + stop.d, inOut);
    if (p <= 0) break;
    const next = rest(places, life.kind, stop, order(stop));
    pose = {
      x: mix(pose.x, next.x, p), y: mix(pose.y, next.y, p) - 60 * Math.sin(Math.PI * p), scale: mix(pose.scale, next.scale, p),
      turn: mix(pose.turn, next.turn, p), opacity: pose.opacity,
    };
  }
  if (end && !end.into) pose = { ...pose, opacity: pose.opacity * (1 - ramp(t, end.t, end.t + end.d)) };
  return pose;
};

/** How many papers were on the pile when each one landed. */
export const pileOrder = (lives: Life[]): Map<StoryEvent, number> => {
  const landed = lives.flatMap((life) => life.stops.filter((stop) => stop.slot === "pile").map((stop) => ({ stop, life })));
  landed.sort((a, b) => a.stop.t - b.stop.t);
  const seen: Record<number, number> = {};
  return new Map(landed.map(({ stop }) => [stop, (seen[stop.place] = (seen[stop.place] ?? -1) + 1)]));
};

/** The text of a piece at `t`: the old one fades into the new one. */
export const textAt = (life: Life, t: number): { from: string; to: string; mono: boolean; wasMono: boolean; p: number } => {
  let state = { from: life.birth.text ?? "", to: life.birth.text ?? "", mono: false, wasMono: false, p: 1 };
  for (const change of life.changes) {
    if (change.text === undefined || t < change.t) continue;
    state = { from: state.to, to: change.text, wasMono: state.mono, mono: change.mono ?? state.mono, p: ramp(t, change.t, change.t + change.d) };
  }
  return state;
};

/** The road: x of the camera and of the robot, and whether it is walking. */
export const roadAt = (places: string[], events: StoryEvent[], t: number) => {
  const robotIn = (place: number) => place * GAP + (PLACES[places[place]]?.robot ?? STAGE.questions.robot);
  let camera = 960;
  let robot = robotIn(0);
  let walking = 0;
  for (const go of events) {
    if (go.do !== "go" || t < go.t) continue;
    camera = mix(camera, go.place * GAP + 960, ramp(t, go.t, go.t + go.d));
    robot = mix(robot, robotIn(go.place), ramp(t, go.t + 0.1, go.t + go.d - 0.1));
    walking = ramp(t, go.t + 0.1, go.t + 0.35) * (1 - ramp(t, go.t + go.d - 0.35, go.t + go.d - 0.1));
  }
  return { camera, robot, walking };
};

/** How much of a mood the robot has, 0 to 1. Walking away ends an idea. */
export const moodAt = (events: StoryEvent[], mood: string, t: number): number => {
  let level = mood === "calm" ? 1 : 0;
  for (const event of events) {
    if (t < event.t) break;
    if (event.do === "mood") level = mix(level, event.mood === mood ? 1 : 0, ramp(t, event.t, event.t + event.d));
    if (event.do === "go") level = mix(level, mood === "calm" ? 1 : 0, ramp(t, event.t, event.t + 0.4));
  }
  return level;
};

/** 0 to 1 while the arm reaches out: to put a piece somewhere or to feed the machine. */
export const reachAt = (events: StoryEvent[], t: number): number =>
  events.reduce((reach, e) => {
    const puts = e.do === "feed" || (e.do === "enter" && e.kind !== "label" && !isEverywhere(e.slot));
    return puts ? Math.max(reach, ramp(t, e.t - 0.3, e.t) * (1 - ramp(t, e.t + 0.45, e.t + 0.9))) : reach;
  }, 0);

/** The machine: its display, how long ago it changed, whether it works and how far its gears turned. */
export const machineAt = (events: StoryEvent[], t: number) => {
  let display = "";
  let changed = -9;
  let on = 0;
  let turned = 0;
  let delivered = -9;
  let feeds: number[] = [];
  const work = (until: number) => {
    if (!feeds.length) return;
    const from = feeds[0] + 1.4;
    on = Math.max(on, ramp(t, from, from + 0.4, out) * (1 - ramp(t, until, until + 0.4)));
    turned += clamp(t - from, 0, Math.max(0, until - from));
    feeds = [];
  };
  for (const event of events) {
    if (event.do === "feed") {
      if (feeds.length === 0 && delivered > 0 && t >= event.t) [display, changed] = ["", event.t];
      feeds.push(event.t);
      const inside = event.t + event.d;
      if (event.show && t >= inside) [display, changed] = [event.show, inside];
    }
    if (event.do === "deliver") {
      delivered = event.t;
      work(event.t + 0.3);
    }
  }
  if (feeds.length) work(feeds[feeds.length - 1] + 3.2);
  return { display, since: t - changed, on, turned };
};
