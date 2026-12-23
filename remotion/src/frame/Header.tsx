import React from "react";
import { C, FONT_TEXT, TYPE, useLabel } from "../style";
import { HEADER } from "./geometry";
import { IconCode } from "./icons";
import { plain } from "./text";

/** Up to this many scenes the header shows one dot per scene; above it, only the scene count. */
export const MAX_DOTS = 12;

/** Brand and path on the left, the lesson title in the middle, the scene count on the right. No clock. */
export const Header: React.FC<{ title: string; path: string[]; current: number; total: number }> = ({ title, path, current, total }) => {
  const label = useLabel();
  return (
    <div style={{
      position: "absolute", left: HEADER.x, top: HEADER.y, width: HEADER.w, height: HEADER.h, boxSizing: "border-box",
      padding: "0 40px", display: "flex", alignItems: "center", gap: 32, background: C.panel,
      borderBottom: `1px solid ${C.border}`, fontFamily: FONT_TEXT,
    }}>
      <div style={{ flex: 1, minWidth: 0, display: "flex", alignItems: "center", gap: 14, fontSize: 24, whiteSpace: "nowrap" }}>
        <IconCode color={C.blueSoft} size={28} />
        <span style={{ color: C.text, fontWeight: 700 }}>ai-tutor</span>
        <span style={{ color: C.muted, overflow: "hidden", textOverflow: "ellipsis" }}>{path.join(" › ")}</span>
      </div>
      <div style={{ flexShrink: 1, minWidth: 0, maxWidth: 760, fontSize: TYPE.header.size, fontWeight: TYPE.header.weight, color: C.text, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
        {plain(title)}
      </div>
      <div style={{ flex: 1, minWidth: 0, display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 18, whiteSpace: "nowrap" }}>
        <span style={{ fontSize: TYPE.label.size, color: C.muted }}>{label("scene_count", { n: current + 1, total })}</span>
        {total <= MAX_DOTS ? (
          <div style={{ display: "flex", gap: 10 }}>
            {Array.from({ length: total }, (_, index) => (
              <span key={index} style={{
                width: 12, height: 12, borderRadius: 6,
                background: index < current ? C.purple : index === current ? C.amber : C.border,
              }} />
            ))}
          </div>
        ) : null}
      </div>
    </div>
  );
};
