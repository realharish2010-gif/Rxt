// Generates a license-free music bed + SFX as 16-bit WAV files (pure JS, no deps).
// Music: 120 BPM (one beat = 15 frames @30fps) so scene cuts land on beats.
import fs from "node:fs";
import path from "node:path";

const SR = 44100;
const OUT = path.resolve("public/audio");
fs.mkdirSync(OUT, { recursive: true });

function writeWav(file, L, R = L) {
  const n = L.length, buf = Buffer.alloc(44 + n * 4);
  buf.write("RIFF", 0); buf.writeUInt32LE(36 + n * 4, 4); buf.write("WAVE", 8);
  buf.write("fmt ", 12); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22);
  buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 4, 28); buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34);
  buf.write("data", 36); buf.writeUInt32LE(n * 4, 40);
  for (let i = 0; i < n; i++) {
    buf.writeInt16LE(Math.round(Math.max(-1, Math.min(1, L[i])) * 32767), 44 + i * 4);
    buf.writeInt16LE(Math.round(Math.max(-1, Math.min(1, R[i])) * 32767), 46 + i * 4);
  }
  fs.writeFileSync(path.join(OUT, file), buf);
  console.log("wrote", file, (n / SR).toFixed(2) + "s");
}

// deterministic noise
let seed = 12345;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296) * 2 - 1;
const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);

// ---------- MUSIC BED ----------
const BPM = 120, beat = 60 / BPM, DUR = 41;
const N = Math.floor(DUR * SR);
const L = new Float32Array(N), R = new Float32Array(N);
const add = (buf, start, arr, gain) => {
  const s = Math.floor(start * SR);
  for (let i = 0; i < arr.length && s + i < N; i++) buf[s + i] += arr[i] * gain;
};
const both = (t, arr, g, pan = 0) => { add(L, t, arr, g * (1 - pan)); add(R, t, arr, g * (1 + pan)); };

const kick = (() => { const n = 0.35 * SR, a = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; const f = 45 + 110 * Math.exp(-t * 30); ph += 2 * Math.PI * f / SR;
    a[i] = Math.sin(ph) * Math.exp(-t * 7); } return a; })();
const hat = (() => { const n = 0.06 * SR, a = new Float32Array(n); let prev = 0;
  for (let i = 0; i < n; i++) { const x = rnd(); a[i] = (x - prev) * Math.exp(-i / SR * 70); prev = x; } return a; })();
const clap = (() => { const n = 0.2 * SR, a = new Float32Array(n);
  for (let i = 0; i < n; i++) { const t = i / SR; const env = Math.exp(-t * 18) + 0.6 * Math.exp(-Math.max(0, t - 0.012) * 40) * (t > 0.012);
    a[i] = rnd() * env * 0.6; } return a; })();
const pluck = (freq, dur, bright = 1) => { const n = Math.floor(dur * SR), a = new Float32Array(n);
  for (let i = 0; i < n; i++) { const t = i / SR; const env = Math.min(1, t * 200) * Math.exp(-t * 6);
    a[i] = env * (Math.sin(2 * Math.PI * freq * t) + 0.35 * bright * Math.sin(4 * Math.PI * freq * t) * Math.exp(-t * 10)
      + 0.15 * bright * Math.sin(6 * Math.PI * freq * t) * Math.exp(-t * 14)); } return a; };
const bass = (freq, dur) => { const n = Math.floor(dur * SR), a = new Float32Array(n);
  for (let i = 0; i < n; i++) { const t = i / SR; const env = Math.min(1, t * 150) * Math.exp(-t * 3.5);
    a[i] = env * Math.tanh(1.8 * Math.sin(2 * Math.PI * freq * t)); } return a; };

// I–vi–IV–V in C, cheerful
const chords = [[60, 64, 67, 72], [57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67]];
const roots = [36, 33, 29, 31];
const bars = Math.ceil(DUR / (beat * 4));
for (let bar = 0; bar < bars; bar++) {
  const t0 = bar * beat * 4, ci = bar % 4;
  const outro = t0 >= 38;
  for (let b = 0; b < 4; b++) {
    const t = t0 + b * beat;
    if (t > DUR - 0.5) break;
    if (!outro) both(t, kick, 0.55);
    if (b % 2 === 1 && !outro) both(t, clap, 0.18);
    both(t + beat / 2, hat, 0.12, 0.3);
    both(t + beat / 4 * 3, hat, 0.05, -0.3);
    // bass on 1 and the "and" of 2
    both(t, bass(mtof(roots[ci]), beat * 0.9), 0.16);
  }
  // plucky chord arpeggio on 8ths
  const ch = chords[ci];
  for (let s = 0; s < 8; s++) {
    const t = t0 + s * beat / 2; if (t > DUR - 0.3) break;
    const note = ch[[0, 2, 1, 3, 2, 1, 3, 2][s]] + 12;
    both(t, pluck(mtof(note), 0.4), 0.07, s % 2 ? 0.4 : -0.4);
  }
}
// gentle fade out at the end
for (let i = 0; i < N; i++) {
  const t = i / SR; const g = t > DUR - 2.5 ? Math.max(0, (DUR - t) / 2.5) : 1;
  L[i] = Math.tanh(L[i] * 1.1) * g * 0.85; R[i] = Math.tanh(R[i] * 1.1) * g * 0.85;
}
writeWav("music.wav", L, R);

// ---------- SFX ----------
{ // whoosh: band-passed noise sweep
  const n = Math.floor(0.45 * SR), a = new Float32Array(n); let lp = 0, bp = 0;
  for (let i = 0; i < n; i++) { const t = i / n; const env = Math.sin(Math.PI * Math.pow(t, 0.7));
    const fc = 300 + 3500 * Math.sin(Math.PI * t); const k = 2 * Math.sin(Math.PI * fc / SR);
    const x = rnd(); lp += k * bp; const hp = x - lp - 0.5 * bp; bp += k * hp; a[i] = bp * env * 0.7; }
  writeWav("whoosh.wav", a);
}
{ // pop: quick pitch-drop sine blip
  const n = Math.floor(0.14 * SR), a = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; const f = 900 * Math.exp(-t * 25) + 300; ph += 2 * Math.PI * f / SR;
    a[i] = Math.sin(ph) * Math.min(1, t * 400) * Math.exp(-t * 30) * 0.8; }
  writeWav("pop.wav", a);
}
{ // coin: two-tone bell "ching"
  const n = Math.floor(0.5 * SR), a = new Float32Array(n);
  for (let i = 0; i < n; i++) { const t = i / SR; const f = t < 0.07 ? 1975 : 2637;
    a[i] = (Math.sin(2 * Math.PI * f * t) + 0.4 * Math.sin(2 * Math.PI * f * 2.76 * t) * Math.exp(-t * 20)) * Math.exp(-t * 9) * 0.35; }
  writeWav("coin.wav", a);
}
{ // boom/impact for the big number landing
  const n = Math.floor(0.6 * SR), a = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; const f = 40 + 80 * Math.exp(-t * 12); ph += 2 * Math.PI * f / SR;
    a[i] = (Math.sin(ph) * 0.9 + rnd() * 0.25 * Math.exp(-t * 25)) * Math.exp(-t * 5); }
  writeWav("impact.wav", a);
}
