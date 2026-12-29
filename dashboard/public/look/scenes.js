// What the engraved lines do at each place on the landing page. Numbers in, settings out: no reading of the page here (look/living.js does that),
// so scrolling back always gives exactly the same picture. Places are measured on the sheet the lines are printed on, from the top of the opening,
// not on the screen: the browser scrolls the sheet and the lines together, and a late frame can never show them in the wrong place.
//   the opening   a landscape under the headline, with the heartbeat running through it and into the portrait's rim
//   the turn      the words leave, the portrait takes the middle, the land opens up round it
//   the disorder  the green sheet comes up: the eye drops low, the lines come loose and out of register, and stay calm round every piece of content
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

export function compose(u, s) {
  const { W, H, phone } = s, [cx, cy, unit] = s.at, side = phone ? -1 : 1;
  const settle = s.energy * (1 - 0.9 * smooth(0, 0.42, s.q));     // the beats lie down as the lines come loose: no spikes left standing between the strands
  const p = smooth(0, 1, s.p), low = phone ? 0 : smooth(0.05, 0.7, s.q);          // on a phone the portrait fills the screen by then, so the eye stays up
  u.uTime.value = s.time;

  // the eye: over the land at first, then further round the portrait, then down among the lines
  const f = phone ? W * 1.6 : H * 1.037, red = s.base;          // red: the height of the living line on the first screen
  const skyline = mix(mix(phone ? red - 0.066 * H : 0.512 * H, phone ? 0.2 * H : 0.42 * H, p), 0.4 * H, low), eye = mix(mix(1.75, phone ? 1.3 : 1.35, p), 0.62, low);
  const first = mix(phone ? 0.016 * H : 0.088 * H, phone ? 0.02 * H : 0.05 * H, p), last = mix(phone ? 0.62 * H : 0.39 * H, phone ? 0.86 * H : 0.72 * H, p);
  u.uCam.value.set(f, 0.42 * W, skyline, eye);
  u.uRows.value.set(first, last, phone ? 1.55 : 1.45, phone ? 0.35 : 0);

  // the beats: their distance is fixed on the first screen, so the ridge stays where it was when the eye moves. On a phone they are fewer, broader and calmer
  const step = Math.max(62, 112 * s.unit), high = Math.max(38, 74 * s.unit), ridge = f * 1.75 / (red - (phone ? red - 0.076 * H : 0.512 * H));
  u.uPulse.value.set(f / (ridge * step), 0.42 * W / step, high * (phone ? 0.8 : 1.5) * ridge / f * settle, ridge);
  u.uRoll.value = (phone ? 1.6 : 1.1) * settle;
  u.uReach.value = phone ? 0.95 : 0.3; u.uFar.value = phone ? 0.32 : 0.7; u.uFan.value = phone ? 0.62 : 0.8; u.uLean.value = phone ? 0.2 : 0.62; u.uSoft.value.set(phone ? 0.105 : 0.05, phone ? 3.8 : 3.4); u.uBand.value = phone ? 1 : 0;

  // the lines come loose. Until they are, the stretch they are spread over stands still; then it follows the reader down the sheet
  u.uTangle.value = phone ? 0.62 * smooth(0, 1, s.q) : smooth(0.08, 0.78, s.q); u.uWild.value = 1; u.uShift.value.set(3.2, -2.4);
  if (phone) u.uStrand.value.set(-0.06 * H, 1.12 * H, 0); else u.uStrand.value.set(Math.max(0, (s.q - 0.8) * H), 2.3 * H, 0);

  // the headline, before the lines part
  u.uLand.value = s.land; u.uCarve.value.set(s.head[0], s.head[1], s.lift);

  // the living line and the portrait
  const ex = cx - 169.6 * unit;
  u.uJoin.value.set(ex, cy + side * 342 * unit, cy + side * 306 * unit, unit);
  u.uLive.value.set(clamp(ex - 128 * unit, 2, W + 60), side, high * mix(1, 1.3, s.energy) * s.calm, step); u.uShown.value = s.shown < 1 ? ex * s.shown + 1 : 1e6;
  u.uDisc.value.set(cx, cy, 400 * unit, 6);

  quiet(u, s.quiet);
  u.uSoftTop.value = s.top; u.uAlpha.value = s.alpha;
  const foot = phone ? [0.835 * H, 0.89 * H] : [0.835 * H, 0.872 * H], away = s.gone * 3 * H;           // clear paper under the buttons while they are there
  // a phone's lines always thin out before the foot of the screen: when its address bar slides away there is more paper below, and no line may end in a cut
  u.uFade.value.set(phone ? Math.min(foot[0] + away, 0.9 * H) : foot[0] + away, phone ? Math.min(foot[1] + away, 0.99 * H) : foot[1] + away);
  u.uWide.value = phone ? 0.92 : 1; u.uGlint.value = mix(-0.2 * W, 1.6 * W, s.glint);
  u.uLens.value.set(s.lens[0], s.lens[1], s.lens[2]); u.uHand.value.set(s.hand[0], s.hand[1], phone ? 92 : 130, s.hand[2]);
}

// a phone's green sheet is full of words, so it gets two loose strands where there is room for them: over its top edge and at its foot, measured
// from the top of that sheet. They calm down as it is read
export function loose(u, s) {
  const { W, H, tall } = s;
  u.uTime.value = s.time; u.uCam.value.set(W, W / 2, 0, 1); u.uPulse.value.set(1, 0, 0, 7); u.uLand.value = u.uTangle.value = 1; u.uShift.value.set(2.4, -1.8);
  u.uStrand.value.set(-200, 2 * (tall - 98), -0.24); u.uWild.value = mix(0.34, 0.18, smooth(0, 0.9, s.read)); quiet(u, s.quiet);
  u.uSoftTop.value = -60; u.uAlpha.value = s.alpha; u.uWide.value = 0.92; u.uGlint.value = mix(-0.2 * W, 1.6 * W, s.glint); u.uHand.value.set(0, 0, 92, 0);
}

// what stays clear: the words while they are there, and everything on the green sheet
function quiet(u, list) {
  for (let i = 0; i < u.uQuiet.value.length; i++) {
    const r = list[i], k = u.uQuietK.value[i];
    if (!r) { k.set(1, 0); continue; }
    u.uQuiet.value[i].set(r.x + r.w / 2, r.y + r.h / 2, r.w / 2, r.h / 2); k.set(r.soft, r.k);
  }
}
