// 2D cartoon cast and motion helpers, ported from the hand-made RxT intro (rxt-video/, 2026-11-28),
// the video Harish liked most for its personality. Characters are SVG strings you drop into an
// overlay layer; motion is springy (overshoot), squash & stretch, blinks, whip pans with motion blur.
// Everything is a pure function of time, like the rest of the kit.

export const C = {
  green: '#0B3D2E', greenLight: '#1E6B50', brand: '#087A50', gold: '#D4A537', goldBright: '#F2C94C',
  acid: '#E4D43A', cream: '#F6F1E7', blush: '#F7DAD3', black: '#111111', red: '#E5383B', marker: '#F5CF4A',
};
export const HEAVY = "'Archivo Black', sans-serif", UI = 'Inter, sans-serif';

// ---------------------------------------------------------------- motion
/** Remotion-style spring 0 -> 1 with overshoot. t and delay in seconds. */
export function spring(t, delay = 0, {damping = 11, stiffness = 170, mass = .7} = {}) {
  const x = t - delay; if (x <= 0) return 0;
  const w0 = Math.sqrt(stiffness / mass), z = damping / (2 * Math.sqrt(stiffness * mass));
  if (z < 1) { const wd = w0 * Math.sqrt(1 - z * z); return 1 - Math.exp(-z * w0 * x) * (Math.cos(wd * x) + z * w0 / wd * Math.sin(wd * x)); }
  return 1 - Math.exp(-w0 * x) * (1 + w0 * x);
}
const clamp01 = x => Math.min(1, Math.max(0, x));
/** piecewise-linear map with clamping: lerp(t, [0, .5, 1], [0, 90, 0], ease?) */
export function lerp(t, i, o, ease = x => x) {
  if (t <= i[0]) return o[0]; if (t >= i[i.length - 1]) return o[o.length - 1];
  for (let k = 0; k < i.length - 1; k++) if (t <= i[k + 1]) { const p = ease(clamp01((t - i[k]) / (i[k + 1] - i[k]))); return o[k] + (o[k + 1] - o[k]) * p; }
  return o[o.length - 1];
}
export const E = {
  outCubic: x => 1 - Math.pow(1 - x, 3), inCubic: x => x * x * x, inQuad: x => x * x, outQuad: x => 1 - (1 - x) * (1 - x),
  inOutCubic: x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2,
  inBack: (x, s = 1.6) => x * x * ((s + 1) * x - s),
};
/** idle bob + squash & stretch (~0.9 Hz) */
export function idle(t, phase = 0, speed = 1, amp = 1) {
  const a = t * speed * Math.PI * 2 * .9 + phase, s = Math.sin(a);
  return {sx: 1 + .035 * amp * s, sy: 1 - .035 * amp * s, y: -14 * amp * Math.max(0, Math.sin(a + Math.PI / 2))};
}
/** eye openness 0..1, blinks every `every` seconds */
export function blink(t, offset = 0, every = 2.3) {
  const f = ((t + offset) % every) * 30;
  if (f < 3) return 1 - f / 3 * .95; if (f < 6) return .05 + (f - 3) / 3 * .95; return 1;
}
/** decaying squash pulse after each hit time */
export const squashFrom = (t, hits) => hits.reduce((a, h) => t >= h ? a + .12 * Math.exp(-(t - h) * 7.5) * Math.cos((t - h) * 18.75) : a, 0);

