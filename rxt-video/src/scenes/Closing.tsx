import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { CAPTIONS, COLORS, COPY, SCENES } from "../config";
import { Caption, Easing, HEAVY, lerp, PastelBg, pop, UI, Whip } from "../lib";
import { Coin } from "../characters/Coin";
import { Piggy } from "../characters/Piggy";
import { Tv } from "../characters/Tv";
import { PriceTag } from "../characters/PriceTag";
import { AppIcon } from "../characters/AppIcon";

// ─── Ledger: characters clear out, summary card ───────────
export const Ledger: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const minis = [
    <Coin key="c" size={150} face mouth="grin" />,
    <Piggy key="p" size={190} eyes="open" mouth="smile" />,
    <Tv key="t" width={150} screen="#E5383B" name="FLIX" mouth="grin" />,
    <PriceTag key="g" width={120} label="$20" eyes="smug" mouth="smug" />,
    <AppIcon key="a" size={150} mouth="smile" />,
  ];
  const card = pop(frame, fps, 24, { damping: 12, stiffness: 120 });
  const total = Math.round(lerp(frame, [76, 100], [0, 532], Easing.out(Easing.cubic)));
  const totalPop = pop(frame, fps, 100, { damping: 8, stiffness: 220 });
  return (
    <AbsoluteFill>
      <PastelBg />
      <Whip dur={SCENES.ledger.dur}>
        {/* the cast lines up, then gets flung out */}
        {minis.map((m, i) => {
          const inP = pop(frame, fps, i * 3);
          const out = lerp(frame, [12 + i * 3, 26 + i * 3], [0, 1], Easing.in(Easing.back(1.6)));
          if (out >= 1) return null;
          const x = 120 + i * 210;
          return <div key={i} style={{ position: "absolute", left: x - 100, width: 200, top: 860, display: "flex", justifyContent: "center", alignItems: "flex-end", height: 200,
            transform: `translate(${(i - 2) * out * 300}px, ${-out * 1300}px) rotate(${(i - 2) * out * 60}deg) scale(${inP})` }}>{m}</div>;
        })}
        {/* summary card */}
        <div style={{ position: "absolute", left: 90, right: 90, top: 400, transform: `translateY(${(1 - card) * 1200}px) rotate(${(1 - card) * 8}deg)`,
          background: "#fff", borderRadius: 48, padding: "48px 56px", boxShadow: "0 40px 90px rgba(80,40,30,0.18)", fontFamily: UI }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ fontFamily: HEAVY, fontSize: 52, color: COLORS.green, letterSpacing: -1 }}>{COPY.ledgerTitle}</div>
            <div style={{ fontFamily: HEAVY, fontSize: 30, background: COLORS.green, color: COLORS.gold, padding: "8px 18px", borderRadius: 14 }}>RxT</div>
          </div>
          <div style={{ height: 3, background: "#eee8dc", margin: "28px 0 12px" }} />
          {COPY.ledger.map((r, i) => {
            const p = pop(frame, fps, 32 + i * 8);
            return (
              <div key={r.label} style={{ display: "flex", alignItems: "center", gap: 18, padding: "18px 0", fontSize: 40, transform: `translateX(${(1 - p) * 120}px)`, opacity: Math.min(1, p * 1.4) }}>
                <div style={{ width: 22, height: 22, borderRadius: 11, background: [COLORS.gold, COLORS.red, "#E5383B", "#2A9D8F"][i] }} />
                <span style={{ fontWeight: 600, color: "#3d3830", whiteSpace: "nowrap" }}>{r.label}</span>
                <span style={{ flex: 1, borderBottom: "4px dotted #d9d0c0", transform: "translateY(10px)" }} />
                <span style={{ fontWeight: 800, color: COLORS.black }}>${r.value}</span>
              </div>
            );
          })}
          <div style={{ height: 4, background: COLORS.black, margin: "18px 0 22px", transformOrigin: "left", transform: `scaleX(${lerp(frame, [66, 78], [0, 1], Easing.out(Easing.cubic))})` }} />
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span style={{ fontWeight: 800, fontSize: 44, color: COLORS.green }}>Total / year</span>
            <span style={{ fontFamily: HEAVY, fontSize: 96, color: COLORS.red, transform: `scale(${frame >= 100 ? 0.85 + 0.15 * totalPop : 1})`, display: "inline-block", letterSpacing: -2 }}>${total}</span>
          </div>
        </div>
        <Caption text={CAPTIONS.ledger.text} hl={CAPTIONS.ledger.hl} delay={30} />
      </Whip>
    </AbsoluteFill>
  );
};

