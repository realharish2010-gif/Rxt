import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { CAPTIONS, COLORS, COPY, SCENES } from "../config";
import { Caption, Easing, HEAVY, lerp, pop, UI } from "../lib";

export const NUM_Y = 900;      // vertical centre of the big number
export const NUM_SIZE = 250;

const CheckupCard: React.FC = () => (
  <div style={{ width: 640, background: "#fff", borderRadius: 44, padding: "44px 48px", boxShadow: "0 40px 80px rgba(60,50,0,0.25)", fontFamily: UI }}>
    <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
      <div style={{ width: 64, height: 64, borderRadius: 20, background: COLORS.green, color: COLORS.gold, fontFamily: HEAVY, fontSize: 28, display: "flex", alignItems: "center", justifyContent: "center" }}>RxT</div>
      <div>
        <div style={{ fontWeight: 800, fontSize: 36, color: COLORS.black }}>{COPY.checkupCard.title}</div>
        <div style={{ fontWeight: 500, fontSize: 26, color: "#7a7468" }}>{COPY.checkupCard.subtitle}</div>
      </div>
    </div>
    <div style={{ height: 2, background: "#eee8dc", margin: "30px 0 20px" }} />
    {COPY.checkupCard.rows.map((r) => (
      <div key={r.label} style={{ display: "flex", justifyContent: "space-between", fontSize: 30, fontWeight: 500, color: "#4a453c", padding: "10px 0" }}>
        <span>{r.label}</span><span style={{ fontWeight: 800, color: COLORS.black }}>{r.value}</span>
      </div>
    ))}
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 22, background: COLORS.cream, borderRadius: 24, padding: "20px 26px" }}>
      <span style={{ fontSize: 30, fontWeight: 700, color: COLORS.green }}>Monthly total</span>
      <span style={{ fontFamily: HEAVY, fontSize: 56, color: COLORS.red }}>{COPY.checkupCard.total}</span>
    </div>
  </div>
);

/** Heavy number with optional horizontal smear (stretched ghost copies). */
export const BigNumber: React.FC<{ smear?: number; scale?: number; x?: number }> = ({ smear = 0, scale = 1, x = 0 }) => {
  const base: React.CSSProperties = {
    position: "absolute", left: 0, right: 0, top: NUM_Y - NUM_SIZE * 0.62, textAlign: "center", fontFamily: HEAVY,
    fontSize: NUM_SIZE, lineHeight: 1.2, color: COLORS.black, letterSpacing: -8,
  };
  return (
    <div style={{ position: "absolute", inset: 0, transform: `translateX(${x}px)` }}>
      {smear > 0.02 && [2.6, 1.7].map((sx, i) => (
        <div key={i} style={{ ...base, transform: `translateX(${smear * 260 * (i + 1)}px) scale(${scale * (1 + (sx - 1) * smear)}, ${scale})`, filter: `blur(${12 + smear * 30}px)`, opacity: 0.35 * smear }}>{COPY.bigNumber}</div>
      ))}
      <div style={{ ...base, transform: `scale(${scale * (1 + smear * 0.5)}, ${scale})`, filter: smear > 0.02 ? `blur(${smear * 18}px)` : undefined }}>{COPY.bigNumber}</div>
    </div>
  );
};

export const Intro: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = pop(frame, fps, 0, { damping: 10, stiffness: 140 });
  const grow = lerp(frame, [24, 38], [1, 1.5], Easing.in(Easing.cubic));
  // whip: card exits left, number arrives from right
  const whip = lerp(frame, [31, 39], [0, 1], Easing.in(Easing.quad));
  const cardX = -whip * 1500;
  const cardBlur = whip;
  const land = pop(frame, fps, 35, { damping: 9, stiffness: 190 });
  const numX = (1 - land) * 1300;
  const smear = frame < 35 ? 0 : Math.max(0, 1 - land) * 1.2 + lerp(frame, [35, 46], [0.6, 0]);
  const impactShake = frame >= 42 && frame < 51 ? Math.sin((frame - 42) * 2.5) * (51 - frame) * 1.6 : 0;
  return (
    <AbsoluteFill style={{ background: COLORS.acid, overflow: "hidden" }}>
      <div style={{ position: "absolute", inset: 0, transform: `translateY(${impactShake}px)` }}>
        {frame < 41 && (
          <div style={{ position: "absolute", left: 0, right: 0, top: 560, display: "flex", justifyContent: "center", transform: `translateX(${cardX}px) scale(${(0.4 + 0.6 * enter) * grow}, ${(0.4 + 0.6 * enter) * grow})`, filter: cardBlur > 0.02 ? `blur(${cardBlur * 22}px)` : undefined, opacity: Math.min(1, enter * 2) }}>
            <CheckupCard />
          </div>
        )}
        {frame >= 35 && <BigNumber x={numX} smear={Math.min(1, smear)} />}
      </div>
      {frame < 33 && <Caption text={CAPTIONS.intro.text} hl={CAPTIONS.intro.hl} delay={6} />}
    </AbsoluteFill>
  );
};

export const MonthRing: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rx = 420, ry = 540, cy = NUM_Y - 10;
  const sway = Math.sin(frame / 28) * 4;
  const breathe = 1 + Math.sin(frame / 9) * 0.012;
  const tag = pop(frame, fps, 4);
  const dur = SCENES.ring.dur;
  const outro = lerp(frame, [dur - 6, dur], [1, 0]);
  return (
    <AbsoluteFill style={{ background: COLORS.acid, overflow: "hidden" }}>
      <BigNumber scale={breathe} />
      {/* /month tag */}
      <div style={{ position: "absolute", left: 0, right: 0, top: NUM_Y + 120, display: "flex", justifyContent: "center" }}>
        <div style={{ transform: `scale(${tag}) rotate(${-4 + Math.sin(frame / 10) * 2}deg)`, background: COLORS.black, color: COLORS.acid, fontFamily: HEAVY, fontSize: 64, padding: "10px 34px", borderRadius: 999 }}>{COPY.perMonth}</div>
      </div>
      {COPY.months.map((m, i) => {
        const ang = ((i * 30 + 15 + sway) * Math.PI) / 180;
        const x = 540 + Math.sin(ang) * rx;
        const y = cy - Math.cos(ang) * ry;
        const p = pop(frame, fps, 6 + i * 4, { damping: 9, stiffness: 200 });
        const red = COPY.redMonths.includes(i);
        const pulse = red && frame > 70 ? 1 + 0.08 * Math.max(0, Math.sin((frame - 70) / 3.2)) : 1;
        return (
          <div key={m} style={{
            position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) scale(${p * pulse * outro}) rotate(${(i % 2 ? 1 : -1) * 5}deg)`,
            fontFamily: HEAVY, fontSize: 56, letterSpacing: -1, padding: "6px 22px", borderRadius: 18,
            color: red ? "#fff" : COLORS.black, background: red ? COLORS.red : "rgba(255,255,255,0.55)",
            boxShadow: red ? "0 10px 24px rgba(180,20,30,0.35)" : "none",
          }}>{m}</div>
        );
      })}
      <Caption text={CAPTIONS.ring.text} hl={CAPTIONS.ring.hl} delay={CAPTIONS.ring.at ?? 0} />
    </AbsoluteFill>
  );
};
