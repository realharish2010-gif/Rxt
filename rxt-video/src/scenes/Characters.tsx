import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { CAPTIONS, COLORS, COPY, SCENES } from "../config";
import { blink, Caption, Chip, Easing, HEAVY, idle, lerp, PastelBg, pop, Shadow, Whip } from "../lib";
import { Coin } from "../characters/Coin";
import { Piggy } from "../characters/Piggy";
import { PriceTag } from "../characters/PriceTag";
import { Tv } from "../characters/Tv";
import { AppIcon } from "../characters/AppIcon";

/** Positioned, idling character with squash & stretch + ground shadow. */
const Actor: React.FC<{ x: number; y: number; w: number; enter: number; phase?: number; squash?: number; amp?: number; children: React.ReactNode; shadow?: boolean }> = ({ x, y, w, enter, phase = 0, squash = 0, amp = 1, children, shadow = true }) => {
  const frame = useCurrentFrame();
  const i = idle(frame, phase, 1, amp);
  const sy = i.sy * (1 - squash), sx = i.sx * (1 + squash * 0.8);
  return (
    <div style={{ position: "absolute", left: x - w / 2, top: y, width: w }}>
      <div style={{ transform: `translateY(${i.y * enter + (1 - enter) * 200}px) scale(${sx * enter}, ${sy * enter})`, transformOrigin: "50% 100%", display: "flex", justifyContent: "center" }}>
        {children}
      </div>
      {shadow && <div style={{ marginTop: -10, opacity: enter }}><Shadow w={w * 0.7} squash={1 + i.y / 160} /></div>}
    </div>
  );
};

/** Decaying squash pulse after each hit frame. */
const squashFrom = (frame: number, hits: number[]) =>
  hits.reduce((acc, h) => (frame >= h ? acc + 0.12 * Math.exp(-(frame - h) / 4) * Math.cos((frame - h) / 1.6) : acc), 0);

// ─── Where's it going? ────────────────────────────────────
export const Where: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = pop(frame, fps, 0, { damping: 9 });
  const winking = frame > 34 && frame < 52;
  return (
    <AbsoluteFill>
      <PastelBg />
      <Whip dur={SCENES.where.dur}>
        {/* coins escaping in arcs */}
        {[0, 1, 2, 3, 4, 5].map((i) => {
          const t0 = 8 + i * 6, t = frame - t0;
          if (t < 0) return null;
          const dir = i % 2 ? 1 : -1;
          const x = 540 + dir * (t * (9 + i * 1.5));
          const y = 760 - t * 26 + t * t * 0.45;
          return <div key={i} style={{ position: "absolute", left: x - 55, top: y, opacity: lerp(t, [30, 40], [1, 0]) }}>
            <Coin size={110} spin={Math.cos(t / 2.2)} />
          </div>;
        })}
        <Actor x={540} y={560} w={460} enter={enter}>
          <Coin size={460} face eyes={winking ? "wink" : "open"} mouth={winking ? "grin" : "smile"} open={blink(frame, 10)} look={Math.sin(frame / 14) * 8} spin={1} />
        </Actor>
        {winking && <div style={{ position: "absolute", left: 800, top: 520, fontSize: 90, transform: `scale(${pop(frame, fps, 35)}) rotate(15deg)`, fontFamily: HEAVY, color: COLORS.gold }}>✦</div>}
        <Caption text={CAPTIONS.where.text} hl={CAPTIONS.where.hl} delay={4} />
      </Whip>
    </AbsoluteFill>
  );
};

