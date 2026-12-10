import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

// Light "presentation" look: ice-grey paper, dotted grid, a serif italic lead-in and one heavy word.
export const C = {
  paper: "#ECECEF",
  ink: "#121214",
  muted: "#6B6B73",
  dot: "rgba(18,18,20,0.16)",
  card: "#18181B",
  cardText: "#F4F4F5",
  purple: "#6D28D9",
  violet: "#8B5CF6",
  orange: "#F59E0B",
};
export const SERIF = "Georgia, 'Times New Roman', serif";
export const SANS = "'Segoe UI', Arial, sans-serif";
export const MONO = "'Cascadia Mono', Consolas, monospace";

/** Seconds since the start of the current sequence. */
export const useTime = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return frame / fps;
};

/** 0 → 1 between `at` and `at + dur` seconds, eased out. */
export const prog = (t: number, at: number, dur = 0.55) =>
  interpolate(t, [at, at + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });

/** The paper with its dotted grid and a soft shadow at the bottom. Never moves. */
export const Paper: React.FC = () => (
  <AbsoluteFill style={{ background: C.paper }}>
    <AbsoluteFill style={{ backgroundImage: `radial-gradient(${C.dot} 1.6px, transparent 1.8px)`, backgroundSize: "48px 48px", backgroundPosition: "24px 24px" }} />
    <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 40%, rgba(255,255,255,0.55), transparent 60%)" }} />
    <AbsoluteFill style={{ background: "linear-gradient(180deg, transparent 78%, rgba(18,18,20,0.10) 100%)" }} />
  </AbsoluteFill>
);

/** Fades in from a blur and rises `dy` px. */
export const BlurIn: React.FC<{ at: number; dur?: number; dy?: number; style?: React.CSSProperties; children: React.ReactNode }> = ({ at, dur = 0.55, dy = 22, style, children }) => {
  const p = prog(useTime(), at, dur);
  return <div style={{ ...style, opacity: p, filter: `blur(${(1 - p) * 14}px)`, transform: `translateY(${(1 - p) * dy}px)` }}>{children}</div>;
};

/** The serif italic lead-in line. */
export const Lead: React.FC<{ text: string; at: number; size?: number; color?: string; style?: React.CSSProperties }> = ({ text, at, size = 64, color = C.ink, style }) => (
  <BlurIn at={at} style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: size, color, letterSpacing: "-0.02em", lineHeight: 1.1, ...style }}>{text}</BlurIn>
);

/** The heavy word: letters arrive one after the other out of a blur. */
export const Big: React.FC<{ text: string; at: number; size?: number; color?: string; glow?: boolean; style?: React.CSSProperties }> = ({ text, at, size = 150, color = C.ink, glow, style }) => {
  const t = useTime();
  return (
    <div style={{ fontFamily: SANS, fontWeight: 900, fontSize: size, color, letterSpacing: "-0.04em", lineHeight: 0.95, whiteSpace: "nowrap", textShadow: glow ? `0 0 40px ${color}66` : undefined, ...style }}>
      {Array.from(text).map((ch, i) => {
        const p = prog(t, at + i * 0.035, 0.45);
        return (
          <span key={i} style={{ display: "inline-block", opacity: p, filter: `blur(${(1 - p) * 16}px)`, transform: `translateY(${(1 - p) * 30}px)` }}>
            {ch === " " ? " " : ch}
          </span>
        );
      })}
    </div>
  );
};

/** Wraps a scene: it leaves blurred and faded in its last 0.35 s. */
export const Scene: React.FC<{ dur: number; children: React.ReactNode }> = ({ dur, children }) => {
  const t = useTime();
  const out = interpolate(t, [dur - 0.35, dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ opacity: 1 - out, filter: `blur(${out * 12}px)`, transform: `scale(${1 + out * 0.03})` }}>{children}</AbsoluteFill>;
};

