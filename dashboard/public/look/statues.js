// What each line sculpture does with the scroll: numbers in, settings out, no reading of the page (look/sculptures.js does that), so scrolling back
// always gives exactly the same picture.
import { FORMS } from "/look/forms.js";
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
// where a piece is: moved, turned (round z, then x, then y), scaled
export function put(m, i, [x, y, z], [rx, ry, rz], s) {
  const a = Math.cos(rx), b = Math.sin(rx), c = Math.cos(ry), d = Math.sin(ry), e = Math.cos(rz), f = Math.sin(rz), k = s === undefined ? 1 : s, o = i * 16;
  // R = Rz Rx Ry
  m[o] = k * (e * c - f * b * d); m[o + 1] = k * (f * c + e * b * d); m[o + 2] = k * (-a * d); m[o + 3] = 0;
  m[o + 4] = k * (-f * a); m[o + 5] = k * (e * a); m[o + 6] = k * b; m[o + 7] = 0;
  m[o + 8] = k * (e * d + f * b * c); m[o + 9] = k * (f * d - e * b * c); m[o + 10] = k * (a * c); m[o + 11] = 0;
  m[o + 12] = x; m[o + 13] = y; m[o + 14] = z; m[o + 15] = 1;
}
const INKS = ["#e3bd6c", "#f3ebd8", "#5fb48b", "#d2603d", "#06301f", "#e3bd6c", "#f3ebd8", "#5fb48b"];
export const KITS = { reel: ["gullak", "umbrella"], approve: ["stamp"], learn: ["buddy"] };
export const LOOK = { ground: "#0b4a33", inks: INKS };
// works out the forms of one sculpture, a few lines at a time
export function* carve(name, phone) {
  const made = {}, forms = {}; KITS[name].forEach((k) => { made[k] = FORMS[k](phone); }); const most = Math.max(...Object.values(made).map((f) => f.lines.length));
  for (const k of KITS[name]) forms[k] = yield* made[k].done(most); return forms;
}
function stage(E, s, rise, wide) { const u = E.set; u.uRise.value = rise; u.uAt.value.set(s.at[0], s.at[1]); u.uScale.value = s.size; u.uFlat.value.set(s.reach || s.W * 0.62, s.reach ? s.reach * 0.8 : s.H * 0.46); u.uFar.value = s.size * 7; u.uWide.value = s.size * wide * (s.phone ? 1.3 : 1); u.uAlpha.value = 1; u.uEdge.value.set(20, 20, 0, 0); }