// ─── The gym you forgot (sleeping piggy, coins wake it) ───
const HITS = [60, 72, 84];
export const Gym: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = pop(frame, fps, 0, { damping: 10 });
  const awake = frame >= HITS[0];
  const shock = awake && frame < 100;
  const squash = squashFrom(frame, HITS);
  const jump = awake ? -lerp(frame, [60, 66, 76], [0, 90, 0], Easing.out(Easing.quad)) : 0;
  const pigTop = 760;
  const slotY = pigTop + 70;
  return (
    <AbsoluteFill>
      <PastelBg />
      <Whip dur={SCENES.gym.dur}>
        {/* chips */}
        <div style={{ position: "absolute", top: 330, left: 0, right: 0, display: "flex", flexDirection: "column", alignItems: "center", gap: 22 }}>
          <div style={{ transform: `scale(${pop(frame, fps, 8)}) rotate(-3deg)` }}><Chip bg={COLORS.green} color={COLORS.cream} size={46}>{COPY.gymTag}</Chip></div>
          <div style={{ transform: `scale(${pop(frame, fps, 14)}) rotate(2deg)` }}><Chip size={36}>{COPY.lastVisit}</Chip></div>
        </div>
        {/* zzz */}
        {!awake && [0, 1, 2].map((i) => {
          const t = (frame + i * 14) % 42;
          return <div key={i} style={{ position: "absolute", left: 700 + t * 2.2 + i * 10, top: 760 - t * 4.5, fontFamily: HEAVY, fontSize: 50 + t * 0.9, color: COLORS.green, opacity: lerp(t, [0, 8, 34, 42], [0, 1, 1, 0]), transform: `rotate(${-10 + t / 2}deg)` }}>z</div>;
        })}
        {shock && <div style={{ position: "absolute", left: 770, top: 640, fontFamily: HEAVY, fontSize: 130, color: COLORS.red, transform: `scale(${pop(frame, fps, 61, { damping: 7 })}) rotate(12deg)` }}>!</div>}
        <div style={{ position: "absolute", inset: 0, transform: `translateY(${jump}px)` }}>
          <Actor x={540} y={pigTop} w={640} enter={enter} squash={squash} amp={awake ? 1 : 0.5} phase={1}>
            <Piggy size={640} eyes={awake ? (shock ? "wide" : "open") : "sleep"} mouth={awake ? (shock ? "o" : "grin") : "sleep"} open={awake ? blink(frame, 0, 50) : 1} mouthOpen={awake ? 1 : 0.6 + 0.4 * Math.sin(frame / 8)} />
          </Actor>
        </div>
        {/* falling coins: gravity → hit head → bounce → drop in slot */}
        {HITS.map((h, i) => {
          const fallDur = 14, t = frame - (h - fallDur);
          if (t < 0) return null;
          const hitY = slotY - 95 + jump;
          let y: number, scale = 1, op = 1;
          if (t <= fallDur) {
            const p = t / fallDur;
            y = 120 + (hitY - 120) * p * p;
          } else {
            const b = t - fallDur; // bounce parabola: 12 frames, 130px high
            if (b <= 12) y = hitY - 130 * (1 - Math.pow((b - 6) / 6, 2));
            else { const s = b - 12; y = hitY + s * 14; scale = lerp(s, [0, 6], [1, 0.5]); op = lerp(s, [0, 6], [1, 0]); }
          }
          return <div key={i} style={{ position: "absolute", left: 540 - 75 + (i - 1) * 18, top: y, opacity: op, transform: `scale(${scale})` }}>
            <Coin size={150} spin={Math.cos(t / 1.8)} />
          </div>;
        })}
        <Caption text={CAPTIONS.gym.text} hl={CAPTIONS.gym.hl} delay={4} />
      </Whip>
    </AbsoluteFill>
  );
};

// ─── Three streaming apps ─────────────────────────────────
export const Streaming: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const faces: { eyes: "open" | "wink" | "smug"; mouth: "grin" | "smile" | "smug" }[] = [
    { eyes: "open", mouth: "grin" }, { eyes: frame > 45 && frame < 62 ? "wink" : "open", mouth: "smile" }, { eyes: "smug", mouth: "smug" },
  ];
  return (
    <AbsoluteFill>
      <PastelBg />
      <Whip dur={SCENES.streaming.dur}>
        {COPY.streaming.map((s, i) => {
          const x = 540 + (i - 1) * 315;
          const enter = pop(frame, fps, 4 + i * 6, { damping: 9 });
          // beat bounce every 15 frames, staggered
          const bf = (frame + i * 5) % 15;
          const hop = frame > 30 ? Math.sin(Math.min(1, bf / 8) * Math.PI) * 26 : 0;
          return (
            <React.Fragment key={s.name}>
              <div style={{ position: "absolute", inset: 0, transform: `translateY(${-hop}px)` }}>
                <Actor x={x} y={620} w={300} enter={enter} phase={i * 1.7}>
                  <Tv width={300} screen={s.screen} name={s.name} eyes={faces[i].eyes} mouth={faces[i].mouth} open={blink(frame, i * 23, 55)} look={Math.sin(frame / 12 + i) * 6} />
                </Actor>
              </div>
              <div style={{ position: "absolute", left: x - 150, width: 300, top: 1010, display: "flex", justifyContent: "center", transform: `scale(${pop(frame, fps, 20 + i * 6)})` }}>
                <Chip size={38}>{s.price}</Chip>
              </div>
            </React.Fragment>
          );
        })}
        <div style={{ position: "absolute", top: 1130, left: 0, right: 0, display: "flex", justifyContent: "center", transform: `scale(${pop(frame, fps, 52)}) rotate(-2deg)` }}>
          <Chip bg={COLORS.red} color="#fff" size={48}>= $41.97/mo</Chip>
        </div>
        <div style={{ position: "absolute", top: 380, left: 0, right: 0, display: "flex", justifyContent: "center", transform: `scale(${pop(frame, fps, 30)}) rotate(2deg)` }}>
          <Chip size={34}>You watch… one.</Chip>
        </div>
        <Caption text={CAPTIONS.streaming.text} hl={CAPTIONS.streaming.hl} delay={4} />
      </Whip>
    </AbsoluteFill>
  );
};

