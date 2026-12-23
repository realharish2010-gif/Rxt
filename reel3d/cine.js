// RXT camera crew + places for the web 3D Reels: the Three.js twin of
// reel_helpers/cinematography/scripts/film.py (read reel_helpers/cinematography/SKILL.md for the
// rules: about 4 genuinely different places, a varied shot list, motivated moves, clean transitions).
// Everything is a pure function of t, like the rest of the kit.
//
//   const C = await import('/reel3d/cine.js');
//   const D = C.director();
//   const home = D.place('home', {sky: 'dusk'});        // a THREE.Group: add the place's meshes to it
//   home.add(...);                                       // or build with /reel3d/places.js
//   D.shot(0, 3, 'home', buddy.g, {size: 'wide', angle: 'high', move: 'dolly_in'});
//   D.shot(3, 6, 'street', buddy2.g, {size: 'close', move: 'arc_left', into: 'whip_right'});
//   ...
//   const animate = t => { ...pose every character for time t (pure function of t)... };
//   frame(t) { const s = D.at(t, animate); ... }   // at() poses the characters itself: shot-start
//                                                  // framing, then time t, so any frame order works
//   D.check(duration) returns the problems (empty = PASS); call it once after the shots and console.log it.
import * as K from './kit.js';
import * as Wd from './world.js';
const {THREE, cam, stage, scene, key, hemi} = K;

// frame height as a multiple of the subject's height, eye point as a share of its height
export const SIZES = {establishing: [12, .5], wide: [6.5, .5], full: [3.4, .55], medium: [2.4, .6], close: [1.65, .6], ecu: [.95, .62]};
const ORDER = Object.keys(SIZES);
const FOV = {establishing: 50, wide: 44, full: 38, medium: 34, close: 30, ecu: 26};   // vertical degrees
export const ANGLES = {eye: 3, low: -14, worm: -30, high: 26, top: 78, ots: 6};
export const MOVES = ['static', 'dolly_in', 'dolly_out', 'truck_left', 'truck_right', 'arc_left', 'arc_right', 'crane_up',
  'crane_down', 'pedestal_up', 'pedestal_down', 'tilt_up', 'tilt_down', 'pan_left', 'pan_right', 'dolly_zoom', 'track'];
// between two places a cut, match or smash becomes a blend: the picture never jumps from place to place
export const INTO = ['cut', 'match', 'blend', 'whip_left', 'whip_right', 'dip', 'push', 'defocus', 'smash'];
// seconds either side of the change where both places show, mixed
const MIX = {blend: .24, defocus: .2, push: .14, dip: 0};
// how the first shot arrives: [seconds to land, kick on landing] (same as film.py OPENERS)
export const OPENERS = {rush: [.9, .45], drop: [1.2, 0], rise: [1.1, 0], reveal: [1.1, 0], orbit: [1.1, 0], snap: [.4, .9], none: [0, 0]};
const UP = new THREE.Vector3(0, 1, 0);
const smoother = u => { u = Math.min(Math.max(u, 0), 1); return u * u * u * (u * (u * 6 - 15) + 10); };
const EASE = {inout: smoother, out: u => 1 - (1 - Math.min(Math.max(u, 0), 1)) ** 3, in: u => Math.min(Math.max(u, 0), 1) ** 3,
  linear: u => Math.min(Math.max(u, 0), 1)};
const breath = (t, s, a) => new THREE.Vector3(Math.sin(t * .83 + s) * .6 + Math.sin(t * 1.91 + s * 2.3) * .3,
  Math.sin(t * .67 + s * 1.3) * .6 + Math.sin(t * 2.33 + s * .4) * .3, Math.sin(t * .71 + s * 2.9) * .6).multiplyScalar(a);

