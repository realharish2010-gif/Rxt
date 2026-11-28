import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig, Easing } from "remotion";
import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";
import { COLORS, SAFE, WIDTH } from "./config";

// Fonts are Google Fonts (OFL) files bundled in public/fonts so renders work offline.
loadFont({ family: "Archivo Black", url: staticFile("fonts/ArchivoBlack-400.woff2"), weight: "400" });
loadFont({ family: "Inter", url: staticFile("fonts/Inter-var.woff2"), weight: "100 900" });
export const HEAVY = "'Archivo Black', sans-serif";
export const UI = "Inter, sans-serif";

/** Springy entrance with slight overshoot. */
export const usePop = (delay = 0, cfg: { damping?: number; stiffness?: number; mass?: number } = {}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delay, fps, config: { damping: 11, stiffness: 170, mass: 0.7, ...cfg } });
};
export const pop = (frame: number, fps: number, delay = 0, cfg: { damping?: number; stiffness?: number; mass?: number } = {}) =>
  spring({ frame: frame - delay, fps, config: { damping: 11, stiffness: 170, mass: 0.7, ...cfg } });

export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
export const lerp = (f: number, i: number[], o: number[], ease?: (t: number) => number) =>
  interpolate(f, i, o, { ...clamp, easing: ease });
export { Easing };

/** Unique, url()-safe SVG id prefix */
export const useSvgId = (name: string) => name + React.useId().replace(/[^a-zA-Z0-9]/g, "");

/** Idle squash & stretch + bob. Returns transform values. */
export const idle = (frame: number, phase = 0, speed = 1, amp = 1) => {
  const t = (frame * speed) / 30 * Math.PI * 2 * 0.9 + phase; // ~0.9Hz
  const s = Math.sin(t);
  return {
    sx: 1 + 0.035 * amp * s,
    sy: 1 - 0.035 * amp * s,
    y: -14 * amp * Math.max(0, Math.sin(t + Math.PI / 2)),
  };
};

/** Blink: returns 0..1 eye openness. */
export const blink = (frame: number, offset = 0, every = 70) => {
  const f = (frame + offset) % every;
  if (f < 3) return 1 - f / 3 * 0.95;
  if (f < 6) return 0.05 + (f - 3) / 3 * 0.95;
  return 1;
};

// ─── Backgrounds ──────────────────────────────────────────
export const PastelBg: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  const frame = useCurrentFrame();
  const a = 160 + Math.sin(frame / 40) * 8;
  return (
    <div style={{ position: "absolute", inset: 0, background: `linear-gradient(${a}deg, ${COLORS.cream} 0%, #F8EAE2 50%, ${COLORS.blush} 100%)`, overflow: "hidden" }}>
      {/* soft floating dots for constant subtle motion */}
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <div key={i} style={{
          position: "absolute", width: 260 + i * 40, height: 260 + i * 40, borderRadius: "50%",
          left: (i * 197) % 1000 - 100, top: ((i * 331 + frame * (0.6 + i * 0.15)) % 2200) - 200,
          background: i % 2 ? "rgba(255,255,255,0.35)" : "rgba(212,165,55,0.08)", filter: "blur(30px)",
        }} />
      ))}
      {children}
    </div>
  );
};

// ─── Motion blur ──────────────────────────────────────────
/** Fake motion blur: CSS blur + horizontally stretched ghost duplicate. amount 0..1 */
export const MotionBlur: React.FC<{ amount: number; dir?: 1 | -1; children: React.ReactNode }> = ({ amount, dir = 1, children }) => {
  if (amount < 0.02) return <>{children}</>;
  return (
    <>
      <div style={{ position: "absolute", inset: 0, transform: `translateX(${-dir * amount * 140}px) scaleX(${1 + amount * 0.9})`, filter: `blur(${amount * 34}px)`, opacity: 0.55 * amount }}>
        {children}
      </div>
      <div style={{ position: "absolute", inset: 0, filter: `blur(${amount * 10}px)`, transform: `scaleX(${1 + amount * 0.25})` }}>{children}</div>
    </>
  );
};

