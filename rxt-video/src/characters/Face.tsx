import React from "react";

export type Eyes = "open" | "wide" | "wink" | "sleep" | "smug" | "happy" | "none";
export type Mouth = "smile" | "grin" | "o" | "smug" | "sleep" | "sad" | "flat" | "none";

/** Cartoon face drawn around (0,0). `k` scales everything. */
export const Face: React.FC<{
  eyes?: Eyes; mouth?: Mouth; open?: number; k?: number; look?: number; cheeks?: boolean;
  ink?: string; mouthOpen?: number; cheekColor?: string;
}> = ({ eyes = "open", mouth = "smile", open = 1, k = 1, look = 0, cheeks = true, ink = "#1a1210", mouthOpen = 1, cheekColor = "#FF7A8A" }) => {
  const ex = 46, er = 17;
  const eye = (side: -1 | 1) => {
    const cx = side * ex + look;
    const kind = eyes === "wink" && side === 1 ? "happy" : eyes;
    if (kind === "none") return null;
    if (kind === "sleep") return <path key={side} d={`M${cx - 18} -2 Q${cx} 12 ${cx + 18} -2`} stroke={ink} strokeWidth={7} fill="none" strokeLinecap="round" />;
    if (kind === "happy") return <path key={side} d={`M${cx - 18} 6 Q${cx} -14 ${cx + 18} 6`} stroke={ink} strokeWidth={7} fill="none" strokeLinecap="round" />;
    const r = kind === "wide" ? er * 1.3 : er;
    const ry = r * Math.max(0.08, open) * (kind === "smug" ? 0.55 : 1);
    return (
      <g key={side}>
        <ellipse cx={cx} cy={kind === "smug" ? 4 : 0} rx={r} ry={ry} fill={ink} />
        {open > 0.4 && <circle cx={cx + r * 0.35} cy={(kind === "smug" ? 4 : 0) - ry * 0.4} r={r * 0.32} fill="#fff" />}
        {kind === "smug" && <path d={`M${cx - r - 4} ${-6 - side * 3} L${cx + r + 4} ${-6 + side * 3}`} stroke={ink} strokeWidth={6} strokeLinecap="round" />}
      </g>
    );
  };
  let m: React.ReactNode = null;
  const my = 40;
  switch (mouth) {
    case "smile": m = <path d={`M-22 ${my} Q0 ${my + 22} 22 ${my}`} stroke={ink} strokeWidth={7} fill="none" strokeLinecap="round" />; break;
    case "grin": {
      const h = 34 * mouthOpen;
      m = (<g>
        <path d={`M-38 ${my - 4} Q0 ${my - 4 + h * 1.6} 38 ${my - 4} Z`} fill={ink} />
        <path d={`M-30 ${my - 2} L30 ${my - 2} L26 ${my + 6} L-26 ${my + 6} Z`} fill="#fff" />
        <ellipse cx={0} cy={my - 4 + h * 1.05} rx={16} ry={7 * mouthOpen} fill="#FF6B7D" />
      </g>); break;
    }
    case "o": m = <ellipse cx={0} cy={my + 4} rx={13} ry={17 * mouthOpen} fill={ink} />; break;
    case "smug": m = <path d={`M-20 ${my + 4} Q8 ${my + 12} 28 ${my - 8}`} stroke={ink} strokeWidth={7} fill="none" strokeLinecap="round" />; break;
    case "sleep": m = <ellipse cx={0} cy={my + 2} rx={8} ry={6 + 3 * mouthOpen} fill={ink} />; break;
    case "sad": m = <path d={`M-18 ${my + 10} Q0 ${my - 4} 18 ${my + 10}`} stroke={ink} strokeWidth={7} fill="none" strokeLinecap="round" />; break;
    case "flat": m = <path d={`M-16 ${my + 4} L16 ${my + 4}`} stroke={ink} strokeWidth={7} strokeLinecap="round" />; break;
  }
  return (
    <g transform={`scale(${k})`}>
      {cheeks && <>
        <ellipse cx={-ex - 22} cy={26} rx={20} ry={12} fill={cheekColor} opacity={0.55} />
        <ellipse cx={ex + 22} cy={26} rx={20} ry={12} fill={cheekColor} opacity={0.55} />
      </>}
      {eye(-1)}{eye(1)}
      {m}
    </g>
  );
};
