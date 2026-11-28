import React from "react";
import { useSvgId } from "../lib";
import { Face, Eyes, Mouth } from "./Face";

/** Glossy app-icon character (squircle) with a moon glyph and cobweb. */
export const AppIcon: React.FC<{ size: number; eyes?: Eyes; mouth?: Mouth; open?: number; look?: number; web?: number }> = ({ size, eyes = "open", mouth = "sad", open = 1, look = 0, web = 1 }) => {
  const id = useSvgId("app");
  return (
    <svg width={size} height={size} viewBox="-160 -160 320 320" style={{ overflow: "visible" }}>
      <defs>
        <linearGradient id={`${id}g`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#7EE0C3" />
          <stop offset="55%" stopColor="#2A9D8F" />
          <stop offset="100%" stopColor="#1B5E63" />
        </linearGradient>
      </defs>
      <rect x={-140} y={-140} width={280} height={280} rx={78} fill="#14474b" transform="translate(0,10)" />
      <rect x={-140} y={-140} width={280} height={280} rx={78} fill={`url(#${id}g)`} />
      {/* moon glyph */}
      <path d="M70 -95 a42 42 0 1 0 30 62 a34 34 0 1 1 -30 -62 Z" fill="#FFF3C4" opacity={0.95} />
      <g transform="translate(0,10)"><Face eyes={eyes} mouth={mouth} open={open} look={look} k={1.1} ink="#0c2b2d" cheekColor="#FF9AA8" /></g>
      {/* gloss */}
      <path d="M-110 -40 Q-112 -108 -40 -112" stroke="#fff" strokeWidth={16} opacity={0.4} strokeLinecap="round" fill="none" />
      {/* cobweb in top-left corner */}
      <g opacity={0.8 * web} stroke="#fff" strokeWidth={3} fill="none">
        <path d="M-140 -62 L-62 -140 M-140 -140 L-92 -92 M-140 -100 L-100 -140" />
        <path d="M-140 -82 Q-112 -112 -82 -140 M-140 -112 Q-125 -125 -112 -140" />
      </g>
    </svg>
  );
};