/** Scene wrapper: whip-pans content in from the right and out to the left. */
export const Whip: React.FC<{ dur: number; inFrames?: number; outFrames?: number; noIn?: boolean; noOut?: boolean; children: React.ReactNode }> = ({ dur, inFrames = 7, outFrames = 5, noIn, noOut, children }) => {
  const frame = useCurrentFrame();
  let x = 0, blurAmt = 0;
  if (!noIn && frame < inFrames) {
    const t = frame / inFrames;
    const e = Easing.out(Easing.cubic)(t);
    x = (1 - e) * WIDTH * 0.9;
    blurAmt = 1 - e;
  }
  if (!noOut && frame > dur - outFrames) {
    const t = (frame - (dur - outFrames)) / outFrames;
    const e = Easing.in(Easing.cubic)(t);
    x = -e * WIDTH * 0.9;
    blurAmt = e;
  }
  return (
    <div style={{ position: "absolute", inset: 0, transform: `translateX(${x}px)` }}>
      <MotionBlur amount={blurAmt}>{children}</MotionBlur>
    </div>
  );
};

// ─── Caption with marker swipe ────────────────────────────
export const Caption: React.FC<{ text: string; hl?: string[]; delay?: number; color?: string; size?: number; bottom?: number }> = ({
  text, hl = [], delay = 0, color = COLORS.black, size = 92, bottom = SAFE.bottom + 70,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = text.split(" ");
  return (
    <div style={{
      position: "absolute", left: SAFE.side, right: SAFE.side, bottom, display: "flex", flexWrap: "wrap",
      justifyContent: "center", alignItems: "baseline", columnGap: size * 0.26, rowGap: size * 0.08,
      fontFamily: HEAVY, fontSize: size, lineHeight: 1.08, color, letterSpacing: -1.5, textAlign: "center",
    }}>
      {words.map((w, i) => {
        const p = pop(frame, fps, delay + i * 5);
        const isHl = hl.includes(w);
        const m = isHl ? spring({ frame: frame - delay - words.length * 5 - 4, fps, config: { damping: 18, stiffness: 140 } }) : 0;
        return (
          <span key={i} style={{ position: "relative", display: "inline-block", transform: `translateY(${(1 - p) * 60}px) scale(${0.6 + 0.4 * p})`, opacity: Math.min(1, p * 1.5) }}>
            {isHl && (
              <span style={{
                position: "absolute", left: -14, right: -14, top: "18%", bottom: "4%", background: COLORS.marker,
                borderRadius: 14, transform: `scaleX(${m}) rotate(-2deg) skewX(-8deg)`, transformOrigin: "left center", zIndex: 0,
              }} />
            )}
            <span style={{ position: "relative", zIndex: 1 }}>{w}</span>
          </span>
        );
      })}
    </div>
  );
};

/** Small UI chip (clean sans) */
export const Chip: React.FC<{ children: React.ReactNode; bg?: string; color?: string; size?: number; style?: React.CSSProperties }> = ({ children, bg = "#fff", color = COLORS.black, size = 38, style }) => (
  <div style={{
    display: "inline-flex", alignItems: "center", gap: 12, padding: `${size * 0.4}px ${size * 0.7}px`, borderRadius: 999,
    background: bg, color, fontFamily: UI, fontWeight: 800, fontSize: size, letterSpacing: -0.3,
    boxShadow: "0 14px 30px rgba(60,30,20,0.14), inset 0 -4px 0 rgba(0,0,0,0.06)", whiteSpace: "nowrap", ...style,
  }}>{children}</div>
);

export const Watermark: React.FC<{ color?: string }> = ({ color = COLORS.black }) => (
  <div style={{ position: "absolute", top: SAFE.top + 10, right: SAFE.side, fontFamily: HEAVY, fontSize: 40, color, opacity: 0.35, letterSpacing: -1 }}>
    R<span style={{ color: COLORS.gold, opacity: 1 }}>x</span>T
  </div>
);

/** Soft ground shadow under a character */
export const Shadow: React.FC<{ w: number; squash?: number; opacity?: number }> = ({ w, squash = 1, opacity = 0.18 }) => (
  <div style={{ width: w * squash, height: w * 0.16, borderRadius: "50%", background: `rgba(80,40,30,${opacity})`, filter: "blur(10px)", margin: "0 auto" }} />
);
