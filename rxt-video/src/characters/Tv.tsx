import React from "react";
import { HEAVY, useSvgId } from "../lib";
import { Face, Eyes, Mouth } from "./Face";

/** Little glossy retro TV with a face on the screen. */
export const Tv: React.FC<{ width: number; screen: string; name: string; eyes?: Eyes; mouth?: Mouth; open?: number; look?: number }> = ({ width, screen, name, eyes = "open", mouth = "smile", open = 1, look = 0 }) => {
  const id = useSvgId("tv");
  return (
    <svg width={width} height={width * 1.1} viewBox="-150 -190 300 330" style={{ overflow: "visible" }}>
      <defs>
        <linearGradient id={`${id}b`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#FFFFFF" />
          <stop offset="100%" stopColor="#D9D2C6" />
        </linearGradient>
        <radialGradient id={`${id}s`} cx="40%" cy="35%" r="80%">
          <stop offset="0%" stopColor="#fff" stopOpacity={0.55} />
          <stop offset="30%" stopColor={screen} />
          <stop offset="100%" stopColor="#111" stopOpacity={0.9} />
        </radialGradient>
      </defs>
      {/* antennas */}
      <path d="M0 -120 L-60 -180 M0 -120 L55 -175" stroke="#333" strokeWidth={7} strokeLinecap="round" />
      <circle cx={-60} cy={-180} r={10} fill={screen} /><circle cx={55} cy={-175} r={10} fill={screen} />
      {/* legs */}
      <rect x={-90} y={100} width={22} height={36} rx={8} fill="#5a524a" /><rect x={68} y={100} width={22} height={36} rx={8} fill="#5a524a" />
      {/* body */}
      <rect x={-140} y={-125} width={280} height={235} rx={46} fill="#bfb5a6" transform="translate(0,8)" />
      <rect x={-140} y={-125} width={280} height={235} rx={46} fill={`url(#${id}b)`} />
      {/* screen */}
      <rect x={-112} y={-100} width={224} height={170} rx={34} fill={`url(#${id}s)`} />
      <g transform="translate(0,-22)"><Face eyes={eyes} mouth={mouth} open={open} look={look} k={1.05} ink="#fff" cheekColor="#FFB3C1" /></g>
      <text x={0} y={98} textAnchor="middle" fontSize={22} fontFamily={HEAVY} fill="#6b6257">{name}</text>
      {/* gloss */}
      <path d="M-95 -80 Q-90 -92 -70 -92 L-10 -92" stroke="#fff" strokeWidth={10} opacity={0.5} strokeLinecap="round" fill="none" />
    </svg>
  );
};