/** A dark four-point star that grows in from a corner. */
export const Star: React.FC<{ x: number; y: number; size: number; at: number; rot?: number; color?: string }> = ({ x, y, size, at, rot = 0, color = C.ink }) => {
  const t = useTime();
  const p = prog(t, at, 0.8);
  const spin = rot + (1 - p) * -40 + t * 4;
  return (
    <svg width={size} height={size} viewBox="0 0 100 100" style={{ position: "absolute", left: x - size / 2, top: y - size / 2, opacity: p, transform: `rotate(${spin}deg) scale(${0.6 + p * 0.4})`, filter: "drop-shadow(0 18px 24px rgba(0,0,0,0.25))" }}>
      <path d="M50 0 C54 36 64 46 100 50 C64 54 54 64 50 100 C46 64 36 54 0 50 C36 46 46 36 50 0Z" fill={color} />
    </svg>
  );
};

type IconName = "map" | "book" | "code" | "clock" | "chat" | "check" | "target" | "play" | "cpu" | "ban" | "wallet" | "folder";

const ICONS: Record<IconName, React.ReactNode> = {
  map: <><path d="M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z" /><path d="M9 3v15M15 6v15" /></>,
  book: <><path d="M4 4h7a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H4z" /><path d="M20 4h-4a3 3 0 0 0-3 3" /><path d="M20 4v14h-6" /></>,
  code: <><path d="M8 7l-5 5 5 5M16 7l5 5-5 5" /></>,
  clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
  chat: <><path d="M4 5h16v11H9l-5 4z" /></>,
  check: <><circle cx="12" cy="12" r="9" /><path d="M8 12l3 3 5-6" /></>,
  target: <><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="5" /><circle cx="12" cy="12" r="1.5" /></>,
  play: <><path d="M7 4l13 8-13 8z" /></>,
  cpu: <><rect x="6" y="6" width="12" height="12" rx="2" /><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4" /></>,
  ban: <><circle cx="12" cy="12" r="9" /><path d="M6 6l12 12" /></>,
  wallet: <><rect x="3" y="6" width="18" height="13" rx="2" /><path d="M3 10h18M16 15h2" /></>,
  folder: <><path d="M3 6h6l2 2h10v11H3z" /></>,
};

export const Icon: React.FC<{ name: IconName; size?: number; color?: string; width?: number }> = ({ name, size = 30, color = "currentColor", width = 2 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round">
    {ICONS[name]}
  </svg>
);

/** A dark pill with an icon, as in the reference "just clear" chips. */
export const Pill: React.FC<{ text: string; icon?: IconName; at: number; size?: number; style?: React.CSSProperties; bg?: string }> = ({ text, icon, at, size = 40, style, bg = C.card }) => (
  <BlurIn at={at} dy={16} style={{ position: "absolute", ...style }}>
    <div style={{ display: "inline-flex", alignItems: "center", gap: size * 0.4, background: bg, color: C.cardText, fontFamily: SANS, fontWeight: 600, fontSize: size, padding: `${size * 0.32}px ${size * 0.62}px`, borderRadius: size * 0.32, boxShadow: "0 22px 40px rgba(0,0,0,0.28), inset 0 1px 0 rgba(255,255,255,0.08)", whiteSpace: "nowrap" }}>
      {icon ? <Icon name={icon} size={size * 0.95} color={C.cardText} /> : null}
      {text}
    </div>
  </BlurIn>
);

/** Text typed between two seconds. */
export const typed = (text: string, t: number, from: number, to: number) => {
  const n = Math.round(interpolate(t, [from, to], [0, text.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  return text.slice(0, n);
};

/** A dashed line drawn from start to end over `dur` seconds. */
export const Dashed: React.FC<{ d: string; at: number; dur?: number; w: number; h: number; style?: React.CSSProperties; color?: string }> = ({ d, at, dur = 0.6, w, h, style, color = C.ink }) => {
  const p = prog(useTime(), at, dur);
  return (
    <svg width={w} height={h} style={{ position: "absolute", overflow: "visible", ...style }}>
      <defs>
        <mask id={`m${d.length}${w}`}>
          <path d={d} stroke="white" strokeWidth={8} fill="none" pathLength={1} strokeDasharray={`${p} 1`} />
        </mask>
      </defs>
      <path d={d} stroke={color} strokeWidth={2.5} fill="none" strokeDasharray="7 7" mask={`url(#m${d.length}${w})`} />
    </svg>
  );
};
