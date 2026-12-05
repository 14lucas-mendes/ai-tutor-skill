import React from "react";
import { C, Caption, FONT, Kicker, Reveal, Title, text, useProgress, type SceneComponentProps } from "../style";

/** Opening card: kicker, big title, accent line and the subtitle. */
export const TitleScene: React.FC<SceneComponentProps> = ({ scene, theme, lessonTitle }) => {
  const title = text(scene.scene.title);
  const subtitle = text(scene.scene.subtitle);
  const line = useProgress(0.9, 1.6);
  return (
    <>
      <Kicker text={theme.label.toUpperCase()} at={0.2} x={96} y={234} />
      <Title text={title} at={0.4} size={64} x={94} y={270} width={1090} />
      <div style={{ position: "absolute", left: 96, top: 392, width: 140 * line, height: 2, background: `linear-gradient(90deg, ${theme.accent}, transparent)` }} />
      <Reveal at={1.2} style={{ position: "absolute", left: 96, top: 420, width: 760, fontFamily: FONT, fontSize: 20, lineHeight: 1.6, color: C.muted }}>
        {subtitle}
      </Reveal>
      <Caption lines={[theme.label, lessonTitle]} at={1.5} />
    </>
  );
};
