// The flat print of the whole RXT note on the landing page's last sheet: frame, fine lines, numerals and small print, drawn once with the page's own
// lettering. The rosette, the foil and the paper's light come from the lathe (look/lathe.js).
export function flat(W, H, k, phone, border, corner, set, face) {          // W, H: the note in px · k: how fine · border: how far in the frame lies · corner: radius of a corner rosette, set: how far in it sits
  const c = document.createElement("canvas"), g = c.getContext("2d"); c.width = Math.round(W * k); c.height = Math.round(H * k); g.scale(k, k);
  const G = "#0b4a33", LEAF = "#1c7a55", O = "#a06a1c", RED = "#9c3f27", INK = "#12261c", cx = W / 2, cy = H / 2, ox = face.oval[0], oy = face.oval[1];
  // the sheet's lines: green on one side, ochre on the other, and none under the rosette or the corners
  const tone = g.createLinearGradient(0, 0, W, 0); tone.addColorStop(0.1, LEAF); tone.addColorStop(0.9, O);
  g.save(); g.beginPath(); g.rect(border + 6, border + 6, W - 2 * border - 12, H - 2 * border - 12); for (let i = 0; i <= 120; i++) { const t = i / 120 * Math.PI * 2, u = Math.cos(t), v = Math.sin(t), n = face.shape, r = Math.pow(Math.pow(Math.abs(u), n) + Math.pow(Math.abs(v), n), -1 / n); g[i ? "lineTo" : "moveTo"](cx + ox * r * u, cy + oy * r * v); } [[set, set], [W - set, set], [set, H - set], [W - set, H - set]].forEach((q) => { g.moveTo(q[0] + corner * 1.12, q[1]); g.arc(q[0], q[1], corner * 1.12, 0, 7, true); }); g.clip("evenodd");
  g.strokeStyle = tone; g.lineWidth = 0.75; g.globalAlpha = 0.5;
  for (let y = border; y < H - border; y += phone ? 6.4 : 8.6) { g.beginPath(); for (let x = border; x <= W - border; x += 6) { const v = y + 5 * Math.sin(x * 0.011 + y * 0.02) + 2.6 * Math.sin(x * 0.027 - y * 0.035); if (x > border) g.lineTo(x, v); else g.moveTo(x, v); } g.stroke(); }
  g.restore();
  // the frame: a heavy rule, a light one, and a rope of small arcs between them
  g.strokeStyle = G; [[0, 1.8], [phone ? 7 : 10, 0.8]].forEach((q) => { g.lineWidth = q[1]; g.strokeRect(border + q[0], border + q[0], W - 2 * (border + q[0]), H - 2 * (border + q[0])); });
  const step = phone ? 7 : 10, a = border + step / 2; g.lineWidth = 0.7; g.globalAlpha = 0.8;
  const arcs = (x0, y0, x1, y1) => { const L = Math.hypot(x1 - x0, y1 - y0), n = Math.round(L / step), ux = (x1 - x0) / L, uy = (y1 - y0) / L; [1, -1].forEach((s) => { g.beginPath(); for (let i = 0; i <= n * 8; i++) { const d = i / (n * 8) * L, h = s * step * 0.42 * Math.sin(d / step * Math.PI); g[i ? "lineTo" : "moveTo"](x0 + ux * d - uy * h, y0 + uy * d + ux * h); } g.stroke(); }); };
  arcs(a, a, W - a, a); arcs(a, H - a, W - a, H - a); arcs(a, a, a, H - a); arcs(W - a, a, W - a, H - a); g.globalAlpha = 1;
  // what it says: only words the page already has
  const say = (text, x, y, size, font, ink, gap, side) => { g.font = font.replace("$", size); g.fillStyle = ink; g.textAlign = side || "center"; g.textBaseline = "middle"; if ("letterSpacing" in g) g.letterSpacing = (gap || 0) + "px"; g.fillText(text, x, y); };
  [[set, set], [W - set, set], [set, H - set], [W - set, H - set]].forEach((q) => say("3", q[0], q[1] + corner * 0.03, corner * 0.86, face.cut, INK));
  if (phone) { say("RXT", cx, set - 13, 27, face.cut, G); say("Financial Health Clinic", cx, set + 11, 11.5, face.data, G); say("Three posts a day,", cx, H - set - 9, 16.5, face.italic, RED); say("every day", cx, H - set + 10, 16.5, face.italic, RED); }
  else {
    const x = set + corner * 1.35; say("RXT", x, set - corner * 0.56, corner * 0.72, face.cut, G, 0, "left"); say("Financial", x + 1, set - corner * 0.05, corner * 0.26, face.data, G, 0, "left"); say("Health Clinic", x + 1, set + corner * 0.28, corner * 0.26, face.data, G, 0, "left");
    say("Three posts a day,", W - x, H - set - corner * 0.02, corner * 0.42, face.italic, RED, 0, "right"); say("every day", W - x, H - set + corner * 0.48, corner * 0.42, face.italic, RED, 0, "right");
  }
  return c;
}
