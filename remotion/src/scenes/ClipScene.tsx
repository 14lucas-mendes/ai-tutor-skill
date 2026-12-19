import React from "react";
import { Freeze, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { C, RADIUS, text, type SceneComponentProps } from "../style";

/**
 * A fixed clip shipped with the skill (public/clips, rendered once, for example in Blender), inside the
 * stage. It plays muted from the scene start and holds its last frame while the narration goes on.
 */
export const ClipScene: React.FC<SceneComponentProps> = ({ scene, stage }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const file = text(scene.scene.clip);
  const seconds = typeof scene.scene.clip_seconds === "number" ? scene.scene.clip_seconds : 0;
  const last = Math.max(0, Math.floor(seconds * fps) - 1);
  const video = (
    <OffthreadVideo muted src={staticFile(`clips/${file}`)} style={{ width: stage.w, height: stage.h, objectFit: "contain" }} />
  );
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: stage.w, height: stage.h, overflow: "hidden", background: C.stage, border: `1px solid ${C.border}`, borderRadius: RADIUS.panel, boxSizing: "border-box" }}>
      {frame < last ? video : <Freeze frame={last}>{video}</Freeze>}
    </div>
  );
};
