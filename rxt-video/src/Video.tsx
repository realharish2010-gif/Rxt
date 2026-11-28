import React from "react";
import { AbsoluteFill, Html5Audio, Sequence, staticFile, useCurrentFrame, interpolate } from "remotion";
import { COLORS, SCENES, SFX, TOTAL_FRAMES } from "./config";
import { Watermark } from "./lib";
import { Intro, MonthRing } from "./scenes/Opening";
import { AppOnce, Gym, Streaming, Trial, Where } from "./scenes/Characters";
import { Ledger, Logo, Total } from "./scenes/Closing";

const S: React.FC<{ k: keyof typeof SCENES; children: React.ReactNode }> = ({ k, children }) => (
  <Sequence from={SCENES[k].from} durationInFrames={SCENES[k].dur} name={k}>{children}</Sequence>
);

export const RxtIntro: React.FC = () => {
  const frame = useCurrentFrame();
  const inLogo = frame >= SCENES.logo.from;
  return (
    <AbsoluteFill style={{ background: COLORS.cream }}>
      <S k="intro"><Intro /></S>
      <S k="ring"><MonthRing /></S>
      <S k="where"><Where /></S>
      <S k="gym"><Gym /></S>
      <S k="streaming"><Streaming /></S>
      <S k="trial"><Trial /></S>
      <S k="app"><AppOnce /></S>
      <S k="ledger"><Ledger /></S>
      <S k="total"><Total /></S>
      <S k="logo"><Logo /></S>
      {!inLogo && <Watermark />}

      <Html5Audio src={staticFile("audio/music.wav")} volume={(f) => interpolate(f, [0, 10, TOTAL_FRAMES - 30, TOTAL_FRAMES], [0, 0.5, 0.5, 0], { extrapolateRight: "clamp" })} />
      {SFX.map((s, i) => (
        <Sequence key={i} from={Math.max(0, s.at)} durationInFrames={30} name={`sfx-${s.src}`}>
          <Html5Audio src={staticFile(`audio/${s.src}.wav`)} volume={(s.vol ?? 0.6) * 0.75} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