// ---------------------------------------------------------------- faces and characters (SVG)
let uid = 0; const nid = p => p + (++uid);
/** eyes: open|wide|wink|sleep|smug|happy|none; mouth: smile|grin|o|smug|sleep|sad|flat|none */
export function face({eyes = 'open', mouth = 'smile', open = 1, k = 1, look = 0, cheeks = true, ink = '#1a1210', mouthOpen = 1, cheekColor = '#FF7A8A'} = {}) {
  const ex = 46, er = 17;
  const eye = side => {
    const cx = side * ex + look, kind = eyes === 'wink' && side === 1 ? 'happy' : eyes;
    if (kind === 'none') return '';
    if (kind === 'sleep') return `<path d="M${cx - 18} -2 Q${cx} 12 ${cx + 18} -2" stroke="${ink}" stroke-width="7" fill="none" stroke-linecap="round"/>`;
    if (kind === 'happy') return `<path d="M${cx - 18} 6 Q${cx} -14 ${cx + 18} 6" stroke="${ink}" stroke-width="7" fill="none" stroke-linecap="round"/>`;
    const r = kind === 'wide' ? er * 1.3 : er, ry = r * Math.max(.08, open) * (kind === 'smug' ? .55 : 1), cy = kind === 'smug' ? 4 : 0;
    return `<g><ellipse cx="${cx}" cy="${cy}" rx="${r}" ry="${ry}" fill="${ink}"/>${open > .4 ? `<circle cx="${cx + r * .35}" cy="${cy - ry * .4}" r="${r * .32}" fill="#fff"/>` : ''}${kind === 'smug' ? `<path d="M${cx - r - 4} ${-6 - side * 3} L${cx + r + 4} ${-6 + side * 3}" stroke="${ink}" stroke-width="6" stroke-linecap="round"/>` : ''}</g>`;
  };
  const my = 40; let m = '';
  if (mouth === 'smile') m = `<path d="M-22 ${my} Q0 ${my + 22} 22 ${my}" stroke="${ink}" stroke-width="7" fill="none" stroke-linecap="round"/>`;
  else if (mouth === 'grin') { const h = 34 * mouthOpen; m = `<path d="M-38 ${my - 4} Q0 ${my - 4 + h * 1.6} 38 ${my - 4} Z" fill="${ink}"/><path d="M-30 ${my - 2} L30 ${my - 2} L26 ${my + 6} L-26 ${my + 6} Z" fill="#fff"/><ellipse cx="0" cy="${my - 4 + h * 1.05}" rx="16" ry="${7 * mouthOpen}" fill="#FF6B7D"/>`; }
  else if (mouth === 'o') m = `<ellipse cx="0" cy="${my + 4}" rx="13" ry="${17 * mouthOpen}" fill="${ink}"/>`;
  else if (mouth === 'smug') m = `<path d="M-20 ${my + 4} Q8 ${my + 12} 28 ${my - 8}" stroke="${ink}" stroke-width="7" fill="none" stroke-linecap="round"/>`;
  else if (mouth === 'sleep') m = `<ellipse cx="0" cy="${my + 2}" rx="8" ry="${6 + 3 * mouthOpen}" fill="${ink}"/>`;
  else if (mouth === 'sad') m = `<path d="M-18 ${my + 10} Q0 ${my - 4} 18 ${my + 10}" stroke="${ink}" stroke-width="7" fill="none" stroke-linecap="round"/>`;
  else if (mouth === 'flat') m = `<path d="M-16 ${my + 4} L16 ${my + 4}" stroke="${ink}" stroke-width="7" stroke-linecap="round"/>`;
  const ch = cheeks ? `<ellipse cx="${-ex - 22}" cy="26" rx="20" ry="12" fill="${cheekColor}" opacity=".55"/><ellipse cx="${ex + 22}" cy="26" rx="20" ry="12" fill="${cheekColor}" opacity=".55"/>` : '';
  return `<g transform="scale(${k})">${ch}${eye(-1)}${eye(1)}${m}</g>`;
}
/** glossy gold ₹ coin; spin = -1..1 (scaleX flip); with face=true it gets a face instead of ₹ */
export function coinSVG(size, {spin = 1, face: f = false, label = '₹', ...fo} = {}) {
  const id = nid('c'), edge = Math.abs(spin) < .25;
  return `<svg width="${size}" height="${size}" viewBox="-120 -120 240 240" style="overflow:visible"><defs>
<radialGradient id="${id}f" cx="35%" cy="30%" r="80%"><stop offset="0%" stop-color="#FFF3B0"/><stop offset="45%" stop-color="#F2C94C"/><stop offset="100%" stop-color="#B07F1A"/></radialGradient>
<linearGradient id="${id}r" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#E6B43C"/><stop offset="100%" stop-color="#8E6212"/></linearGradient></defs>
<g transform="scale(${Math.max(.12, Math.abs(spin))},1)"><circle r="108" fill="url(#${id}r)" cy="6"/><circle r="104" fill="url(#${id}f)"/>
<circle r="84" fill="none" stroke="#C8901F" stroke-width="6" opacity=".7"/>
${!f && !edge ? `<text x="0" y="${label.length > 2 ? 26 : 38}" text-anchor="middle" font-size="${label.length > 3 ? 64 : label.length > 1 ? 80 : 110}" font-family="${HEAVY}" fill="#B88219" opacity=".85">${label}</text>` : ''}
${f && spin > 0 ? `<g transform="translate(0,-8)">${face({k: .95, cheekColor: '#FF8A6A', ...fo})}</g>` : ''}
<ellipse cx="-40" cy="-58" rx="34" ry="16" fill="#fff" opacity=".55" transform="rotate(-30 -40 -58)"/><circle cx="52" cy="-62" r="7" fill="#fff" opacity=".7"/></g></svg>`;
}
/** pink piggy bank; eyes/mouth as face(); sunglasses=true for the rich-piggy look */
export function piggySVG(size, {eyes = 'sleep', mouth = 'sleep', open = 1, mouthOpen = 1, sunglasses = false, look = 0} = {}) {
  const id = nid('p');
  return `<svg width="${size}" height="${size * .85}" viewBox="-200 -190 400 340" style="overflow:visible"><defs>
<radialGradient id="${id}b" cx="38%" cy="28%" r="85%"><stop offset="0%" stop-color="#FFE3EA"/><stop offset="50%" stop-color="#FF9EB5"/><stop offset="100%" stop-color="#D9577A"/></radialGradient>
<radialGradient id="${id}s" cx="40%" cy="30%" r="80%"><stop offset="0%" stop-color="#FFC4D2"/><stop offset="100%" stop-color="#E0668A"/></radialGradient></defs>
${[-95, -40, 40, 95].map(x => `<rect x="${x - 22}" y="90" width="44" height="56" rx="18" fill="#E0668A"/>`).join('')}
<path d="M178 0 q30 -20 18 -40 q-12 -14 -22 4" stroke="#E0668A" stroke-width="10" fill="none" stroke-linecap="round"/>
<path d="M-120 -100 L-140 -175 L-60 -135 Z" fill="#F07C9B"/><path d="M120 -100 L140 -175 L60 -135 Z" fill="#F07C9B"/>
<ellipse cx="0" cy="0" rx="185" ry="150" fill="url(#${id}b)"/><rect x="-50" y="-146" width="100" height="18" rx="9" fill="#9C2F50"/>
<g transform="translate(-20,-30)">${face({eyes, mouth: 'none', open, k: 1.15, cheeks: false, look})}</g>
${sunglasses ? `<g transform="translate(-20,-34)"><rect x="-100" y="-26" width="86" height="50" rx="16" fill="#111"/><rect x="14" y="-26" width="86" height="50" rx="16" fill="#111"/><rect x="-16" y="-14" width="32" height="10" fill="#111"/><path d="M-86 -16 L-60 -16 L-84 10 Z" fill="#fff" opacity=".4"/><path d="M28 -16 L54 -16 L30 10 Z" fill="#fff" opacity=".4"/></g>` : ''}
<ellipse cx="-20" cy="40" rx="58" ry="42" fill="url(#${id}s)"/><ellipse cx="-40" cy="40" rx="9" ry="14" fill="#A33A5C"/><ellipse cx="0" cy="40" rx="9" ry="14" fill="#A33A5C"/>
<g transform="translate(-20,52)">${face({eyes: 'none', mouth, mouthOpen, cheeks: false})}</g>
<ellipse cx="-115" cy="20" rx="26" ry="15" fill="#FF5C7A" opacity=".5"/><ellipse cx="80" cy="20" rx="26" ry="15" fill="#FF5C7A" opacity=".5"/>
<ellipse cx="-90" cy="-90" rx="60" ry="24" fill="#fff" opacity=".5" transform="rotate(-25 -90 -90)"/><circle cx="-30" cy="-112" r="9" fill="#fff" opacity=".6"/></svg>`;
}
/** red price tag with a face and a label */
export function tagSVG(width, {label = 'FREE', ...fo} = {}) {
  const id = nid('t'), fs = label.length > 5 ? 58 : label.length > 4 ? 76 : 96;
  const body = 'M0 -175 L130 -90 Q140 -84 140 -70 L140 170 Q140 190 120 190 L-120 190 Q-140 190 -140 170 L-140 -70 Q-140 -84 -130 -90 Z';
  return `<svg width="${width}" height="${width * 1.35}" viewBox="-160 -230 320 430" style="overflow:visible"><defs><linearGradient id="${id}g" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#FF7A6E"/><stop offset="55%" stop-color="#E5383B"/><stop offset="100%" stop-color="#A3161F"/></linearGradient></defs>
<path d="M0 -230 Q-30 -190 0 -150" stroke="#6B4B2A" stroke-width="6" fill="none"/><path d="${body}" fill="#8E1219" transform="translate(0,8)"/><path d="${body}" fill="url(#${id}g)"/>
<circle cx="0" cy="-115" r="18" fill="#F6F1E7" stroke="#8E1219" stroke-width="6"/><path d="M-120 -60 Q-118 -80 -100 -86 L-40 -124" stroke="#fff" stroke-width="14" opacity=".45" stroke-linecap="round" fill="none"/>
<g transform="translate(0,-20)">${face({eyes: 'happy', mouth: 'grin', k: 1.05, ink: '#2a0a0a', cheekColor: '#FFB0A0', ...fo})}</g>
<text x="0" y="150" text-anchor="middle" font-size="${fs}" font-family="${HEAVY}" fill="#fff" letter-spacing="-2">${label}</text></svg>`;
}
/** retro TV with a face on the screen */
export function tvSVG(width, {screen = '#E5383B', name = 'TV', ...fo} = {}) {
  const id = nid('v');
  return `<svg width="${width}" height="${width * 1.1}" viewBox="-150 -190 300 330" style="overflow:visible"><defs>
<linearGradient id="${id}b" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#D9D2C6"/></linearGradient>
<radialGradient id="${id}s" cx="40%" cy="35%" r="80%"><stop offset="0%" stop-color="#fff" stop-opacity=".55"/><stop offset="30%" stop-color="${screen}"/><stop offset="100%" stop-color="#111" stop-opacity=".9"/></radialGradient></defs>
<path d="M0 -120 L-60 -180 M0 -120 L55 -175" stroke="#333" stroke-width="7" stroke-linecap="round"/><circle cx="-60" cy="-180" r="10" fill="${screen}"/><circle cx="55" cy="-175" r="10" fill="${screen}"/>
<rect x="-90" y="100" width="22" height="36" rx="8" fill="#5a524a"/><rect x="68" y="100" width="22" height="36" rx="8" fill="#5a524a"/>
<rect x="-140" y="-125" width="280" height="235" rx="46" fill="#bfb5a6" transform="translate(0,8)"/><rect x="-140" y="-125" width="280" height="235" rx="46" fill="url(#${id}b)"/>
<rect x="-112" y="-100" width="224" height="170" rx="34" fill="url(#${id}s)"/><g transform="translate(0,-22)">${face({k: 1.05, ink: '#fff', cheekColor: '#FFB3C1', ...fo})}</g>
<text x="0" y="98" text-anchor="middle" font-size="22" font-family="${HEAVY}" fill="#6b6257">${name}</text><path d="M-95 -80 Q-90 -92 -70 -92 L-10 -92" stroke="#fff" stroke-width="10" opacity=".5" stroke-linecap="round" fill="none"/></svg>`;
}
/** glossy app-icon squircle with a face (web = cobweb amount 0..1) */
export function appSVG(size, {c1 = '#7EE0C3', c2 = '#2A9D8F', c3 = '#1B5E63', glyph = 'moon', web = 0, ...fo} = {}) {
  const id = nid('a');
  return `<svg width="${size}" height="${size}" viewBox="-160 -160 320 320" style="overflow:visible"><defs><linearGradient id="${id}g" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="${c1}"/><stop offset="55%" stop-color="${c2}"/><stop offset="100%" stop-color="${c3}"/></linearGradient></defs>
<rect x="-140" y="-140" width="280" height="280" rx="78" fill="${c3}" transform="translate(0,10)"/><rect x="-140" y="-140" width="280" height="280" rx="78" fill="url(#${id}g)"/>
${glyph === 'moon' ? '<path d="M70 -95 a42 42 0 1 0 30 62 a34 34 0 1 1 -30 -62 Z" fill="#FFF3C4" opacity=".95"/>' : glyph ? `<text x="70" y="-60" text-anchor="middle" font-size="70" font-family="${HEAVY}" fill="#FFF3C4">${glyph}</text>` : ''}
<g transform="translate(0,10)">${face({mouth: 'sad', k: 1.1, ink: '#0c2b2d', cheekColor: '#FF9AA8', ...fo})}</g>
<path d="M-110 -40 Q-112 -108 -40 -112" stroke="#fff" stroke-width="16" opacity=".4" stroke-linecap="round" fill="none"/>
<g opacity="${.8 * web}" stroke="#fff" stroke-width="3" fill="none"><path d="M-140 -62 L-62 -140 M-140 -140 L-92 -92 M-140 -100 L-100 -140"/><path d="M-140 -82 Q-112 -112 -82 -140 M-140 -112 Q-125 -125 -112 -140"/></g></svg>`;
}
/** soft ground shadow under a character */
export const shadowHTML = (w, squash = 1, opacity = .18) => `<div style="width:${w * squash}px;height:${w * .16}px;border-radius:50%;background:rgba(80,40,30,${opacity});filter:blur(10px);margin:0 auto"></div>`;