// light effects (lighter cousin of film.py's FLASH): a hit (bloom and colour pulse plus a soft
// anamorphic streak band) on the opener's landing, smash cuts and D.flash(t); a coloured light leak
// down the left edge during the opener. Never a white flash. flash: 0 off, .8 default, 1 loud.
export function director({handheld = .3, energy = 1, opener = 'rush', flash = .8, streak = '255,200,150', leak = '255,140,60'} = {}) {
  const places = {}, shots = [], flashes = [];
  let mixEl = null, mixG = null, dipEl = null, leakEl = null, streakEl = null;
  // the kit's own lighting, restored for theme places so no earlier place's fog or light leaks in
  const base = {fog: scene.fog, key: key.intensity, hemi: hemi.intensity, ground: Wd.ground.material.color.clone()};
  const D = {
    /** A place: a THREE.Group added to the scene, shown only while one of its shots is on.
     *  sky: a world.sky preset for this place (fog: its fog on/off); theme: a kit theme (setTheme)
     *  instead, with the kit's default lights and no fog. */
    place(name, {sky = null, theme = null, fog = true} = {}) {
      const g = new THREE.Group(); g.name = 'place_' + name; g.visible = false; scene.add(g);
      places[name] = {g, sky, theme, fog};
      return g;
    },
    /** A light hit at t s (the big reveal or payoff; the opener and smash cuts get one already). */
    flash(t, strength = 1) { flashes.push([t, strength]); },
    /** One shot from t0 to t1 s. subject: an Object3D (its world box frames the shot) or [x, y, z]
     *  with opts.height. opts like film.py: size angle move amount ease yaw frame into rack roll
     *  over (ots) pos/look (exact camera) open (first shot only: rush drop rise reveal orbit snap none;
     *  default the director's opener) note. into adds defocus and smash. */
    shot(t0, t1, place, subject, o = {}) {
      if (!places[place]) throw new Error(`place ${place} is not built`);
      const s = Object.assign({size: 'medium', angle: 'eye', move: 'static', amount: 1, ease: 'inout', yaw: null, frame: 'auto',
        into: 'cut', rack: [], roll: 0, over: null, pos: null, look: null, open: null, height: null, note: ''}, o, {t0, t1, place, subject});
      if (!SIZES[s.size]) throw new Error('size: ' + ORDER.join(' '));
      for (const m of s.move.split('+')) if (!MOVES.includes(m)) throw new Error('move: ' + MOVES.join(' '));
      if (!INTO.includes(s.into)) throw new Error('into: ' + INTO.join(' '));
      if (s.open != null && !OPENERS[s.open]) throw new Error('open: ' + Object.keys(OPENERS).join(' '));
      s.i = shots.length; shots.push(s); shots.sort((a, b) => a.t0 - b.t0); shots.forEach((x, i) => x.i = i);
      return s;
    },
    shots, places,
    /** Sets the camera, the visible place and its sky for time t. Returns {shot, u (0..1 in the shot)}.
     *  animate(t): poses every character for time t. at() calls it at the shot's start (to frame the
     *  shot) and then at t, so a static shot holds still and a track follows from where the subject
     *  began, whatever order frames are rendered in. Without it, pose the characters before calling
     *  at() (the shot is then framed on where the subject is now). */
    at(t, animate = null) {
      let i = shots.findIndex(s => t < s.t1); if (i < 0) i = shots.length - 1;
      const m = D.mixAt(t, i);
      if (!mixEl) {
        mixEl = document.createElement('canvas'); mixEl.width = K.renderer.domElement.width; mixEl.height = K.renderer.domElement.height;
        mixEl.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;opacity:0'; mixG = mixEl.getContext('2d');
        stage.insertBefore(mixEl, K.$('vig'));
      }
      if (m) {          // the other place, drawn first and laid over this one by its weight
        D._set(m.i, t, animate); K.draw();
        mixG.drawImage(K.renderer.domElement, 0, 0, mixEl.width, mixEl.height);
      }
      mixEl.style.opacity = m ? m.w.toFixed(3) : 0;
      const r = D._set(i, t, animate);
      mixEl.style.filter = K.renderer.domElement.style.filter;
      return r;
    },
    /** How shot i arrives, with cuts between places turned into blends. */
    into(i) {
      const s = shots[i], a = shots[i - 1];
      return a && a.place !== s.place && ['cut', 'match', 'smash'].includes(s.into) ? 'blend' : s.into;
    },
    /** The blend at time t while shot i is on: {i: the other shot, w: how much of it shows}, or null. */
    mixAt(t, i) {
      for (const [k, o] of [[i, i - 1], [i + 1, i + 1]]) {
        const s = shots[k], a = shots[k - 1];
        if (!s || !a) continue;
        const x = D.into(k);
        if (a.place === s.place && x !== 'blend') continue;
        const half = Math.min(MIX[x] ?? .1, (a.t1 - a.t0) / 3, (s.t1 - s.t0) / 3), dt = Math.abs(t - s.t0);
        if (dt < half) return {i: o, w: smoother((1 - dt / half) / 2)};
      }
      return null;
    },
    /** Sets the whole picture for shot i at time t (at() picks the shot). */
    _set(i, t, animate) {
      const s = shots[i], into = D.into(i);
      for (const [n, p] of Object.entries(places)) p.g.visible = n === s.place;
      const p = places[s.place];
      if (D._sky !== s.place) {
        if (p.sky) Wd.sky(p.sky, {fog: p.fog});
        else if (p.theme) {
          scene.fog = base.fog; key.intensity = base.key; hemi.intensity = base.hemi;
          Wd.ground.material.color.copy(base.ground); K.setTheme(p.theme);
        }
        D._sky = s.place;
      }
      const u = (t - s.t0) / Math.max(.01, s.t1 - s.t0);
      let anchor = null, over = null;
      if (!(s.pos && s.look)) {
        if (animate) animate(s.t0);
        anchor = subjectAt(s.subject, s.height); over = s.over ? subjectAt(s.over) : null;
      }
      if (animate) animate(t);
      const pose = poseAt(s, t, u, anchor, over);
      // transitions
      let yaw = 0, push = 0, blur = 0, dip = 0;
      const next = shots[i + 1];
      // dt: time since that shot's start (negative = before it). coming: this is the arriving shot, else the
      // leaving one. While both show, each move simply carries on past the change.
      const intoFx = (x, how, dt, coming) => {
        const near = r => Math.max(0, 1 - Math.abs(dt) / r), run = r => Math.min(1.8, Math.max(0, 1 + (coming ? -dt : dt) / r));
        const k = near(.14);
        // whip: the outgoing shot swings away, the incoming one swings in from the other side
        if (how.startsWith('whip')) { yaw += (how === 'whip_left' ? -1 : 1) * (coming ? -1 : 1) * run(.14) ** 2 * 32; blur = Math.max(blur, k * 24); }
        if (how === 'push') { const kk = near(.2); push += (coming ? -.3 : .45) * run(.2) ** 2; blur = Math.max(blur, kk * 10); }
        if (how === 'blend') { push += (coming ? -.1 : .1) * run(.4) ** 2; blur = Math.max(blur, near(.27) ** 1.4 * 8); }   // both cameras glide forward through a soft moment
        if (how === 'dip') dip = Math.max(dip, near(.27));
        if (how === 'defocus') blur = Math.max(blur, near(.3) ** 1.4 * 14);
        if (how === 'smash' && dt >= 0 && dt < .27) push += .16 * (1 - dt / .27) ** 2;   // lands punched in, settles
      };
      if (i > 0) intoFx(s, into, t - s.t0, true);
      if (next) intoFx(next, D.into(i + 1), t - next.t0, false);
      const fwd = pose.look.clone().sub(pose.cam).normalize();
      const c = pose.cam.clone().addScaledVector(fwd, push * pose.d);
      // interiors: keep the moved camera inside the walls too, widening the lens to hold the framing
      if (p.g.userData.bounds) {
        const before = c.distanceTo(pose.look);
        clampIn(p.g.userData.bounds, c);
        const after = Math.max(.3, c.distanceTo(pose.look));
        if (after < before - 1e-3) pose.fov = Math.min(75, THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(pose.fov) / 2) * before / after)));
      }
      // the opener: the first shot's arrival (the director's default when the shot gives none)
      const el = t - s.t0, kind = i === 0 ? (s.open || opener) : null;
      const land = kind ? Math.min(OPENERS[kind][0], Math.max(0, s.t1 - s.t0 - .2)) : 0;
      let kickAmt = 0;
      if (kind && el < land) {
        const w = 1 - EASE.out(el / land);
        const right = fwd.clone().cross(UP).normalize();
        if (kind === 'snap') c.addScaledVector(fwd, -.2 * pose.d * w);
        else if (kind === 'rush') { c.addScaledVector(fwd, -1.1 * pose.d * w); pose.fov = Math.min(85, pose.fov * (1 + .45 * w)); }
        else if (kind === 'drop' || kind === 'rise') {
          const rel = c.clone().sub(pose.look).applyAxisAngle(right, THREE.MathUtils.degToRad((kind === 'drop' ? -34 : 22) * w))   // the same turn as film.py's Quaternion(right, -angle)
            .multiplyScalar(1 + (kind === 'drop' ? .35 : -.15) * w);
          c.copy(pose.look).add(rel);
          if (kind === 'rise') pose.look.addScaledVector(UP, .12 * pose.d * w);
        } else if (kind === 'reveal') {
          c.addScaledVector(right, .24 * pose.d * w).addScaledVector(fwd, -.08 * pose.d * w); pose.look.addScaledVector(right, .1 * pose.d * w);
          pose.focus = pose.focus.clone().lerp(c.clone().addScaledVector(fwd, .35 * pose.d + .3), w);
        } else if (kind === 'orbit') c.copy(pose.look).add(c.clone().sub(pose.look).applyAxisAngle(UP, THREE.MathUtils.degToRad(48 * w)));
        c.y = Math.max(c.y, .12);
        if (p.g.userData.bounds) clampIn(p.g.userData.bounds, c);   // inside the walls (last): the wider lens does the rush
      }
      if (kind && OPENERS[kind][1] && el >= land && el < land + .34) kickAmt = OPENERS[kind][1];
      if (into === 'smash' && el >= 0 && el < .34) kickAmt = .6;
      if (kickAmt) {    // a short decaying kick on landing (same shape as film.py's punch)
        const k = Math.round((el - (i === 0 ? land : 0)) * 30), v = .08 * kickAmt * Math.exp(-k / 3) * Math.sin(k * 2.2);
        const rt = fwd.clone().cross(UP).normalize();
        c.addScaledVector(rt, .6 * v * Math.max(.3, pose.d / 9)).addScaledVector(UP, v * Math.max(.3, pose.d / 9)).addScaledVector(fwd, -1.2 * v * Math.max(.3, pose.d / 9));
      }
      c.add(breath(t, i + 1, handheld * .006 * pose.d));
      if (p.g.userData.bounds) clampIn(p.g.userData.bounds, c);   // last: no kick or handheld breathing pushes through a wall
      const lk = pose.look.clone().add(breath(t + 7.3, i + 3, handheld * .004 * pose.d));
      if (yaw) { const r = lk.clone().sub(c).applyAxisAngle(UP, THREE.MathUtils.degToRad(-yaw)); lk.copy(c).add(r); }
      cam.position.copy(c); cam.up.set(0, 1, 0); cam.lookAt(lk);
      if (s.roll) cam.rotateZ(THREE.MathUtils.degToRad(s.roll));
      cam.fov = pose.fov;
      if (K.post && K.post.focus) K.post.focus(pose.focus.distanceTo(c));
      // blur only the 3D canvas, never the caption layers on top of it
      if (!dipEl) { dipEl = document.createElement('div'); dipEl.style.cssText = 'position:absolute;inset:0;background:#000;pointer-events:none';
        stage.insertBefore(dipEl, K.$('vig')); }
      dipEl.style.opacity = (dip ** 1.5).toFixed(3);
      // light effects: hits decay in ~.4 s, the leak drifts over the opener
      let hit = 0, lk2 = 0;
      const hits = flashes.slice();
      if (kind && land) hits.push([s.t0 + land, OPENERS[kind][1] ? 1 : .75]);
      for (const x of shots.slice(1)) {
        const how = D.into(x.i);
        if (how === 'smash') hits.push([x.t0, 1]);
        else if (how === 'push' || how.startsWith('whip')) hits.push([x.t0, .5]);
      }
      for (const [ht, st] of hits) if (t >= ht && t < ht + .45) hit = Math.max(hit, st * Math.exp(-(t - ht) * 30 / 3.2));
      if (i === 0 && kind && land) { const u = el / (land + .33); if (u < 1) lk2 = Math.sin(Math.PI * u) ** 1.2; }
      hit *= flash; lk2 *= flash;
      if (!leakEl) {
        const mk = css => { const e = document.createElement('div'); e.style.cssText = 'position:absolute;inset:0;pointer-events:none;mix-blend-mode:screen;opacity:0;' + css; stage.insertBefore(e, K.$('vig')); return e; };
        leakEl = mk(''); streakEl = mk('');
      }
      leakEl.style.background = `radial-gradient(ellipse 45% 30% at 0% ${(15 + 50 * Math.min(1, el / (land + .33 || 1))).toFixed(1)}%, rgba(${leak},.55), rgba(${leak},0) 70%)`;
      leakEl.style.opacity = lk2.toFixed(3);
      streakEl.style.background = `linear-gradient(180deg, transparent 38%, rgba(${streak},.35) 47%, rgba(${streak},.7) 50%, rgba(${streak},.35) 53%, transparent 62%)`;
      streakEl.style.opacity = (hit * .8).toFixed(3);
      const f = [];
      if (blur > .5) f.push(`blur(${blur.toFixed(1)}px)`);
      if (hit > .02) f.push(`brightness(${(1 + .3 * hit).toFixed(3)}) saturate(${(1 + .35 * hit).toFixed(3)})`);
      K.renderer.domElement.style.filter = f.join(' ');
      return {shot: s, u, place: s.place};
    },
    /** The film check: [] when it passes, else the problems (same rules as film.py). */
    check(duration) {
      const pr = [], on = {};
      const end = shots.length ? shots[shots.length - 1].t1 : 0;
      const dur = duration || end;
      if (duration && Math.abs(end - duration) > .1) pr.push(`the last shot ends at ${end}s but the Reel runs ${duration}s: end it at the duration`);
      shots.forEach(s => { on[s.place] = (on[s.place] || 0) + s.t1 - s.t0; });
      const want = dur >= 17 ? 4 : dur >= 9 ? 3 : 2, got = Object.keys(on).length;
      if (got < want) pr.push(`${got} place(s) on screen: a Reel this long needs ${want} genuinely different places`);
      for (const [n, v] of Object.entries(on)) if (v < 2) pr.push(`place ${n} is on screen only ${v.toFixed(1)}s`);
      for (const n of Object.keys(places)) if (!on[n]) pr.push(`place ${n} is built but never filmed`);
      const need = Math.max(4, Math.ceil(dur / 4.5));
      if (shots.length < need) pr.push(`${shots.length} shots for ${dur.toFixed(0)}s: use at least ${need}`);
      if (new Set(shots.map(s => s.size)).size < 3) pr.push('use at least 3 different shot sizes');
      if (shots.length && shots[0].t0 > 0) pr.push('the first shot must start at 0');
      shots.forEach((s, i) => {
        const n = shots[i + 1];
        if (n && Math.abs(n.t0 - s.t1) > .01) pr.push(`gap or overlap at ${s.t1}s`);
        if (n && n.place === s.place && n.size === s.size && n.angle === s.angle && n.subject === s.subject) pr.push(`jump cut at ${n.t0}s`);
        if (s.t1 - s.t0 < .7) pr.push(`shot at ${s.t0}s is under 0.7 s`);
        if (s.t1 - s.t0 > 7 && s.move === 'static') pr.push(`static shot at ${s.t0}s holds over 7 s`);
        else if (s.t1 - s.t0 > 6.5) pr.push(`shot at ${s.t0}s holds ${(s.t1 - s.t0).toFixed(1)}s: split it (a new framing every 2-4 s)`);
        const n2 = shots[i + 2];
        if (n && n2 && s.size === n.size && n.size === n2.size) pr.push(`three ${s.size} shots in a row from ${s.t0}s: change the shot size`);
      });
      // retention: open on the subject, a second look by ~3.5 s, a re-hook in the middle
      const f = shots[0];
      if (f && f.size === 'establishing' && !f.pos) pr.push('the first shot is an establishing shot: open on the subject (wide or closer)');
      if (f && shots.length > 1 && f.t1 - f.t0 > 4.2) pr.push(`the first shot holds ${(f.t1 - f.t0).toFixed(1)}s: cut by about 3.5 s`);
      if (dur >= 12 && shots.length > 3) {
        const strong = ['low', 'worm', 'high', 'top'];
        const hit = shots.some((b, k) => k > 0 && b.t0 >= .3 * dur && b.t0 <= .72 * dur && (() => {
          const a = shots[k - 1];
          return a.place !== b.place || Math.abs(ORDER.indexOf(a.size) - ORDER.indexOf(b.size)) >= 2
            || (strong.includes(b.angle) && b.angle !== a.angle) || ['smash', 'push', 'whip_left', 'whip_right'].includes(b.into);
        })());
        if (!hit) pr.push(`no re-hook between ${(.3 * dur).toFixed(0)}s and ${(.72 * dur).toFixed(0)}s: add a pattern interrupt (new place, a two-size jump, a strong angle or a smash/push cut)`);
      }
      return pr;
    },
  };

  // what was filmed, for film.json: the bot learns from it which camera and effects help (intel/camera.py)
  globalThis.RXT_FILM = () => ({style: 'web-3d-coin', duration: shots.length ? shots[shots.length - 1].t1 : 0,
    shots: shots.map((s, i) => ({t0: s.t0, t1: s.t1, place: s.place, size: s.size, angle: s.angle, move: s.move, into: s.into,
      open: i ? null : s.open || opener, note: s.note})),
    fx: {hits: flashes.length, handheld, energy}});

  function subjectAt(x, height) {
    if (Array.isArray(x)) return {p: new THREE.Vector3(...x), h: height || 1, front: null};
    x.updateWorldMatrix(true, true);
    const b = new THREE.Box3().setFromObject(x);
    const p = new THREE.Vector3((b.min.x + b.max.x) / 2, b.min.y, (b.min.z + b.max.z) / 2);
    const q = new THREE.Quaternion(); x.getWorldQuaternion(q);
    const front = new THREE.Vector3(0, 0, 1).applyQuaternion(q); front.y = 0;
    return {p, h: height || Math.max(.2, b.max.y - b.min.y), front: front.lengthSq() > 1e-6 ? front.normalize() : null};
  }

  function clampIn(B, c) {
    for (let k = 0; k < 3; k++) c.setComponent(k, Math.min(Math.max(c.getComponent(k), B[0][k] + .15), B[1][k] - .15));
    return c;
  }

  // a: the subject at the shot's start (the anchor), o: the ots shoulder subject at that time
  function poseAt(s, t, u, a, o) {
    const fov0 = s.fov || FOV[s.size];
    let fov0b = fov0;
    if (s.pos && s.look) {
      const c = new THREE.Vector3(...s.pos), l = new THREE.Vector3(...s.look);
      return moved(s, c, l, fov0, c.distanceTo(l), EASE[s.ease](u), new THREE.Vector3(), l);
    }
    // frame on the subject where it was at the shot's start (track follows it from there)
    const [mult, eyeAt] = SIZES[s.size];
    const fh = mult * a.h, d = fh / 2 / Math.tan(THREE.MathUtils.degToRad(fov0) / 2);
    const eye = a.p.clone().addScaledVector(UP, eyeAt * a.h);
    const yaw = s.yaw != null ? s.yaw : (s.i % 2 ? -28 : 28) * (s.size === 'close' || s.size === 'ecu' ? .4 : 1);
    const dir = (a.front || new THREE.Vector3(0, 0, 1)).clone().applyAxisAngle(UP, THREE.MathUtils.degToRad(yaw));
    let c, l;
    if (s.angle === 'ots' && o) {
      const back = o.p.clone().sub(a.p); back.y = 0; back.normalize();
      const right = back.clone().negate().cross(UP).normalize();
      c = o.p.clone().addScaledVector(UP, .62 * o.h).addScaledVector(back, .55 * o.h).addScaledVector(right, (s.frame === 'left' ? -1 : 1) * .42 * o.h).addScaledVector(UP, .12 * o.h);
      l = eye.clone();
    } else {
      const pitch = THREE.MathUtils.degToRad(ANGLES[s.angle]);
      c = eye.clone().addScaledVector(dir, d * Math.cos(pitch)).addScaledVector(UP, d * Math.sin(pitch));
      const fwd = eye.clone().sub(c).normalize(), right = fwd.clone().cross(UP).normalize();
      let side = s.frame;
      if (side === 'auto') side = (s.size === 'close' || s.size === 'ecu' || s.angle === 'top') ? 'center' : (s.i % 2 ? 'right' : 'left');
      const shift = ({left: 1, right: -1}[side] || 0) * fh * 9 / 16 / 6;
      const lift = ((s.screenY ?? {establishing: .62, wide: .64, full: .66, medium: .64, close: .6, ecu: .56}[s.size]) - .5) * fh * Math.cos(pitch);
      c.addScaledVector(right, shift).addScaledVector(UP, lift);
      l = eye.clone().addScaledVector(right, shift).addScaledVector(UP, lift);
      c.y = Math.max(c.y, a.p.y + .12);
    }
    const B = places[s.place].g.userData.bounds;
    if (B) {   // an interior: stand inside the walls and widen the lens instead
      const inside = clampIn(B, c.clone());
      if (inside.distanceTo(c) > 1e-3) {
        const nd = Math.max(.3, inside.distanceTo(eye));
        if (nd < d) fov0b = Math.min(75, THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(fov0) / 2) * d / nd)));
        c.copy(inside);
      }
    }
    let off = new THREE.Vector3();
    if (s.move.includes('track')) { const now = subjectAt(s.subject, s.height); off = now.p.clone().sub(a.p); off.y = 0; }
    let focus = eye.clone().add(off);
    for (const [tr, tgt] of s.rack) if (t >= tr) { const w = smoother((t - tr) / .5); const f2 = subjectAt(tgt).p.clone().addScaledVector(UP, Array.isArray(tgt) ? 0 : .6 * subjectAt(tgt).h); focus = focus.clone().lerp(f2, w); }
    return moved(s, c, l, fov0b, d, EASE[s.ease](u), off, focus);
  }

  function moved(s, cam0, look0, fov, d, u, off, focus) {
    const a = s.amount * energy;
    const c = cam0.clone(), l = look0.clone();
    const fwd = l.clone().sub(c).normalize(), right = fwd.clone().cross(UP).normalize();
    let fv = fov;
    for (const m of s.move.split('+')) {
      if (m === 'dolly_in') c.addScaledVector(fwd, -d * .24 * a * (1 - u));
      else if (m === 'dolly_out') c.addScaledVector(fwd, -d * .24 * a * u);
      else if (m.startsWith('truck')) { const o = right.clone().multiplyScalar(d * .16 * a * (u - .5) * (m === 'truck_left' ? -1 : 1)); c.add(o); l.add(o); }
      else if (m.startsWith('arc')) { const r = c.clone().sub(l).applyAxisAngle(UP, THREE.MathUtils.degToRad(18 * a * (u - .5) * (m === 'arc_left' ? 1 : -1))); c.copy(l).add(r); }
      else if (m.startsWith('crane')) { const k = (m === 'crane_up' ? 1 : -1) * (u - .5) * a * d; c.addScaledVector(UP, .32 * k); l.addScaledVector(UP, .1 * k); }
      else if (m.startsWith('pedestal')) { const k = (m === 'pedestal_up' ? 1 : -1) * (u - .5) * a * d * .12; c.addScaledVector(UP, k); l.addScaledVector(UP, k); }
      else if (m.startsWith('tilt')) l.addScaledVector(UP, d * .35 * a * (u - 1) * (m === 'tilt_up' ? 1 : -1));
      else if (m.startsWith('pan')) l.addScaledVector(right, d * .3 * a * (u - 1) * (m === 'pan_right' ? 1 : -1));
      else if (m === 'dolly_zoom') { const k = .3 * a * u; c.addScaledVector(fwd, d * k); fv = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(fov) / 2) / (1 - k))); }
      else if (m === 'track') { c.add(off); l.add(off); }
    }
    return {cam: c, look: l, fov: fv, d, focus};
  }
  return D;
}
