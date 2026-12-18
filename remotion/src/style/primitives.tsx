import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { C, FONT, GRID, MAX_SLIDE, RADIUS } from "./tokens";
import { typed, useEnter, useProgress } from "./timing";

// Every piece enters once (fades, slides at most MAX_SLIDE px, is typed) and then stays still.
// `at`, `from` and `to` are seconds into the scene.

/** Graphite with a 48 px grid and two soft glows. Never moves. */
export const Background: React.FC = () => (
  <AbsoluteFill style={{ background: C.bg }}>
    <AbsoluteFill
      style={{
        backgroundImage:
          "linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px)",
        backgroundSize: `${GRID}px ${GRID}px`,
      }}
    />
    <div style={{ position: "absolute", left: -200, top: -260, width: 760, height: 760, borderRadius: "50%", background: "radial-gradient(circle, rgba(167,139,250,0.16), transparent 65%)" }} />
    <div style={{ position: "absolute", right: -260, bottom: -320, width: 820, height: 820, borderRadius: "50%", background: "radial-gradient(circle, rgba(94,186,190,0.12), transparent 65%)" }} />
    <div style={{ position: "absolute", left: 420, top: 380, width: 520, height: 520, borderRadius: "50%", background: "radial-gradient(circle, rgba(122,162,247,0.07), transparent 65%)" }} />
    <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.55) 100%)" }} />
  </AbsoluteFill>
);

/** The path at the top: ai-tutor / <theme label> / <lesson title>. */
export const Breadcrumb: React.FC<{ label: string; title: string; accent: string }> = ({ label, title, accent }) => (
  <div style={{ position: "absolute", left: 40, top: 28, fontFamily: FONT, fontSize: 14, color: C.muted, display: "flex", alignItems: "center", gap: 8, whiteSpace: "nowrap" }}>
    <span style={{ width: 10, height: 10, borderRadius: 3, background: accent, boxShadow: `0 0 12px ${accent}` }} />
    <span style={{ color: C.text }}>ai-tutor</span>
    <span>/</span>
    <span>{label}</span>
    <span>/</span>
    <span>{title}</span>
  </div>
);

/** Fades in and slides up `dy` px (at most MAX_SLIDE). */
export const Reveal: React.FC<{ at: number; children: React.ReactNode; dy?: number; style?: React.CSSProperties }> = ({ at, children, dy = 10, style }) => {
  const p = useEnter(at);
  const slide = Math.min(dy, MAX_SLIDE);
  return <div style={{ ...style, opacity: p, transform: `translateY(${(1 - p) * slide}px)` }}>{children}</div>;
};

/** Small spaced capitals above a title. */
export const Kicker: React.FC<{ text: string; at: number; x?: number; y?: number; color?: string }> = ({ text, at, x = 40, y = 70, color = C.muted }) => (
  <Reveal at={at} dy={8} style={{ position: "absolute", left: x, top: y, fontFamily: FONT, fontSize: 14, letterSpacing: "0.22em", color }}>
    {text}
  </Reveal>
);

/** A title whose words rise into place one after the other. */
export const Title: React.FC<{ text: string; at: number; size?: number; x?: number; y?: number; width?: number }> = ({ text, at, size = 44, x = 38, y = 92, width = 1200 }) => (
  <div style={{ position: "absolute", left: x, top: y, width, fontFamily: FONT, fontSize: size, fontWeight: 600, color: C.text, letterSpacing: "-0.03em", lineHeight: 1.15 }}>
    {titleWords(text).map((word, index) => (
      <Word key={index} parts={word} at={at + index * 0.1} size={size} />
    ))}
  </div>
);

/** Words of a title, each as [text, isCode] parts; backticks mark inline code, even across spaces. */
const titleWords = (text: string): [string, boolean][][] => {
  let code = false;
  return text.split(" ").map((word) => {
    const parts: [string, boolean][] = [];
    word.split("`").forEach((part, index) => {
      if (index > 0) code = !code;
      if (part) parts.push([part, code]);
    });
    return parts;
  });
};

const Word: React.FC<{ parts: [string, boolean][]; at: number; size: number }> = ({ parts, at, size }) => {
  const p = useEnter(at);
  return (
    <span style={{ display: "inline-block", overflow: "hidden", verticalAlign: "bottom", paddingBottom: size * 0.22, marginBottom: -size * 0.22, marginRight: size * 0.24 }}>
      <span style={{ display: "inline-block", opacity: p, transform: `translateY(${(1 - p) * MAX_SLIDE}px)` }}>
        {parts.map(([part, code], index) =>
          code ? <span key={index} style={{ color: C.amber, fontWeight: 500, letterSpacing: 0 }}>{part}</span> : <span key={index}>{part}</span>,
        )}
      </span>
    </span>
  );
};

/** A coloured label. Position it with `style`. */
export const Chip: React.FC<{ text: string; color: string; at: number; style?: React.CSSProperties }> = ({ text, color, at, style }) => (
  <Reveal at={at} dy={8} style={{ position: "absolute", ...style }}>
    <div style={{ fontFamily: FONT, fontSize: 14, fontWeight: 600, letterSpacing: "0.06em", color: "#111", background: color, padding: "5px 11px", borderRadius: 6, boxShadow: `0 0 18px ${color}55`, whiteSpace: "nowrap" }}>
      {text}
    </div>
  </Reveal>
);

/** Two lines in the bottom right corner: context, then the point. */
export const Caption: React.FC<{ lines: [string, string]; at: number }> = ({ lines, at }) => (
  <Reveal at={at} dy={6} style={{ position: "absolute", right: 40, bottom: 34, textAlign: "right", fontFamily: FONT, fontSize: 15, lineHeight: 1.45 }}>
    <div style={{ color: C.muted }}>{lines[0]}</div>
    <div style={{ color: C.text, fontWeight: 600 }}>{lines[1]}</div>
  </Reveal>
);