// ---------------------------------------------------------------- building blocks for a layer
const div = (parent, css = '', html = '') => { const d = document.createElement('div'); d.style.cssText = css; d.innerHTML = html; parent.appendChild(d); return d; };

/** a character "actor": absolute box at (x, y top) w wide; call .draw(svg) when the look changes and
 *  .pose(t, {enter, squash, amp, phase, dx, dy, rot}) every frame (springy entrance, idle bob, squash) */
export function actor(parent, x, y, w, {shadow = true} = {}) {
  const box = div(parent, `position:absolute;left:${x - w / 2}px;top:${y}px;width:${w}px`);
  const body = div(box, 'transform-origin:50% 100%;display:flex;justify-content:center');
  const sh = shadow ? div(box, 'margin-top:-10px', shadowHTML(w * .7)) : null;
  let last = '';
  return {box, body,
    draw(svg) { if (svg !== last) { body.innerHTML = svg; last = svg; } },
    pose(t, {enter = 1, squash = 0, amp = 1, phase = 0, dx = 0, dy = 0, rot = 0} = {}) {
      const i = idle(t, phase, 1, amp), sy = i.sy * (1 - squash), sx = i.sx * (1 + squash * .8);
      body.style.transform = `translate(${dx}px,${i.y * enter + (1 - enter) * 200 + dy}px) rotate(${rot}deg) scale(${sx * enter},${sy * enter})`;
      if (sh) sh.style.opacity = enter;
      box.style.display = enter <= .001 ? 'none' : '';
    }};
}
/** big Archivo Black caption with words springing in and a yellow marker swipe behind `hl` words */
export function caption(parent, text, {hl = [], size = 92, bottom = 320, top = null, color = C.black} = {}) {
  const box = div(parent, `position:absolute;left:70px;right:70px;${top != null ? `top:${top}px` : `bottom:${bottom}px`};display:flex;flex-wrap:wrap;justify-content:center;align-items:baseline;column-gap:${size * .26}px;row-gap:${size * .08}px;font-family:${HEAVY};font-size:${size}px;line-height:1.08;color:${color};letter-spacing:-1.5px;text-align:center`);
  const words = text.split(' ').map(w => {
    const s = div(box, 'position:relative;display:inline-block');
    const isHl = hl.includes(w);
    const m = isHl ? div(s, `position:absolute;left:-14px;right:-14px;top:18%;bottom:4%;background:${C.marker};border-radius:14px;transform-origin:left center;z-index:0`) : null;
    div(s, 'position:relative;z-index:1', w.replace(/</g, '&lt;'));
    return {s, m};
  });
  return {box, at(t, delay = 0) {
    words.forEach(({s, m}, i) => {
      const p = spring(t, delay + i * 5 / 30);
      s.style.transform = `translateY(${(1 - p) * 60}px) scale(${.6 + .4 * p})`; s.style.opacity = Math.min(1, p * 1.5);
      if (m) m.style.transform = `scaleX(${spring(t, delay + (words.length * 5 + 4) / 30, {damping: 18, stiffness: 140})}) rotate(-2deg) skewX(-8deg)`;
    });
  }};
}
/** pill chip (white by default); returns the element; position it yourself */
export function chip(parent, html, {bg = '#fff', color = C.black, size = 38, css = ''} = {}) {
  return div(parent, `position:absolute;display:inline-flex;align-items:center;gap:12px;padding:${size * .4}px ${size * .7}px;border-radius:999px;background:${bg};color:${color};font-family:${UI};font-weight:800;font-size:${size}px;letter-spacing:-.3px;box-shadow:0 14px 30px rgba(60,30,20,.14), inset 0 -4px 0 rgba(0,0,0,.06);white-space:nowrap;${css}`, html);
}
/** pastel background with soft floating dots (constant subtle motion); call .at(t) */
export function pastel(parent, {from = C.cream, mid = '#F8EAE2', to = C.blush} = {}) {
  const bg = div(parent, 'position:absolute;inset:0;overflow:hidden');
  const dots = [0, 1, 2, 3, 4, 5].map(i => div(bg, `position:absolute;width:${260 + i * 40}px;height:${260 + i * 40}px;border-radius:50%;left:${(i * 197) % 1000 - 100}px;background:${i % 2 ? 'rgba(255,255,255,.35)' : 'rgba(212,165,55,.08)'};filter:blur(30px)`));
  return {bg, at(t) { const f = t * 30; bg.style.background = `linear-gradient(${160 + Math.sin(f / 40) * 8}deg, ${from} 0%, ${mid} 50%, ${to} 100%)`;
    dots.forEach((d, i) => { d.style.top = (((i * 331 + f * (.6 + i * .15)) % 2200) - 200) + 'px'; }); }};
}
/** whip-pan a whole layer: in from the right over the first `inS` seconds, out to the left over the
 *  last `outS`, with fake motion blur. Apply to a wrapper element each frame. */
