import React from "react";
import { Composition } from "remotion";
import { TOTAL_SECONDS, Trailer } from "./Trailer";

const FPS = 30;

export const Root: React.FC = () => (
  <Composition id="Trailer" component={Trailer} durationInFrames={Math.round(TOTAL_SECONDS * FPS)} fps={FPS} width={1920} height={1080} />
);
