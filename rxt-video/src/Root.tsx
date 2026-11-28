import React from "react";
import { Composition } from "remotion";
import { FPS, HEIGHT, TOTAL_FRAMES, WIDTH } from "./config";
import { RxtIntro } from "./Video";

export const Root: React.FC = () => (
  <Composition id="RxtIntro" component={RxtIntro} durationInFrames={TOTAL_FRAMES} fps={FPS} width={WIDTH} height={HEIGHT} />
);
