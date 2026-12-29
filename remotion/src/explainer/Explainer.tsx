import React, { useMemo } from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Code, FONT_CODE, FONT_TEXT, LanguageContext, text, useLabel, type LessonProps, type TimedScene } from "../style";
import type { LabelKey } from "../style/labels";
import { clamp, mix, out, pop, ramp } from "./motion";
import { P, TONES } from "./palette";
import { At, Calendar, Label, Machine, Paper, Parcel, Robot, Scenery, Value } from "./pieces";
import { Sounds } from "./Sounds";
import { BELT, GAP, isEverywhere, livesOf, machineAt, moodAt, pileOrder, poseOf, reachAt, roadAt, slotOf, textAt, type Life, type StoryEvent } from "./world";

const FLOOR = 840;
const CHAR = 0.6; // width of a Geist Mono character, in font sizes

/** Where a code block and each of its characters are, from the center of its slot. */
const codeLayout = (event: StoryEvent) => {
  const lines = (event.text ?? "").split("\n");
  const columns = Math.max(...lines.map((line) => line.length));
  const strip = isEverywhere(event.slot);
  const size = strip ? Math.min(48, 1400 / (CHAR * columns)) : Math.min(56, 1100 / (CHAR * columns), 480 / (1.36 * lines.length));
  const row = strip ? 92 : 1.36 * size;
  const width = CHAR * size * columns;
  const center = (word: string): { x: number; y: number } => {
    const line = Math.max(0, lines.findIndex((other) => other.includes(word)));
    const start = Math.max(0, lines[line].indexOf(word));
    return { x: -width / 2 + (start + word.length / 2) * CHAR * size, y: (line + 0.5 - lines.length / 2) * row };
  };
  return { lines, strip, size, row, width, center };
};

/** A line whose words came from labels: each keeps the color of its label. */
const Born: React.FC<{ line: string; words: Map<string, string> }> = ({ line, words }) => {
  const parts: { piece: string; color?: string }[] = [];
  let rest = line;
  while (rest) {
    const found = [...words.keys()].map((word) => ({ word, at: rest.indexOf(word) })).filter(({ at }) => at >= 0);
    const next = found.sort((a, b) => a.at - b.at || b.word.length - a.word.length)[0];
    if (!next) break;
    parts.push({ piece: rest.slice(0, next.at) }, { piece: next.word, color: words.get(next.word) });
    rest = rest.slice(next.at + next.word.length);
  }
  return <>{[...parts, { piece: rest, color: undefined }].map(({ piece, color }, index) => <span key={index} style={{ color: color ?? P.text }}>{piece}</span>)}</>;
};