/** A window with a title bar; it slides up once and stays. */
export const Panel: React.FC<{ x: number; y: number; w: number; h: number; title: string; at: number; children?: React.ReactNode; accent?: string }> = ({ x, y, w, h, title, at, children, accent = C.purple }) => (
  <Reveal
    at={at}
    dy={MAX_SLIDE}
    style={{
      position: "absolute", left: x, top: y, width: w, height: h, borderRadius: RADIUS.card,
      background: `linear-gradient(180deg, rgba(40,42,49,0.95), ${C.panel})`,
      border: `1px solid ${C.border}`,
      boxShadow: "0 30px 60px rgba(0,0,0,0.45), 0 0 0 1px rgba(255,255,255,0.02), inset 0 1px 0 rgba(255,255,255,0.05)",
      overflow: "hidden",
    }}
  >
    <div style={{ height: 34, display: "flex", alignItems: "center", gap: 7, padding: "0 14px", borderBottom: `1px solid ${C.border}`, background: "rgba(255,255,255,0.02)" }}>
      {["#ff5f57", "#febc2e", "#28c840"].map((color) => <span key={color} style={{ width: 10, height: 10, borderRadius: 5, background: color, opacity: 0.85 }} />)}
      <span style={{ marginLeft: 10, fontFamily: FONT, fontSize: 14, color: C.muted }}>{title}</span>
      <span style={{ marginLeft: "auto", width: 6, height: 6, borderRadius: 3, background: accent, boxShadow: `0 0 8px ${accent}` }} />
    </div>
    {children}
  </Reveal>
);

/** A text cursor; it blinks unless `solid`. */
export const Cursor: React.FC<{ solid?: boolean; color?: string; h?: number }> = ({ solid, color = C.text, h = 20 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const on = solid || Math.floor(frame / (fps / 2)) % 2 === 0;
  return <span style={{ display: "inline-block", width: h * 0.5, height: h, background: on ? color : "transparent", verticalAlign: "text-bottom", marginLeft: 1 }} />;
};

/** Text typed between two scene seconds. */
export const Typed: React.FC<{ text: string; from: number; to: number; cursor?: boolean; color?: string }> = ({ text, from, to, cursor, color }) => {
  const p = useProgress(from, to);
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const started = frame >= Math.round(from * fps);
  return (
    <span style={{ color }}>
      {started ? typed(text, p) : ""}
      {cursor && started && <Cursor solid={p < 1} h={17} />}
    </span>
  );
};

const KEYWORDS = new Set([
  "class", "def", "return", "import", "from", "if", "elif", "else", "for", "while", "in", "not", "and", "or",
  "with", "as", "try", "except", "finally", "raise", "pass", "None", "True", "False", "lambda", "yield",
]);

/** One line of Python with a small highlighter. */
export const Code: React.FC<{ line: string }> = ({ line }) => {
  const parts = line.split(/(#.*$|"[^"]*"?|'[^']*'?|\b\d+(?:\.\d+)?\b|\b[A-Za-z_]\w*\b|\s+|.)/).filter(Boolean);
  let afterDef = false;
  return (
    <>
      {parts.map((part, index) => {
        let color = C.text;
        if (part.startsWith("#")) color = C.faint;
        else if (part.startsWith('"') || part.startsWith("'")) color = C.green;
        else if (/^\d/.test(part)) color = C.amber;
        else if (part === "self") color = C.orange;
        else if (KEYWORDS.has(part)) color = C.purple;
        else if (part === "print") color = C.blue;
        else if (afterDef && /^\w+$/.test(part)) color = C.blue;
        else if (/^[A-Z]\w*$/.test(part)) color = C.yellow;
        if (part === "def" || part === "class") afterDef = true;
        else if (/\S/.test(part)) afterDef = false;
        return <span key={index} style={{ color }}>{part}</span>;
      })}
    </>
  );
};

/** Text where `backticked` parts are code: amber on a chip background (muted when `dim`). */
export const RichText: React.FC<{ text: string; dim?: boolean; color?: string }> = ({ text, dim, color }) => (
  <>
    {text.split("`").map((part, index) =>
      index % 2 === 1 ? (
        <span key={index} style={{ color: dim ? C.muted : C.amber, background: "rgba(255,255,255,0.07)", border: `1px solid ${C.border}`, borderRadius: 5, padding: "0 6px", margin: "0 1px" }}>
          {part}
        </span>
      ) : (
        <span key={index} style={{ color: color ?? (dim ? C.muted : C.text) }}>{part}</span>
      ),
    )}
  </>
);

/** The top of a catalog scene: optional kicker, then the scene title. */
export const Heading: React.FC<{ title: string; kicker?: string; accent?: string }> = ({ title, kicker, accent = C.muted }) => (
  <>
    {kicker ? <Kicker text={kicker} at={0.1} color={accent} /> : null}
    <Title text={title} at={0.2} />
  </>
);

/** A plain dark card (no title bar) that enters once; `edge` colours its border. */
export const Card: React.FC<{ at: number; style?: React.CSSProperties; edge?: string; children?: React.ReactNode }> = ({ at, style, edge, children }) => (
  <Reveal
    at={at}
    dy={16}
    style={{
      position: "absolute", borderRadius: RADIUS.card, background: C.panel,
      border: `1px solid ${edge ?? C.border}`,
      boxShadow: edge ? `0 0 24px ${edge}22, 0 20px 40px rgba(0,0,0,0.35)` : "0 20px 40px rgba(0,0,0,0.35)",
      ...style,
    }}
  >
    {children}
  </Reveal>
);
