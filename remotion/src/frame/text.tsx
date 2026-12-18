import React from "react";
import { C, FONT_CODE } from "../style";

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

/** Text without backticks. */
export const plain = (text: string): string => text.split("`").join("");