const CodeBlock: React.FC<{ life: Life; words: Map<string, string>; x: number; y: number; t: number }> = ({ life, words, x, y, t }) => {
  const { birth, end } = life;
  const { lines, strip, size, row, width } = codeLayout(birth);
  if (t < birth.t || (end && t >= end.t + end.d)) return null;
  const card = ramp(t, birth.t, birth.t + 0.45, out);
  const written = birth.from ? ramp(t, birth.t + birth.d - 0.2, birth.t + birth.d) : card;
  const marks = life.changes.filter((change) => change.line !== undefined && t >= change.t);
  const now = marks[marks.length - 1];
  const before = marks[marks.length - 2]?.line || 0;
  const p = now ? ramp(t, now.t, now.t + now.d) : 1;
  const marked = now?.line ?? 0;
  const bar = marked && before ? mix(before, marked, p) : marked || before;
  const barOpacity = marked ? (before ? 1 : p) : before ? 1 - p : 0;
  const pad = 48;
  const height = lines.length * row;
  return (
    <div style={{ position: "absolute", left: x - width / 2 - pad, top: y - height / 2, width: width + 2 * pad, height, opacity: card * (end ? 1 - ramp(t, end.t, end.t + end.d) : 1), transform: `translateY(${16 * (1 - card)}px)`, ...(strip ? { background: P.card, borderRadius: 24, boxShadow: `inset 0 0 0 3px ${P.cardEdge}` } : {}) }}>
      <div style={{ position: "absolute", left: 14, right: 14, top: (bar - 1) * row + 4, height: row - 8, borderRadius: 10, background: "rgba(242,179,61,0.16)", boxShadow: `inset 5px 0 0 ${P.amber}`, opacity: barOpacity }} />
      <div style={{ position: "absolute", left: pad, top: 0, fontFamily: FONT_CODE, fontSize: size, lineHeight: `${row}px`, whiteSpace: "pre", opacity: written }}>
        {lines.map((line, index) => {
          const dim = (level: number, target: number) => (target === 0 || target === index + 1 ? level : 0.45 * level);
          return (
            <div key={index} style={{ height: row, opacity: mix(dim(1, before), dim(1, marked), p) }}>
              {words.size ? <Born line={line} words={words} /> : <Code line={line} tokens={birth.tokens?.[index]} />}
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** The place's windows, slower than the floor, so walking has depth. */
const Wall: React.FC<{ camera: number }> = ({ camera }) => {
  const shift = camera * 0.45;
  const first = Math.floor((shift - 700) / 560) - 1;
  return (
    <>
      {[0, 1, 2, 3, 4, 5].map((n) => {
        const x = (first + n) * 560 + 700 - shift;
        return (
          <g key={n}>
            <rect x={x} y={270} width={300} height={360} rx={28} fill={P.window} />
            <path d={`M${x + 150} 270V630M${x} 450H${x + 300}`} stroke={P.sky} strokeWidth={12} />
          </g>
        );
      })}
    </>
  );
};

const colorOf = (places: string[], life: Life): string => TONES[slotOf(places, life.stops[life.stops.length - 1]).tone ?? "cyan"];

/** One piece (not code) at its pose, or a label on its way to become a word of the code. */
const Piece: React.FC<{ places: string[]; life: Life; pile: Map<StoryEvent, number>; t: number }> = ({ places, life, pile, t }) => {
  const pose = poseOf(places, life, pile, t);
  if (!pose) return null;
  const change = textAt(life, t);
  if (life.kind === "label") {
    const color = colorOf(places, life);
    const into = life.end?.into;
    if (!into || t < into.t) {
      const grown = ramp(t, life.birth.t, life.birth.t + life.birth.d, pop);
      const at = life.stops.length > 1 ? pose : { ...pose, y: slotOf(places, life.birth).y };
      return <At x={at.x} y={at.y} scale={Math.max(0.01, grown)} opacity={pose.opacity}><Label change={change} color={color} /></At>;
    }
    const layout = codeLayout(into);
    const target = layout.center(change.to);
    const slot = slotOf(places, into);
    const p = ramp(t, into.t + 0.1, into.t + into.d - 0.2);
    const x = mix(pose.x, slot.x + into.place * GAP + target.x, p);
    const y = mix(pose.y, slot.y + target.y, p) - 40 * Math.sin(Math.PI * p);
    return <At x={x} y={y} opacity={1 - ramp(t, into.t + into.d - 0.15, into.t + into.d)}><Label change={{ ...change, mono: true }} color={color} bare={p} size={layout.size} /></At>;
  }
  const Drawn = { paper: Paper, box: Parcel, value: Value, calendar: Calendar }[life.kind];
  return Drawn ? <At {...pose}><Drawn change={change} /></At> : null;
};

/** A paper on the belt, from the robot's hand into the machine. */
const Fed: React.FC<{ event: StoryEvent; t: number }> = ({ event, t }) => {
  const on = ramp(t, event.t, event.t + 0.35, out);
  const ride = clamp((t - event.t - 0.35) / (event.d - 0.35));
  if (t < event.t || ride >= 1) return null;
  const words = event.text ?? "";
  return (
    <At x={event.place * GAP + mix(BELT.in, BELT.machine, ride)} y={mix(626, BELT.y, on)} opacity={on}>
      <Paper change={{ from: words, to: words, p: 1 }} />
    </At>
  );
};

/** Text of the script, with `code` in the monospaced font. */
const Prose: React.FC<{ children: string }> = ({ children }) => (
  <>
    {children.split("`").map((part, index) => (index % 2 ? <span key={index} style={{ fontFamily: FONT_CODE, fontWeight: 500, color: P.amber }}>{part}</span> : part))}
  </>
);

const Titles: React.FC<{ scenes: TimedScene[]; t: number }> = ({ scenes, t }) => (
  <>
    {scenes.map((scene, index) => {
      const p = ramp(t, scene.start + 0.1, scene.start + 0.7, out);
      const gone = index === scenes.length - 1 ? 0 : ramp(t, scene.end - 0.3, scene.end);
      return p <= 0 || gone >= 1 ? null : (
        <div key={scene.number} style={{ position: "absolute", left: 0, width: 1920, top: 88 + 26 * (1 - p) - 22 * gone, textAlign: "center", fontSize: 66, lineHeight: "84px", fontWeight: 800, letterSpacing: "-0.01em", color: P.text, opacity: p * (1 - gone), whiteSpace: "pre" }}>
          <Prose>{text(scene.scene.title)}</Prose>
        </div>
      );
    })}
  </>
);

const Questions: React.FC<{ scene: TimedScene; left: number; t: number }> = ({ scene, left, t }) => {
  const items = Array.isArray(scene.scene.items) ? scene.scene.items.map((item) => text(item)) : [];
  const gap = 20;
  const height = Math.min(150, (640 - gap * (items.length - 1)) / items.length);
  const top = 530 - (items.length * height + (items.length - 1) * gap) / 2;
  let shown = 0;
  const at = scene.steps.flatMap((step) => {
    const until = typeof step.step.show === "number" ? step.step.show : items.length;
    const news = Array.from({ length: Math.max(0, until - shown) }, (_, k) => step.start + 0.3 + 0.3 * k);
    shown = Math.max(shown, until);
    return news;
  });
  return (
    <>
      {items.map((item, index) => {
        const p = ramp(t, at[index] ?? Infinity, (at[index] ?? Infinity) + 0.6, out);
        return !(p > 0) ? null : (
          <div key={index} style={{ position: "absolute", left: left + 560, top: top + index * (height + gap) + 24 * (1 - p), width: 1240, height, boxSizing: "border-box", padding: "0 36px", display: "flex", alignItems: "center", gap: 30, borderRadius: 24, background: P.card, boxShadow: `inset 0 0 0 3px ${P.cardEdge}`, opacity: p, color: P.text, fontSize: items.length > 4 ? 32 : 40, lineHeight: 1.2 }}>
            <span style={{ flexShrink: 0, width: 56, height: 56, borderRadius: 28, background: P.amber, color: P.creamText, fontSize: 32, fontWeight: 800, display: "flex", alignItems: "center", justifyContent: "center" }}>{index + 1}</span>
            <span style={{ minWidth: 0, overflowWrap: "anywhere" }}><Prose>{item}</Prose></span>
          </div>
        );
      })}
    </>
  );
};

/** The chapters the script uses, as thin bars that fill with the lesson. */
const Chapters: React.FC<{ scenes: TimedScene[]; total: number; t: number }> = ({ scenes, total, t }) => {
  const label = useLabel();
  const chapters: { name: string; start: number }[] = [];
  for (const scene of scenes) {
    const name = scene.type === "questions" ? "summary" : text(scene.scene.chapter);
    if (chapters[chapters.length - 1]?.name !== name) chapters.push({ name, start: scene.start });
  }
  const gap = 20;
  const width = (1680 - gap * (chapters.length - 1)) / chapters.length;
  return (
    <>
      {chapters.map(({ name, start }, index) => {
        const end = chapters[index + 1]?.start ?? total;
        const here = t >= start && (t < end || index === chapters.length - 1);
        return (
          <div key={name} style={{ position: "absolute", left: 120 + index * (width + gap), top: 996, width }}>
            <div style={{ height: 6, borderRadius: 3, background: P.track, overflow: "hidden" }}>
              <div style={{ height: 6, borderRadius: 3, width: `${100 * clamp((t - start) / (end - start))}%`, background: here ? P.amber : P.teal }} />
            </div>
            <div style={{ marginTop: 12, fontSize: 26, lineHeight: "32px", fontWeight: here ? 700 : 400, color: here ? P.text : P.muted }}>{label(`chapter_${name}` as LabelKey)}</div>
          </div>
        );
      })}
    </>
  );
};

/** The whole lesson as one drawing: the pieces live across scenes, and the camera only walks. */
export const Explainer: React.FC<LessonProps> = (props) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const events = props.events ?? [];
  const places = props.places ?? [];
  const lives = useMemo(() => livesOf(events), [events]);
  const pile = useMemo(() => pileOrder(lives), [lives]);
  const { camera, robot, walking } = roadAt(places, events, t);
  const mood = (name: string) => moodAt(events, name, t);
  const last = props.scenes[props.scenes.length - 1];
  const factory = places.indexOf("factory");
  const total = props.duration_frames / fps;
  const screen = (x: number) => x - camera + 960;
  const bob = mix(-3 * Math.sin(t * 2.2), -10 * Math.abs(Math.sin(t * 15)), walking);
  return (
    <LanguageContext.Provider value={props.language}>
      <AbsoluteFill style={{ background: P.sky, fontFamily: FONT_TEXT }}>
        <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{ position: "absolute" }}>
          <Wall camera={camera} />
          <rect x={0} y={FLOOR} width={1920} height={1080 - FLOOR} fill={P.floor} />
          <rect x={0} y={FLOOR} width={1920} height={10} fill={P.edge} />
          <g transform={`translate(${screen(0)} 0)`}>
            {places.map((place, index) => (
              <g key={place} transform={`translate(${index * GAP} 0)`}><Scenery place={place} t={t} /></g>
            ))}
            {events.map((event, index) => (event.do === "feed" ? <Fed key={index} event={event} t={t} /> : null))}
            {lives.map((life) => (life.kind === "code" || life.kind === "label" ? null : <Piece key={life.id} places={places} life={life} pile={pile} t={t} />))}
            {factory < 0 ? null : <At x={factory * GAP + 960} y={BELT.y}><Machine {...machineAt(events, t)} t={t} /></At>}
            <At x={robot} y={FLOOR + bob}>
              <Robot tired={mood("tired")} idea={mood("idea")} happy={mood("happy")} reach={reachAt(events, t)} stride={walking * Math.sin(t * 15)} blink={t % 4.7 > 4.58} t={t} />
            </At>
          </g>
        </svg>
        {lives.map((life) => {
          if (life.kind !== "code") return null;
          const slot = slotOf(places, life.birth);
          const x = isEverywhere(life.birth.slot) ? slot.x : screen(life.birth.place * GAP + slot.x);
          const parents = lives.filter((other) => other.end?.into === life.birth);
          const words = new Map(parents.map((other) => [textAt(other, Infinity).to, colorOf(places, other)]));
          return <CodeBlock key={life.id} life={life} words={words} x={x} y={slot.y} t={t} />;
        })}
        <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{ position: "absolute" }}>
          <g transform={`translate(${screen(0)} 0)`}>
            {lives.map((life) => (life.kind === "label" ? <Piece key={life.id} places={places} life={life} pile={pile} t={t} /> : null))}
          </g>
        </svg>
        {last?.type === "questions" ? <Questions scene={last} left={screen(places.length * GAP)} t={t} /> : null}
        <Titles scenes={props.scenes} t={t} />
        <Chapters scenes={props.scenes} total={total} t={t} />
        {props.audio ? <Audio src={staticFile(props.audio)} /> : null}
        <Sounds events={events} music={props.music ?? true} duration={props.duration_frames} />
      </AbsoluteFill>
    </LanguageContext.Provider>
  );
};
