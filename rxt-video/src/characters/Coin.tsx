import React from "react";
import { useSvgId } from "../lib";
import { Face, Eyes, Mouth } from "./Face";

/** Glossy gold coin. `spin` = scaleX flip (-1..1). size = px diameter. */
export const Coin: React.FC<{ size: number; spin?: number; face?: boolean; eyes?: Eyes; mouth?: Mouth; open?: number; look?: number; style?: React.CSSProperties }> = ({
  size, spin = 1, face = false, eyes = "open", mouth = "smile", open = 1, look = 0, style,
}) => {
  const id = useSvgId("coin");
  const edge = Math.abs(spin) < 0.25;
  return (
    <svg width={size} height={size} viewBox="-120 -120 240 240" style={{ overflow: "visible", ...style }}>
      <defs>
        <radialGradient id={`${id}f`} cx="35%" cy="30%" r="80%">
          <stop offset="0%" stopColor="#FFF3B0" />
          <stop offset="45%" stopColor="#F2C94C" />
          <stop offset="100%" stopColor="#B07F1A" />
        </radialGradient>
        <linearGradient id={`${id}r`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#E6B43C" />
          <stop offset="100%" stopColor="#8E6212" />
        </linearGradient>
      </defs>
      <g transform={`scale(${Math.max(0.12, Math.abs(spin))},1)`}>
        <circle r={108} fill={`url(#${id}r)`} cy={6} />
        <circle r={104} fill={`url(#${id}f)`} />
        <circle r={84} fill="none" stroke="#C8901F" strokeWidth={6} opacity={0.7} />
        {!face && !edge && (
          <text x={0} y={36} textAnchor="middle" fontSize={110} fontFamily="Archivo Black, sans-serif" fill="#B88219" opacity={0.85}>$</text>
        )}
        {face && spin > 0 && <g transform="translate(0,-8)"><Face eyes={eyes} mouth={mouth} open={open} look={look} k={0.95} cheekColor="#FF8A6A" /></g>}
        <ellipse cx={-40} cy={-58} rx={34} ry={16} fill="#fff" opacity={0.55} transform="rotate(-30 -40 -58)" />
        <circle cx={52} cy={-62} r={7} fill="#fff" opacity={0.7} />
      </g>
    </svg>
  );
};