// ─── A free trial that wasn't ─────────────────────────────
const FLIP = 56;
export const Trial: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = pop(frame, fps, 0, { damping: 9 });
  const ft = lerp(frame, [FLIP, FLIP + 12], [0, 1], Easing.inOut(Easing.cubic));
  const flipped = ft >= 0.5;
  const sx = Math.max(0.04, Math.abs(Math.cos(Math.PI * ft)));
  const swing = Math.sin(frame / 11) * (6 + (frame > FLIP ? 8 * Math.exp(-(frame - FLIP - 12) / 20) : 0));
  const after = pop(frame, fps, FLIP + 10, { damping: 7, stiffness: 220 });
  const i = idle(frame, 0.5);
  return (
    <AbsoluteFill>
      <PastelBg />
      <Whip dur={SCENES.trial.dur}>
        <div style={{ position: "absolute", left: 540 - 210, top: 380, width: 420, transformOrigin: "50% 0%", transform: `rotate(${swing}deg) scale(${enter * sx * (flipped ? 0.9 + 0.1 * after : 1) * i.sx}, ${enter * i.sy})` }}>
          <PriceTag width={420} label={flipped ? COPY.trialAfter : COPY.trialBefore}
            eyes={flipped ? "smug" : "happy"} mouth={flipped ? "smug" : "grin"} open={blink(frame, 5)} mouthOpen={0.8 + 0.2 * Math.sin(frame / 5)} look={flipped ? 10 : 0} />
        </div>
        {!flipped && <div style={{ position: "absolute", top: 1030, left: 0, right: 0, display: "flex", justifyContent: "center", transform: `scale(${pop(frame, fps, 14)})` }}><Chip size={40}>Free for 7 days!</Chip></div>}
        {flipped && <div style={{ position: "absolute", top: 1030, left: 0, right: 0, display: "flex", justifyContent: "center", transform: `scale(${after}) rotate(-3deg)` }}><Chip bg={COLORS.black} color={COLORS.marker} size={40}>Auto-renewed!</Chip></div>}
        {flipped && [0, 1, 2, 3].map((k) => {
          const p = pop(frame, fps, FLIP + 8 + k * 4);
          const a = (k / 4) * Math.PI * 2 + 0.6;
          return <div key={k} style={{ position: "absolute", left: 540 + Math.cos(a) * 300 - 30, top: 700 + Math.sin(a) * 300 - 40, fontSize: 70, color: COLORS.gold, transform: `scale(${p * (0.8 + 0.2 * Math.sin(frame / 4 + k))}) rotate(${frame * 3}deg)` }}>✦</div>;
        })}
        <Caption text={CAPTIONS.trial.text} hl={CAPTIONS.trial.hl} delay={4} />
      </Whip>
    </AbsoluteFill>
  );
};

// ─── An app you opened once ───────────────────────────────
export const AppOnce: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = pop(frame, fps, 0, { damping: 9 });
  const hopeful = frame > 46;
  return (
    <AbsoluteFill>
      <PastelBg />
      <Whip dur={SCENES.app.dur}>
        {/* dust motes */}
        {[0, 1, 2, 3, 4, 5, 6].map((k) => (
          <div key={k} style={{ position: "absolute", left: 300 + k * 75, top: 560 + ((k * 97 + frame * 1.2) % 500), width: 10, height: 10, borderRadius: 5, background: "#b9a99a", opacity: 0.45 }} />
        ))}
        <Actor x={540} y={560} w={420} enter={enter} amp={0.6}>
          <AppIcon size={420} eyes={hopeful ? "wide" : "open"} mouth={hopeful ? "smile" : "sad"} open={blink(frame, 15, 45)} look={hopeful ? 0 : Math.sin(frame / 10) * 14} />
        </Actor>
        <div style={{ position: "absolute", left: 680, top: 520, transform: `scale(${pop(frame, fps, 10, { damping: 7 })}) rotate(8deg)` }}>
          <Chip bg={COLORS.red} color="#fff" size={36}>{COPY.appBadge}</Chip>
        </div>
        <div style={{ position: "absolute", top: 1080, left: 0, right: 0, display: "flex", justifyContent: "center", transform: `scale(${pop(frame, fps, 18)})` }}>
          <Chip size={40}>{COPY.appName} · {COPY.appPrice}</Chip>
        </div>
        {hopeful && <div style={{ position: "absolute", left: 140, top: 380, transform: `scale(${pop(frame, fps, 48)}) rotate(-4deg)`, transformOrigin: "100% 100%" }}>
          <div style={{ background: "#fff", borderRadius: 34, padding: "20px 30px", fontFamily: HEAVY, fontSize: 44, color: COLORS.green, boxShadow: "0 14px 30px rgba(60,30,20,0.14)" }}>remember me?</div>
        </div>}
        <Caption text={CAPTIONS.app.text} hl={CAPTIONS.app.hl} delay={4} />
      </Whip>
    </AbsoluteFill>
  );
};