export function whip(el, lt, dur, {inS = 7 / 30, outS = 5 / 30, noIn = false, noOut = false} = {}) {
  let x = 0, b = 0;
  if (!noIn && lt < inS) { const e = E.outCubic(lt / inS); x = (1 - e) * 1080 * .9; b = 1 - e; }
  if (!noOut && lt > dur - outS) { const e = E.inCubic((lt - (dur - outS)) / outS); x = -e * 1080 * .9; b = e; }
  el.style.transform = `translateX(${x}px) scaleX(${1 + b * .25})`; el.style.filter = b > .02 ? `blur(${b * 14}px)` : '';
  return b;
}
/** sparkle ✦ */
export const sparkle = (parent, x, y, size = 70, color = C.gold) => div(parent, `position:absolute;left:${x}px;top:${y}px;font-size:${size}px;color:${color};font-family:${HEAVY}`, '✦');
/** heavy number with smear ghosts (for slam-ins); call .at(text, smear 0..1, scale, x) */
export function bigNumber(parent, {top = 900, size = 250, color = C.black} = {}) {
  const wrap = div(parent, 'position:absolute;inset:0');
  const base = `position:absolute;left:0;right:0;top:${top - size * .62}px;text-align:center;font-family:${HEAVY};font-size:${size}px;line-height:1.2;color:${color};letter-spacing:-8px;white-space:nowrap`;
  const ghosts = [2.6, 1.7].map(() => div(wrap, base)), main = div(wrap, base);
  return {wrap, main, at(text, smear = 0, scale = 1, x = 0) {
    wrap.style.transform = `translateX(${x}px)`;
    [main, ...ghosts].forEach(e => { if (e.textContent !== text) e.textContent = text; });
    ghosts.forEach((g, i) => { const sx = [2.6, 1.7][i]; g.style.display = smear > .02 ? '' : 'none';
      g.style.transform = `translateX(${smear * 260 * (i + 1)}px) scale(${scale * (1 + (sx - 1) * smear)},${scale})`; g.style.filter = `blur(${12 + smear * 30}px)`; g.style.opacity = .35 * smear; });
    main.style.transform = `scale(${scale * (1 + smear * .5)},${scale})`; main.style.filter = smear > .02 ? `blur(${smear * 18}px)` : '';
  }};
}
