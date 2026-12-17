import React from "react";
import { AbsoluteFill, Freeze, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { C, LAYOUT_H, LAYOUT_W, text, type SceneComponentProps } from "../style";

/**
 * A fixed clip shipped with the skill (public/clips, rendered once, for example in Blender).
 * It plays muted from the scene start and holds its last frame while the narration goes on.
 */
export const ClipScene: React.FC<SceneComponentProps> = ({ scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const file = text(scene.scene.clip);
  const seconds = typeof scene.scene.clip_seconds === "number" ? scene.scene.clip_seconds : 0;
  const last = Math.max(0, Math.floor(seconds * fps) - 1);
  const video = (
    <OffthreadVideo muted src={staticFile(`clips/${file}`)} style={{ width: LAYOUT_W, height: LAYOUT_H, objectFit: "contain" }} />
  );
  return (
    <AbsoluteFill style={{ background: C.bg }}>
      {frame < last ? video : <Freeze frame={last}>{video}</Freeze>}
    </AbsoluteFill>
  );
};
