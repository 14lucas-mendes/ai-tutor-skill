import React from "react";
import { Audio, Sequence, interpolate, staticFile, useVideoConfig } from "remotion";
import type { StoryEvent } from "./world";

// The WAVs come from scripts/story_sound.py, all with the same peak; how loud each one plays is set here,
// always well under the voice (which Python brings to -16 LUFS).
const MUSIC = 0.05;
const EFFECTS: Partial<Record<string, { file: string; volume: number; after?: (event: StoryEvent) => number }[]>> = {
  enter: [{ file: "pop", volume: 0.16 }],
  move: [{ file: "tick", volume: 0.07 }],
  change: [{ file: "tick", volume: 0.09 }],
  feed: [{ file: "pop", volume: 0.16 }],
  deliver: [{ file: "bell", volume: 0.12 }, { file: "land", volume: 0.24, after: (event) => event.d - 0.08 }],
  go: [{ file: "whoosh", volume: 0.12 }],
};

export const Sounds: React.FC<{ events: StoryEvent[]; music: boolean; duration: number }> = ({ events, music, duration }) => {
  const { fps } = useVideoConfig();
  return (
    <>
      {events.flatMap((event, index) => {
        const effects = event.do === "mood" ? (event.mood === "idea" ? [{ file: "bell", volume: 0.12 }] : []) : (EFFECTS[event.do] ?? []);
        return effects.map(({ file, volume, ...effect }) => {
          const from = Math.round((event.t + ("after" in effect && effect.after ? effect.after(event) : 0)) * fps);
          return from >= duration ? null : (
            <Sequence key={`${index}-${file}`} from={from} durationInFrames={2 * fps} layout="none" name={`${event.do} ${file}`}>
              <Audio src={staticFile(`sounds/${file}.wav`)} volume={volume} />
            </Sequence>
          );
        });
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
