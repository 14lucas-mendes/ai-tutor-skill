import React from "react";
import { C, FONT_TEXT, TONE, TYPE, type Tone } from "../style";
import { BAND } from "./geometry";
import { IconVoice } from "./icons";
import { plain } from "./text";

export type Key = { text: string; mark?: string; tone?: Tone };

/** The key sentence of the scene (never the narration), with its marked piece in the color of its meaning. */
export const Band: React.FC<{ keyText: Key; opacity: number }> = ({ keyText, opacity }) => {
  const text = plain(keyText.text);
  const mark = keyText.mark ? plain(keyText.mark) : "";
  const at = mark ? text.indexOf(mark) : -1;
  const color = TONE[keyText.tone ?? "interface"] ?? C.blue;
  return (
    <div style={{
      position: "absolute", left: BAND.x, top: BAND.y, width: BAND.w, height: BAND.h, boxSizing: "border-box",
      display: "flex", alignItems: "center", gap: 24, padding: "0 32px", background: C.panel,
      border: `1px solid ${C.border}`, borderRadius: 22, fontFamily: FONT_TEXT,
    }}>
      <div style={{ width: 52, height: 52, borderRadius: 26, border: `1px solid ${C.border}`, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
        <IconVoice color={C.blueSoft} size={26} />
      </div>
      <div style={{ opacity, fontSize: TYPE.band.size, fontWeight: TYPE.band.weight, color: C.text, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
        {at < 0 ? text : (
          <>
            {text.slice(0, at)}
            <span style={{ fontWeight: TYPE.band.mark, color }}>{mark}</span>
            {text.slice(at + mark.length)}
          </>
        )}
      </div>
    </div>
  );
};
