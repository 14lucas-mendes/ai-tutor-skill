import React from "react";
import { MAX_SLIDE, C, FONT_CODE, FONT_TEXT, RADIUS, TYPE } from "./tokens";
import { useEnterMotion } from "./motion";
import type { Box } from "./types";

// Pieces drawn on the stage of the frame, in px of 1080p. Every piece enters once and stays still.

/** Height of a window's tab bar. */
export const TAB_H = 56;
/** Inner margin of a window. */
export const PAD = 40;

/** Text where `backticked` parts are code: Geist Mono on a quiet chip, never a meaning color. */
export const Rich: React.FC<{ text: string }> = ({ text }) => (
  <>
    {text.split("`").map((part, index) =>
      index % 2 === 1 ? (
        <span key={index} style={{ fontFamily: FONT_CODE, fontWeight: 500, fontSize: "0.86em", background: "rgba(230,235,245,0.07)", border: `1px solid ${C.border}`, borderRadius: 8, padding: "0 0.25em" }}>
          {part}
        </span>
      ) : (
        <span key={index}>{part}</span>
      ),
    )}
  </>
);

/** Fades in and slides up `dy` px (at most MAX_SLIDE), with the entrance token. */
export const Enter: React.FC<{ at: number; dy?: number; style?: React.CSSProperties; children?: React.ReactNode }> = ({ at, dy = 16, style, children }) => {
  const p = useEnterMotion(at);
  return <div style={{ ...style, opacity: p, transform: `translateY(${(1 - p) * Math.min(dy, MAX_SLIDE)}px)` }}>{children}</div>;
};

/**
 * The window that fills the stage: a tab with an icon and a name, then the content. It is part of the
 * scene, so it fades with it; it does not slide.
 */
export const StageWindow: React.FC<{ stage: Box; title: React.ReactNode; icon?: React.ReactNode; tag?: React.ReactNode; background?: string; children?: React.ReactNode }> = ({ stage, title, icon, tag, background = C.stage, children }) => (
  <div style={{
    position: "absolute", left: 0, top: 0, width: stage.w, height: stage.h, boxSizing: "border-box", overflow: "hidden",
    background, border: `1px solid ${C.border}`, borderRadius: RADIUS.panel, fontFamily: FONT_TEXT, color: C.text,
  }}>
    <div style={{ height: TAB_H, display: "flex", alignItems: "center", gap: 12, padding: "0 24px", borderBottom: `1px solid ${C.border}`, background: C.panel }}>
      {icon}
      {typeof title === "string" ? <span style={{ fontFamily: FONT_CODE, fontSize: TYPE.label.size, color: C.muted }}>{title}</span> : title}
      <span style={{ marginLeft: "auto" }}>{tag}</span>
    </div>
    <div style={{ position: "absolute", left: 0, top: TAB_H, width: stage.w, height: stage.h - TAB_H }}>{children}</div>
  </div>
);

/** A card on the stage. `edge` colours its border (a meaning color, or a quiet one). */
export const StageCard: React.FC<{ at: number; style?: React.CSSProperties; edge?: string; children?: React.ReactNode }> = ({ at, style, edge, children }) => (
  <Enter at={at} style={{
    position: "absolute", boxSizing: "border-box", borderRadius: RADIUS.card, background: C.panel,
    border: `${edge ? 2 : 1}px solid ${edge ?? C.border}`, ...style,
  }}>
    {children}
  </Enter>
);
