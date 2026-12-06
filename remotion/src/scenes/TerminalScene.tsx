import React from "react";
import { Heading, Panel, TerminalView, scheduleTerminal, text, useSceneTime, type SceneComponentProps } from "../style";

const LINE_H = 28;
const HEIGHT = 500;

/** A full-width terminal: commands typed by 75% of the speech, output at once, `clear_terminal` wipes it. */
export const TerminalScene: React.FC<SceneComponentProps> = ({ scene, theme }) => {
  const now = useSceneTime();
  const cwd = text(scene.scene.cwd, "~");
  const entries = scheduleTerminal(scene.steps);
  const capacity = Math.floor((HEIGHT - 34 - 36) / LINE_H);
  return (
    <>
      <Heading title={text(scene.scene.title)} />
      <Panel x={60} y={170} w={1160} h={HEIGHT} title={cwd} at={0.2} accent={theme.accent}>
        <div style={{ padding: "18px 24px" }}>
          <TerminalView entries={entries} steps={scene.steps} now={now} cwd={cwd} capacity={capacity} fontSize={17} lineHeight={LINE_H} />
        </div>
      </Panel>
    </>
  );
};
