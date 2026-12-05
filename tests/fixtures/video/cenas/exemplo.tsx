import React from "react";
import { C, Chip, FONT, Panel, Reveal, Title, type CustomSceneProps } from "../style";

const colorOf = (name: unknown): string => (typeof name === "string" && name in C ? (C as Record<string, string>)[name] : C.teal);

/** A small custom scene: the title, a panel with the step's text, and a chip that enters at the cue. */
export default function Scene({ scene, steps }: CustomSceneProps) {
  const props = (scene.props ?? {}) as Record<string, unknown>;
  const accent = colorOf(props.accent);
  const step = steps[0];
  const mark = (step.step.mark ?? {}) as { text?: string; at_s?: number };
  const markAt = step.start + (typeof mark.at_s === "number" ? mark.at_s : 0.6);
  return (
    <>
      <Title text={String(scene.title ?? "")} at={0.2} size={40} />
      <Panel x={160} y={250} w={960} h={200} title="cena livre" at={0.3} accent={accent}>
        <Reveal at={step.start + 0.4} dy={8} style={{ padding: "40px 36px", fontFamily: FONT, fontSize: 26, color: C.text }}>
          {step.say}
        </Reveal>
      </Panel>
      <Chip text={String(mark.text ?? "")} color={accent} at={markAt} style={{ left: 160, top: 480 }} />
    </>
  );
}
