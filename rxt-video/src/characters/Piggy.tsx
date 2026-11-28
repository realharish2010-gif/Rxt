import React from "react";
import { useSvgId } from "../lib";
import { Face, Eyes, Mouth } from "./Face";

/** Glossy pink piggy bank with a coin slot on top. */
export const Piggy: React.FC<{ size: number; eyes?: Eyes; mouth?: Mouth; open?: number; mouthOpen?: number }> = ({ size, eyes = "sleep", mouth = "sleep", open = 1, mouthOpen = 1 }) => {
  const id = useSvgId("pig");
  return (
    <svg width={size} height={size * 0.85} viewBox="-200 -190 400 340" style={{ overflow: "visible" }}>
      <defs>
        <radialGradient id={`${id}b`} cx="38%" cy="28%" r="85%">
          <stop offset="0%" stopColor="#FFE3EA" />
          <stop offset="50%" stopColor="#FF9EB5" />
          <stop offset="100%" stopColor="#D9577A" />
        </radialGradient>
        <radialGradient id={`${id}s`} cx="40%" cy="30%" r="80%">
          <stop offset="0%" stopColor="#FFC4D2" />
          <stop offset="100%" stopColor="#E0668A" />
        </radialGradient>
      </defs>
      {/* legs */}
      {[-95, -40, 40, 95].map((x) => <rect key={x} x={x - 22} y={90} width={44} height={56} rx={18} fill="#E0668A" />)}
      {/* tail */}
      <path d="M178 0 q30 -20 18 -40 q-12 -14 -22 4" stroke="#E0668A" strokeWidth={10} fill="none" strokeLinecap="round" />
      {/* ears */}
      <path d="M-120 -100 L-140 -175 L-60 -135 Z" fill="#F07C9B" />
      <path d="M120 -100 L140 -175 L60 -135 Z" fill="#F07C9B" />
      {/* body */}
      <ellipse cx={0} cy={0} rx={185} ry={150} fill={`url(#${id}b)`} />
      {/* coin slot */}
      <rect x={-50} y={-146} width={100} height={18} rx={9} fill="#9C2F50" />
      {/* face */}
      <g transform="translate(-20,-30)"><Face eyes={eyes} mouth="none" open={open} k={1.15} cheeks={false} /></g>
      {/* snout */}
      <ellipse cx={-20} cy={40} rx={58} ry={42} fill={`url(#${id}s)`} />
      <ellipse cx={-40} cy={40} rx={9} ry={14} fill="#A33A5C" />
      <ellipse cx={0} cy={40} rx={9} ry={14} fill="#A33A5C" />
      {/* mouth under snout */}
      <g transform="translate(-20,52)"><Face eyes="none" mouth={mouth} mouthOpen={mouthOpen} k={1} cheeks={false} /></g>
      {/* cheeks */}
      <ellipse cx={-115} cy={20} rx={26} ry={15} fill="#FF5C7A" opacity={0.5} />
      <ellipse cx={80} cy={20} rx={26} ry={15} fill="#FF5C7A" opacity={0.5} />
      {/* gloss */}
      <ellipse cx={-90} cy={-90} rx={60} ry={24} fill="#fff" opacity={0.5} transform="rotate(-25 -90 -90)" />
      <circle cx={-30} cy={-112} r={9} fill="#fff" opacity={0.6} />
    </svg>
  );
};
