import React from "react";
import { Audio, Sequence, interpolate, staticFile, useVideoConfig } from "remotion";
import type { Effect } from "./film";

// The WAVs come from scripts/story_sound.py, all with the same peak; how loud each one plays is set here,
// always well under the voice (which Python brings to -16 LUFS).
const MUSIC = 0.05;
const VOLUME: Record<string, number> = { pop: 0.12, tick: 0.07, bell: 0.11, whoosh: 0.1 };

export const Sounds: React.FC<{ effects: Effect[]; music: boolean; duration: number }> = ({ effects, music, duration }) => {
  const { fps } = useVideoConfig();
  return (
    <>
      {effects.map(({ name, t }, index) => {
        const from = Math.round(t * fps);
        return from >= duration ? null : (
          <Sequence key={index} from={from} durationInFrames={2 * fps} layout="none" name={name}>
            <Audio src={staticFile(`sounds/${name}.wav`)} volume={VOLUME[name] ?? 0} />
          </Sequence>
        );
      })}
      {music ? (
        <Audio
          src={staticFile("sounds/music.wav")}
          loop
          loopVolumeCurveBehavior="extend"
          volume={(frame) =>
            MUSIC * interpolate(frame, [0, 2 * fps, Math.max(2 * fps + 1, duration - 3 * fps), Math.max(2 * fps + 2, duration)], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
          }
        />
      ) : null}
    </>
  );
};
