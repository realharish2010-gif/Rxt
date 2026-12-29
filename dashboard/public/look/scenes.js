// What the engraved lines do at each place on the landing page. Numbers in, settings out: no reading of the page here (look/living.js does that),
// so scrolling back always gives exactly the same picture.
//   the opening   a landscape under the headline, with the heartbeat running through it and into the portrait's rim
//   the turn      the words leave, the portrait takes the middle, the land opens up round it
//   the disorder  the green sheet comes up: the eye drops low, the lines come loose and out of register, and stay calm round every piece of content
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const TURN = -34.4 * Math.PI / 180;

export function compose(u, s) {
  const { W, H, phone } = s, [cx, cy, unit] = s.at, side = phone ? -1 : 1;
  const gone = s.gone, p = smooth(0, 1, s.p), q = s.q, low = smooth(0.05, 0.75, q);
  u.uTime.value = s.time;

  // the eye: over the land at first, then further round the portrait, then down among the lines
  const f = phone ? W * 1.6 : H * 1.037, red = s.base;          // red: the height of the living line on the first screen
  const skyline = mix(mix(phone ? red - 0.076 * H : 0.512 * H, phone ? 0.2 * H : 0.42 * H, p), 0.4 * H, low), eye = mix(mix(1.75, phone ? 1.25 : 1.35, p), 0.62, low);
  const first = mix(phone ? 0.017 * H : 0.088 * H, phone ? 0.02 * H : 0.05 * H, p), last = mix(phone ? 0.63 * H : 0.39 * H, phone ? 0.86 * H : 0.72 * H, p);
  u.uCam.value.set(f, phone ? 0.42 * W : 0.42 * W, skyline, eye);
  u.uRows.value.set(first, last, phone ? 1.7 : 1.45, phone ? 0.75 : 0); u.uReach.value = phone ? 0.95 : 0.3; u.uBand.value = phone ? 1 : 0; u.uFan.value = phone ? 0.5 : 0.92;

  // the beats: their distance is fixed on the first screen, so the ridge stays where it was when the eye moves
  const step = Math.max(62, 112 * s.unit), high = Math.max(38, 74 * s.unit), ridge = f * 1.75 / (red - (phone ? red - 0.076 * H : 0.512 * H));
  u.uPulse.value.set(f / (ridge * step), u.uCam.value.y / step, high * (phone ? 1.25 : 1.5) * ridge / f * s.energy, ridge);
  u.uRoll.value = (phone ? 1.5 : 1.1) * s.energy;
  u.uTangle.value = smooth(0.12, 0.95, q); u.uDrift.value = s.drift; u.uShift.value.set(3.2, -2.4);

  // the headline, before the lines part
  u.uLand.value = s.land; u.uCarve.value.set(s.head[0], s.head[1], s.lift);

  // the living line and the portrait
  const ex = cx - 169.6 * unit;
  u.uJoin.value.set(ex, cy + side * 342 * unit, cy + side * 306 * unit, unit);
  u.uLive.value.set(clamp(ex - 128 * unit, 2, W + 60), side, high * mix(1, 1.3, s.land) * s.calm, step); u.uShown.value = s.shown < 1 ? ex * s.shown + 1 : 1e6;
  u.uDisc.value.set(cx, cy, 400 * unit, 6);
  const grown = unit / s.unit; s.coins.forEach((k, i) => u.uCoin.value[i].set(cx + k[0] * grown, cy + k[1] * grown, 61 * unit));
  const c = Math.cos(TURN), n = Math.sin(TURN), mx = cx - 6 * unit, my = cy - 30 * unit, far = 168 + s.part;
  u.uCapsTurn.value.set(c, n);
  u.uCapsAt.value[0].set(mx - far * unit * c, my - far * unit * n, 244 * unit, 186 * unit); u.uCapsAt.value[1].set(mx + far * unit * c, my + far * unit * n, 244 * unit, 186 * unit);

  // what stays clear: the words (while they are there), and everything on the green sheet
  for (let i = 0; i < u.uQuiet.value.length; i++) {
    const r = s.quiet[i], k = u.uQuietK.value[i];
    if (!r) { k.set(1, 0); continue; }
    u.uQuiet.value[i].set(r.x + r.w / 2, r.y + r.h / 2, r.w / 2, r.h / 2); k.set(r.soft, r.k);
  }
  u.uSeam.value = s.seam; u.uSoftTop.value = s.top; u.uAlpha.value = s.alpha;
  const foot = phone ? [0.835 * H, 0.89 * H] : [0.835 * H, 0.872 * H];
  u.uFade.value.set(mix(foot[0], 1.02 * H, gone), mix(foot[1], 1.1 * H, gone));
  u.uWide.value = phone ? 0.92 : 1;
  u.uGlint.value = mix(-0.2 * W, 1.6 * W, s.glint);
  u.uLens.value.set(s.lens[0], s.lens[1], s.lens[2]);
  u.uHand.value.set(s.hand[0], s.hand[1], phone ? 92 : 130, s.hand[2]);
}
