import React from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { FONT_CODE, FONT_TEXT, LanguageContext, text, type LessonProps, type TimedScene } from "../style";
import { floatAt, poseOf } from "./film";
import { out, ramp } from "./motion";
import { P } from "./palette";
import { Drawn, Joint } from "./pieces";
import { Sounds } from "./Sounds";

/** Text of the script, with `code` in the monospaced font. */
const Prose: React.FC<{ children: string }> = ({ children }) => (
  <>
    {children.split("`").map((part, index) => (index % 2 ? <span key={index} style={{ fontFamily: FONT_CODE, fontWeight: 500, color: P.amber }}>{part}</span> : part))}
  </>
);

/** Three large circles that hardly move: depth without anything to look at. */
const Ground: React.FC<{ t: number }> = ({ t }) => (
  <>
    {[[300, 220, 300, 0], [1650, 860, 380, 2], [1180, 120, 190, 4]].map(([x, y, r, phase]) => (
      <circle key={phase} cx={x + 26 * Math.sin(0.16 * t + phase)} cy={y + 22 * Math.sin(0.2 * t + phase)} r={r} fill={P.glow} />
    ))}
  </>
);

/** The words of a title rise one by one; scenes in a row with the same title keep it. */
const Titles: React.FC<{ scenes: TimedScene[]; t: number }> = ({ scenes, t }) => {
  const titles: { title: string; start: number; end: number }[] = [];
  for (const scene of scenes) {
    const last = titles[titles.length - 1];
    if (last?.title === text(scene.scene.title)) last.end = scene.end;
    else titles.push({ title: text(scene.scene.title), start: scene.start, end: scene.end });
  }
  return (
    <>
      {titles.map(({ title, start, end }, index) => {
        const last = index === titles.length - 1;
        if (t < start || (!last && t >= end)) return null;
        const parts = title.split(/(`[^`]*`|\s+)/).filter(Boolean);
        return (
          <div key={start} style={{ position: "absolute", left: 0, width: 1920, top: 96, textAlign: "center", fontSize: 66, lineHeight: "84px", fontWeight: 800, letterSpacing: "-0.01em", color: P.text, whiteSpace: "pre" }}>
            {parts.map((part, n) => {
              const order = n / Math.max(1, parts.length - 1);
              const p = ramp(t, start + 0.1 + 0.45 * order, start + 0.75 + 0.45 * order, out);
              const gone = last ? 0 : ramp(t, end - 0.55 + 0.15 * order, end - 0.15 + 0.15 * order);
              return <span key={n} style={{ display: "inline-block", opacity: p * (1 - gone), transform: `translateY(${32 * (1 - p) - 24 * gone}px)` }}><Prose>{part}</Prose></span>;
            })}
          </div>
        );
      })}
    </>
  );
};

const Questions: React.FC<{ scene: TimedScene; t: number }> = ({ scene, t }) => {
  const items = Array.isArray(scene.scene.items) ? scene.scene.items.map((item) => text(item)) : [];
  const gap = 24;
  const height = Math.min(150, (700 - gap * (items.length - 1)) / items.length);
  const top = 570 - (items.length * height + (items.length - 1) * gap) / 2;
  let shown = 0;
  const at = scene.steps.flatMap((step) => {
    const until = typeof step.step.show === "number" ? step.step.show : items.length;
    const news = Array.from({ length: Math.max(0, until - shown) }, (_, k) => step.start + 0.7 + 0.3 * k);
    shown = Math.max(shown, until);
    return news;
  });
  return (
    <>
      {items.map((item, index) => {
        const p = ramp(t, at[index] ?? Infinity, (at[index] ?? Infinity) + 0.8, out);
        return !(p > 0) ? null : (
          <div key={index} style={{ position: "absolute", left: 260, top: top + index * (height + gap) + 40 * (1 - p) + 4 * Math.sin(t + 1.4 * index), width: 1400, height, boxSizing: "border-box", padding: "0 40px", display: "flex", alignItems: "center", gap: 32, borderRadius: Math.min(48, height / 2), background: P.card, boxShadow: `inset 0 0 0 4px ${P.edge}`, opacity: p, color: P.text, fontSize: items.length > 4 ? 32 : 42, lineHeight: 1.2 }}>
            <span style={{ flexShrink: 0, width: 60, height: 60, borderRadius: 30, background: P.amber, color: P.dark, fontSize: 34, fontWeight: 800, display: "flex", alignItems: "center", justifyContent: "center" }}>{index + 1}</span>
            <span style={{ minWidth: 0, overflowWrap: "anywhere" }}><Prose>{item}</Prose></span>
          </div>
        );
      })}
    </>
  );
};

/** The whole lesson as one drawing: pieces live across scenes, and nothing is ever cut. */
export const Explainer: React.FC<LessonProps> = (props) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const level = floatAt(props.still ?? [], t);
  const posed = (props.pieces ?? []).flatMap((piece) => {
    const pose = poseOf(piece, level, t);
    return pose ? [{ piece, pose }] : [];
  });
  const poses = new Map(posed.map(({ piece, pose }) => [piece.id, pose]));
  const layer = (...kinds: string[]) => posed.filter(({ piece }) => kinds.includes(piece.kind)).map(({ piece, pose }) => <Drawn key={piece.id} piece={piece} pose={pose} t={t} />);
  const last = props.scenes[props.scenes.length - 1];
  return (
    <LanguageContext.Provider value={props.language}>
      <AbsoluteFill style={{ background: P.ground, fontFamily: FONT_TEXT }}>
        <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{ position: "absolute" }}>
          <Ground t={t} />
          {(props.links ?? []).map((link) => {
            const [a, b] = [poses.get(link.a), poses.get(link.b)];
            return a && b && t > link.t ? <Joint key={`${link.a}-${link.b}`} a={a} b={b} p={ramp(t, link.t, link.t + link.d)} /> : null;
          })}
          {layer("chip")}
          {layer("block")}
          {layer("code")}
          {layer("sign", "word")}
          <rect x={0} y={1072} width={(1920 * t * fps) / props.duration_frames} height={8} fill={P.cyan} opacity={0.55} />
        </svg>
        {last?.type === "questions" ? <Questions scene={last} t={t} /> : null}
        <Titles scenes={props.scenes} t={t} />
        {props.audio ? <Audio src={staticFile(props.audio)} /> : null}
        <Sounds effects={props.effects ?? []} music={props.music ?? true} duration={props.duration_frames} />
      </AbsoluteFill>
    </LanguageContext.Provider>
  );
};
