import React from "react";
import { C, PAD, StageWindow, TerminalView, TYPE, scheduleTerminal, text, useSceneTime, type SceneComponentProps } from "../style";

const LINE_H = 38;

/** The terminal fills the stage: commands typed by 75% of the speech, output at once, `clear_terminal` wipes it. */
export const TerminalScene: React.FC<SceneComponentProps> = ({ scene, stage }) => {
  const now = useSceneTime();
  const cwd = text(scene.scene.cwd, "~");
  const entries = scheduleTerminal(scene.steps);
  const capacity = Math.floor((stage.h - 56 - 2 * PAD) / LINE_H);
  return (
    <StageWindow stage={stage} title={`terminal · ${cwd}`} background={C.terminal}>
      <div style={{ padding: `${PAD}px ${PAD}px` }}>
        <TerminalView entries={entries} steps={scene.steps} now={now} cwd={cwd} capacity={capacity} fontSize={TYPE.terminal.size} lineHeight={LINE_H} />
      </div>
    </StageWindow>
  );
};
