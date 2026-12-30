// What the engraved lines do on the green sheet under the opening. Numbers in, settings out: no reading of the page here (look/living.js does that), so
// scrolling back always gives exactly the same picture. Places are measured on the sheet, not on the screen: the browser scrolls the sheet and its lines
// together, and a late frame can never show them in the wrong place.
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

// a computer: the lines come up flat with the sheet, then loosen into strands that part around the headline and the Reels. come: how far the sheet has come up
export function strands(u, s) {
  const { W, H } = s; u.uTime.value = s.time;
  u.uCam.value.set(H * 1.037, 0.42 * W, -0.1 * H, 0.62); u.uRows.value.set(0.06 * H, H, 1.2, 0); u.uPulse.value.set(1, 0, 0, 3.4); u.uRoll.value = 0.4;
  u.uTangle.value = smooth(0.12, 0.95, s.come); u.uWild.value = 0.7; u.uShift.value.set(3.2, -2.4); u.uStrand.value.set(Math.max(-H, (s.come - 1.8) * H), 2.3 * H, 0);
  rest(u, s, 1, 130);
}
// a phone's green sheet is full of words, so it gets two loose strands where there is room for them: over its top edge and at its foot. They calm down as it is read
export function loose(u, s) {
  const { W, tall } = s; u.uTime.value = s.time; u.uCam.value.set(W, W / 2, 0, 1); u.uPulse.value.set(1, 0, 0, 7);
  u.uLand.value = u.uTangle.value = 1; u.uShift.value.set(2.4, -1.8); u.uStrand.value.set(-200, 2 * (tall - 98), -0.24); u.uWild.value = mix(0.34, 0.18, smooth(0, 0.9, s.read));
  rest(u, s, 0.92, 92);
}
function rest(u, s, wide, reach) {
  for (let i = 0; i < u.uQuiet.value.length; i++) {               // what stays clear: everything there is to read, see or press on that sheet
    const r = s.quiet[i], k = u.uQuietK.value[i]; if (!r) { k.set(1, 0); continue; } u.uQuiet.value[i].set(r.x + r.w / 2, r.y + r.h / 2, r.w / 2, r.h / 2); k.set(r.soft, 1);
  }
  u.uSoftTop.value = -60; u.uAlpha.value = s.alpha; u.uWide.value = wide; u.uGlint.value = mix(-0.2 * s.W, 1.6 * s.W, s.glint); u.uHand.value.set(s.hand[0], s.hand[1], reach, s.hand[2]);
}