// ─── Big total on radial glow ─────────────────────────────
export const Total: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const land = pop(frame, fps, 0, { damping: 8, stiffness: 200 });
  const glow = 0.85 + 0.15 * Math.sin(frame / 6);
  const tag = pop(frame, fps, 10);
  return (
    <AbsoluteFill style={{ background: COLORS.cream, overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 540 - 700, top: 860 - 700, width: 1400, height: 1400, borderRadius: "50%",
        background: `radial-gradient(circle, rgba(242,201,76,${0.75 * glow}) 0%, rgba(247,218,211,0.6) 40%, rgba(246,241,231,0) 70%)`, transform: `scale(${0.6 + 0.4 * land})` }} />
      {/* coins drifting away = "gone" */}
      {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => {
        const a = (i / 8) * Math.PI * 2 + 0.3;
        const t = Math.max(0, frame - 4 - (i % 3) * 3);
        const r = 200 + t * 11;
        return <div key={i} style={{ position: "absolute", left: 540 + Math.cos(a) * r - 45, top: 860 + Math.sin(a) * r * 0.9 - 45, opacity: lerp(t, [0, 4, 40, 60], [0, 1, 0.8, 0]) }}>
          <Coin size={90} spin={Math.cos(t / 3 + i)} />
        </div>;
      })}
      <div style={{ position: "absolute", left: 0, right: 0, top: 860 - 190, textAlign: "center", fontFamily: HEAVY, fontSize: 280, lineHeight: 1.2, color: COLORS.black, letterSpacing: -8,
        transform: `scale(${0.5 + 0.5 * land})` }}>{COPY.finalTotal}</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 1040, display: "flex", justifyContent: "center" }}>
        <div style={{ transform: `scale(${tag}) rotate(-3deg)`, background: COLORS.green, color: COLORS.gold, fontFamily: HEAVY, fontSize: 56, padding: "10px 34px", borderRadius: 999 }}>/year</div>
      </div>
      <Caption text={CAPTIONS.total.text} hl={CAPTIONS.total.hl} delay={8} />
    </AbsoluteFill>
  );
};

// ─── RxT logo lockup ──────────────────────────────────────
export const Logo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const line = lerp(frame, [2, 30], [0, 1], Easing.inOut(Easing.cubic));
  const tagIn = pop(frame, fps, 6);
  const mark = pop(frame, fps, 28, { damping: 9, stiffness: 160 });
  const word = pop(frame, fps, 34, { damping: 10 });
  const sub = pop(frame, fps, 44);
  const shine = lerp(frame, [50, 72], [-300, 900]);
  const ecg = "M0 60 L180 60 L210 60 L235 10 L265 120 L295 0 L320 60 L420 60 L470 40 L520 50 L580 -10 L640 -40";
  const pathLen = 1100;
  const tagWords = COPY.tagline.split(" ");
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 45%, #145C44 0%, ${COLORS.green} 60%, #072A20 100%)`, overflow: "hidden" }}>
      {/* tagline */}
      <div style={{ position: "absolute", left: 70, right: 70, top: 420, display: "flex", flexWrap: "wrap", justifyContent: "center", columnGap: 22, fontFamily: HEAVY, fontSize: 82, lineHeight: 1.1, color: COLORS.cream, letterSpacing: -1.5, textAlign: "center" }}>
        {tagWords.map((w, i) => {
          const p = pop(frame, fps, 6 + i * 5);
          return <span key={i} style={{ display: "inline-block", transform: `translateY(${(1 - p) * 50}px) scale(${0.6 + 0.4 * p})`, opacity: Math.min(1, p * 1.5), color: i === tagWords.length - 1 ? COLORS.goldBright : COLORS.cream }}>{w}</span>;
        })}
      </div>
      {/* ECG → growth line */}
      <svg width={1080} height={300} viewBox="-220 -120 1080 300" style={{ position: "absolute", left: 0, top: 690, opacity: tagIn }}>
        <path d={ecg} fill="none" stroke={COLORS.gold} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={pathLen} strokeDashoffset={pathLen * (1 - line)} />
        {line > 0.97 && <path d="M600 -48 L640 -40 L626 -2" fill="none" stroke={COLORS.gold} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" />}
      </svg>
      {/* lockup */}
      <div style={{ position: "absolute", left: 0, right: 0, top: 1000, display: "flex", justifyContent: "center", alignItems: "center", gap: 34 }}>
        <div style={{ width: 190, height: 190, borderRadius: 54, background: `linear-gradient(145deg, ${COLORS.goldBright}, ${COLORS.gold} 55%, #9C7419)`, boxShadow: "0 20px 50px rgba(0,0,0,0.35), inset 0 -8px 0 rgba(0,0,0,0.15)",
          display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${mark}) rotate(${(1 - mark) * -90}deg)`, position: "relative", overflow: "hidden" }}>
          <svg width={120} height={120} viewBox="-60 -60 120 120">
            <path d="M-14 -46 h28 v32 h32 v28 h-32 v32 h-28 v-32 h-32 v-28 h32 Z" fill={COLORS.green} />
            <text x={0} y={14} textAnchor="middle" fontFamily={HEAVY} fontSize={40} fill={COLORS.goldBright}>$</text>
          </svg>
          <div style={{ position: "absolute", top: -40, bottom: -40, width: 60, left: shine, background: "rgba(255,255,255,0.5)", transform: "rotate(20deg)", filter: "blur(6px)" }} />
        </div>
        <div style={{ fontFamily: HEAVY, fontSize: 220, color: COLORS.cream, letterSpacing: -6, lineHeight: 1, transform: `translateX(${(1 - word) * 120}px) scale(${0.7 + 0.3 * word})`, opacity: Math.min(1, word * 1.5) }}>
          R<span style={{ color: COLORS.goldBright }}>x</span>T
        </div>
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 1270, textAlign: "center", fontFamily: UI, fontWeight: 700, fontSize: 44, letterSpacing: 6, textTransform: "uppercase", color: COLORS.gold,
        transform: `translateY(${(1 - sub) * 40}px)`, opacity: Math.min(1, sub * 1.3) }}>{COPY.brandSub}</div>
    </AbsoluteFill>
  );
};
