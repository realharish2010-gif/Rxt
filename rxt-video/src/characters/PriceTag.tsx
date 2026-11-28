import React from "react";
import { HEAVY, useSvgId } from "../lib";
import { Face, Eyes, Mouth } from "./Face";

/** Glossy red price tag hanging on a string. */
export const PriceTag: React.FC<{ width: number; label: string; eyes?: Eyes; mouth?: Mouth; open?: number; mouthOpen?: number; look?: number }> = ({ width, label, eyes = "happy", mouth = "grin", open = 1, mouthOpen = 1, look = 0 }) => {
  const id = useSvgId("tag");
  const fs = label.length > 5 ? 58 : label.length > 4 ? 76 : 96;
  return (
    <svg width={width} height={width * 1.35} viewBox="-160 -230 320 430" style={{ overflow: "visible" }}>
      <defs>
        <linearGradient id={`${id}g`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#FF7A6E" />
          <stop offset="55%" stopColor="#E5383B" />
          <stop offset="100%" stopColor="#A3161F" />
        </linearGradient>
      </defs>
      {/* string */}
      <path d="M0 -230 Q-30 -190 0 -150" stroke="#6B4B2A" strokeWidth={6} fill="none" />
      {/* body: rounded tag with pointed top */}
      <path d="M0 -175 L130 -90 Q140 -84 140 -70 L140 170 Q140 190 120 190 L-120 190 Q-140 190 -140 170 L-140 -70 Q-140 -84 -130 -90 Z" fill="#8E1219" transform="translate(0,8)" />
      <path d="M0 -175 L130 -90 Q140 -84 140 -70 L140 170 Q140 190 120 190 L-120 190 Q-140 190 -140 170 L-140 -70 Q-140 -84 -130 -90 Z" fill={`url(#${id}g)`} />
      <circle cx={0} cy={-115} r={18} fill="#F6F1E7" stroke="#8E1219" strokeWidth={6} />
      {/* gloss */}
      <path d="M-120 -60 Q-118 -80 -100 -86 L-40 -124" stroke="#fff" strokeWidth={14} opacity={0.45} strokeLinecap="round" fill="none" />
      <g transform="translate(0,-20)"><Face eyes={eyes} mouth={mouth} open={open} mouthOpen={mouthOpen} look={look} k={1.05} ink="#2a0a0a" cheekColor="#FFB0A0" /></g>
      <text x={0} y={150} textAnchor="middle" fontSize={fs} fontFamily={HEAVY} fill="#fff" letterSpacing={-2}>{label}</text>
    </svg>
  );
};