// under the Reels. s.k: how far the sheet has carried it, 0 below the screen, 1 above it · s.other: from the gullak to the umbrella
export function reel(E, s) {
  const k = s.k, o = s.other || 0, rise = smooth(0.12, 0.46, k) * (1 - smooth(0.74, 1, k)), drop = smooth(0.4, 0.66, k), sway = 0.04 * Math.sin(s.time * 0.5) + 0.14 * (s.mouse || 0), pot = E.kits.reel.forms.gullak, rain = E.kits.reel.forms.umbrella;
  put(pot.body, 0, [0, -0.12, 0], [0.32, 0.5 - 2.6 * (k - 0.5) + sway, 0]);
  const fall = 1 - drop; put(pot.pieces, 1, [0.62 * Math.sin(fall * 1.5), 0.68 + 0.9 * fall - 0.34 * fall * fall, 0.64 + 0.1 * fall], [-0.1, 1.45 * fall, -0.3 * fall], 1);          // the coin comes round on its edge and drops into the slot
  put(rain.body, 0, [0.05, 0.12, 0], [0.34, 0.3, -0.36 + 0.5 * sway]); put(rain.pieces, 0, [0, 0, 0], [0, -3.4 * (k - 0.5) + 2 * sway, 0]);
  E.show("reel", "gullak", "umbrella", o); stage(E, s, rise * (1 - 0.5 * Math.sin(Math.PI * o)), 0.0088);
}
// at Approve. The stamp comes up, shows its face, goes down on the sheet and leaves its mark
export function approve(E, s) {
  const k = s.k, rise = smooth(0.04, 0.3, k) * (1 - smooth(0.84, 1, k)), show = smooth(0.16, 0.36, k) * (1 - smooth(0.4, 0.53, k)), down = smooth(0.46, 0.57, k) * (1 - smooth(0.59, 0.76, k)), off = smooth(0.59, 0.78, k), c = E.kits.approve.forms.stamp;
  put(c.body, 0, [0, -0.72, 0], [0.5, 0.25 - 0.5 * k + 0.14 * (s.mouse || 0), 0]);
  put(c.pieces, 0, [0.12 * (1 - down) + 0.36 * off, 0.42 * (1 - down) + 0.3 * show + 0.16 * off, -0.3 * off], [-1.5 * show - 0.12 * off, 1.4 - 3 * k, -0.16 * (1 - down) - 0.22 * off]); put(c.pieces, 1, [0, 0, 0], [0, 0.3, 0], k > 0.58 ? 1 : 0.0001); put(c.pieces, 11, [0.1 * (1 - down) + 0.34 * off, 0, -0.3 * off], [0, 0, 0], 1 - 0.25 * (1 - down));
  if (s.post) {                                            // on a phone: seen from above, over the post, down on its seal. What it leaves is that seal (look/sculptures.js), so its own mark stays away
    s.reach = s.size * 1.1; put(c.body, 0, [0, 0, 0], [1.02, 0.25 - 0.5 * k, 0]); put(c.pieces, 1, [0, 0, 0], [0, 0, 0], 0.0001);
    put(c.pieces, 11, [0, 0, 0], [0, 0, 0], 0.0001);          // and so do the rings under it: they would lie over the words of the post
    const side = clamp(s.room - 0.82, -0.1, 0.3);             // how far beside the seal it waits, so that it is never cut by the edge of the screen
    put(c.pieces, 0, [side * (1 - down) + (clamp(s.room - 1, -0.2, 0.18) - side) * off, 0.62 * (1 - down) + 0.2 * show + 0.1 * off, 0.1 * (1 - down) - 0.62 * off], [-1.25 * show - 0.16 * off, 1.4 - 3 * k, -0.24 * (1 - down) + 0.03 * off]);
  }
  E.show("approve", "stamp"); stage(E, s, rise, 0.0088);
}
// at Learn. The coins come back one by one, and Buddy leans on them
export function learn(E, s) {
  const k = s.k, stays = s.phone ? 1 : 0, rise = smooth(0.06, 0.4, k) * (1 - smooth(0.86, 1, k) * (1 - stays)), c = E.kits.learn.forms.buddy, wave = smooth(0.4, 0.55, k) * (1 - smooth(0.8, 0.95, k) * (1 - stays)), t = s.time;      // on a phone he stands on the strip, and leaves with it
  put(c.body, 0, [0.02, 0.2, 0], [0.16, -0.32 + 0.5 * k + 0.02 * Math.sin(t * 0.6) + 0.12 * (s.mouse || 0), 0]);
  const x = 0.42, lean = 0.1; put(c.pieces, 0, [x, 0.02 * Math.sin(t * 1.3), 0], [0, 0, lean]);
  const arm = (i, s2, a, b) => { const p = [s2 * 0.97, -0.1], C = Math.cos(lean), S = Math.sin(lean); put(c.pieces, i, [x + C * p[0] - S * p[1], S * p[0] + C * p[1], 0], [b || 0, 0, a]); };
  arm(1, -1, -0.95, 0.2); arm(2, 1, mix(0.35, 2.55 + 0.22 * Math.sin(t * 3.2), wave)); put(c.pieces, 5, [x, 0.02 * Math.sin(t * 1.3), 0], [0, 0, lean]);
  [[3, -1], [4, 1]].forEach(([i, q]) => put(c.pieces, i, [x + q * 0.36 + 0.08, -0.92 + q * 0.03, 0], [0, q * 0.25, 0]));
  for (let i = 0; i < 5; i++) { const d = smooth(0.2 + i * 0.08, 0.36 + i * 0.08, k), up = 1 - d; put(c.pieces, 6 + i, [-1.12 + 0.03 * Math.sin(i * 2.3), -1.37 + 0.152 * i + 1.6 * up * up, 0.12 + 0.03 * Math.cos(i * 1.7)], [0.7 * up, i * 0.8 + 2 * up, 0.5 * up]); }
  put(c.pieces, 11, [0, 0, 0], [0, 0, 0]);
  E.show("learn", "buddy"); stage(E, s, rise, 0.0092); if (stays) E.set.uEdge.value.y = 6;
}
