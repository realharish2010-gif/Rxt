// Under the lamp: the opening's movement. Decoration only: every link and button works without this file.
//  - one field of fine lines covers the opening. They rise over the word like cloth over type, a heartbeat runs through them,
//    and they are only bright where the lamp stands. The field is drawn by the graphics chip in one step, so it stays light on phones
//  - the lamp follows the mouse or a finger (and leans with the phone); when nobody moves it, it wanders by itself
//  - marks printed in the paper show only under the lamp
//  - scrolling calms the heartbeat; then the lines leave the word and close into rings round the lamp
// Without WebGL a still picture of the same field stays, and the lamp is a soft light over it. People who ask for less motion get
// the still picture and a one-screen opening.
(function () {
  "use strict";
  var hero = document.querySelector(".chapter--hero"), stage = hero && hero.querySelector(".field");
  if (!stage) return;
  var body = document.body, root = document.documentElement;
  var canvas = stage.querySelector(".field-gl"), beat = stage.querySelector(".beat"), gb = beat.getContext("2d"), box = stage.querySelector(".word-box"), marks = stage.querySelector(".marks");
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)"), small = window.matchMedia("(max-width: 900px)");
  var still = function () { return reduce.matches; };
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); };
  var smooth = function (a, b, x) { var t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  var TAU = Math.PI * 2;

  // ------------------------------------------------------------ is the opening on the screen?
  var onScreen = true, landing = function () { return body.classList.contains("landing"); };
  function seen(on) { onScreen = on; body.classList.toggle("opening-on", on && landing()); if (on) wake(); }
  if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { seen(e[e.length - 1].isIntersecting); }).observe(hero);
  body.classList.toggle("opening-on", landing());

  if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { body.classList.toggle("opening-ground", e[e.length - 1].isIntersecting); }, { rootMargin: "0px 0px -92% 0px" }).observe(hero.querySelector(".hero-more"));   // phones: the bar gets a ground once the text panel slides under it

  // ------------------------------------------------------------ sizes, read from the stylesheet
  var W = 0, H = 0, BH = 0, dpr = 1, phone = false, line = 0, word = [0, 0, 1, 1], home = [0, 0], reach = 430, quality = 1;
  function measure() {
    phone = small.matches; W = root.clientWidth; H = stage.offsetHeight; BH = beat.offsetHeight; line = beat.offsetTop + BH / 2;
    word = [box.offsetLeft, box.offsetTop, box.offsetWidth, box.offsetHeight];
    dpr = Math.min(2, window.devicePixelRatio || 1);
    reach = phone ? Math.max(200, W * 0.56) : Math.max(340, Math.min(W * 0.3, H * 0.52));
    home = phone ? [W * 0.6, word[1] + word[3] * 0.55] : [W * 0.684, word[1] + word[3] * 0.42];
    beat.width = Math.round(W * dpr); beat.height = Math.round(BH * dpr);
  }

  // ------------------------------------------------------------ the field
  var VERT = "attribute vec2 a; void main() { gl_Position = vec4(a, 0.0, 1.0); }";
  var FRAG = [
    "#extension GL_OES_standard_derivatives : enable",
    "precision highp float;",
    "uniform vec2 uRes, uLamp; uniform vec4 uWordBox; uniform float uDpr, uTime, uCalm, uGap, uReach, uLift, uShake, uRow, uFat, uOn;",
    "uniform sampler2D uWord, uBeat, uRose, uFibre;",
    "float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }",
    "void main() {",
    "  vec2 p = vec2(gl_FragCoord.x, uRes.y * uDpr - gl_FragCoord.y) / uDpr;",
    // the word as a height map: r is the letter itself, g its soft hill
    "  vec2 q = (p - uWordBox.xy) / uWordBox.zw; vec2 inside = step(vec2(0.0), q) * step(q, vec2(1.0));",
    "  float leave = 1.0 - smoothstep(0.30, 0.72, uCalm);",
    "  vec4 hill = texture2D(uWord, clamp(q, 0.0, 1.0)) * inside.x * inside.y * leave; float hard = hill.r;",
    "  float pulse = texture2D(uBeat, vec2(p.x / uRes.x, 0.5)).r * 2.0 - 0.7;",
    "  float rows = exp(-pow((p.y - uWordBox.y - uWordBox.w * 0.6) / uRow, 2.0));",
    "  float rise = hill.g * uLift + pulse * rows * uShake + 5.0 * sin(p.x / 170.0 + p.y / 140.0 + uTime * 0.23) + 3.0 * sin(p.x / 61.0 - p.y / 90.0 - uTime * 0.31);",
    // the lamp
    "  vec2 d = p - uLamp; float r = length(d), th = atan(d.y, d.x);",
    "  float near = clamp(1.0 - r / uReach, 0.0, 1.0); near = near * near * (3.0 - 2.0 * near) * uOn;",
    "  float core = exp(-pow(r / (uReach * 0.62), 2.0)) * uOn;",
    // calm: straight lines bend round the lamp and close into scalloped rings
    "  float ring = smoothstep(0.42, 1.0, uCalm);",
    "  float lobes = 1.0 + ring * 0.055 * sin(12.0 * th + uTime * 0.1) * smoothstep(0.0, uReach * 0.5, r);",
    "  float v = mix(p.y + rise, r * lobes + rise * 0.15, ring);",
    "  float ph = v / uGap; float g = length(vec2(dFdx(ph), dFdy(ph))) * uDpr + 1e-5;",
    "  float away = abs(fract(ph) - 0.5) / g;",
    "  float half_w = 0.60 + uFat * hard * (0.35 + core) + 0.45 * core;",
    "  float cov = clamp((half_w - away) * uDpr + 0.5, 0.0, 1.0) * smoothstep(2.4, 1.1, g * 1.0 / (uGap * 0.12));",
    "  float halo = exp(-away * away / 9.0) * near;",
    // colours: green at rest; under the lamp from ember through yellow to mint, left to right
    "  float x = p.x / uRes.x, m = (x * 0.6 + p.y / uRes.y * 0.4);",
    "  vec3 rest = mix(mix(vec3(0.173, 0.478, 0.345), vec3(0.122, 0.416, 0.298), clamp(x * 2.0, 0.0, 1.0)), vec3(0.09, 0.31, 0.227), clamp(x * 2.0 - 1.0, 0.0, 1.0));",
    "  vec3 ember = vec3(1.0, 0.541, 0.298), lemon = vec3(0.914, 0.941, 0.478), leaf = vec3(0.725, 0.961, 0.424), mint = vec3(0.435, 0.941, 0.659), sea = vec3(0.31, 0.851, 0.69);",
    "  vec3 lit = m < 0.25 ? mix(ember, lemon, m / 0.25) : m < 0.55 ? mix(lemon, leaf, (m - 0.25) / 0.3) : m < 0.8 ? mix(leaf, mint, (m - 0.55) / 0.25) : mix(mint, sea, (m - 0.8) / 0.2);",
    "  vec3 c = vec3(0.0196, 0.051, 0.0353) + exp(-pow(r / (uReach * 1.25), 2.0)) * uOn * vec3(0.040, 0.160, 0.113);",
    "  float l = clamp(near * 1.15, 0.0, 1.0);",
    "  c += cov * (rest * (0.32 + 0.86 * hard) * (1.0 - l) + lit * l * (0.42 + 0.75 * hard));",
    "  c += halo * lit * (0.10 + 0.26 * hard) + hard * core * lit * 0.12;",
    // the rosette, only in the light; it takes over as the lines close
    "  float turn = uTime * 0.035, cs = cos(turn), sn = sin(turn), size = uReach * 1.66 * (1.0 + 0.22 * ring);",
    "  vec2 w = vec2(d.x * cs - d.y * sn, d.x * sn + d.y * cs) / size + 0.5; vec2 ok = step(vec2(0.0), w) * step(w, vec2(1.0));",
    "  float rose = texture2D(uRose, clamp(w, 0.0, 1.0)).r * ok.x * ok.y;",
    "  vec3 warm = mix(vec3(1.0, 0.878, 0.541), mix(vec3(1.0, 0.698, 0.361), vec3(0.482, 0.941, 0.69), clamp(r / (uReach * 0.8), 0.0, 1.0)), clamp(r / (uReach * 0.4), 0.0, 1.0));",
    "  c += rose * mix(core, max(core, 0.75 * uOn), ring) * (1.0 - 0.72 * hard) * warm * (0.62 + 0.5 * ring);",
    "  vec4 f = texture2D(uFibre, p / uRes); c += f.rgb * (clamp(near * 1.6, 0.0, 1.0) * 0.95 + 0.06) * (1.0 - 0.6 * ring);",
    "  c = 1.08 * (1.0 - exp(-c * 1.186)) + (hash(gl_FragCoord.xy) - 0.5) / 160.0;",
    "  gl_FragColor = vec4(c, 1.0);",
    "}"].join("\n");

  var gl = null, at = {}, tex = {}, ready = false, beatRow = new Uint8Array(256);
  function texture(unit, filter) {
    var t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter || gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    return t;
  }
  function build() {
    try { gl = canvas.getContext("webgl", { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: "low-power" }); } catch (e) { gl = null; }
    if (!gl || !gl.getExtension("OES_standard_derivatives")) { gl = null; return false; }
    var prog = gl.createProgram();
    [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]].forEach(function (s) { var o = gl.createShader(s[0]); gl.shaderSource(o, s[1]); gl.compileShader(o); gl.attachShader(prog, o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) console.warn("field:", gl.getShaderInfoLog(o)); });
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { gl = null; return false; }
    gl.useProgram(prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    var a = gl.getAttribLocation(prog, "a"); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    ["uRes", "uLamp", "uWordBox", "uDpr", "uTime", "uCalm", "uGap", "uReach", "uLift", "uShake", "uRow", "uFat", "uOn", "uWord", "uBeat", "uRose", "uFibre"].forEach(function (n) { at[n] = gl.getUniformLocation(prog, n); });
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    tex.word = texture(0); tex.beat = texture(1); tex.rose = texture(2, gl.LINEAR_MIPMAP_LINEAR); tex.fibre = texture(3);
    [["uWord", 0], ["uBeat", 1], ["uRose", 2], ["uFibre", 3]].forEach(function (u) { gl.uniform1i(at[u[0]], u[1]); });
    gl.activeTexture(gl.TEXTURE1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, 256, 1, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, beatRow);
    gl.activeTexture(gl.TEXTURE2); gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, gl.LUMINANCE, gl.UNSIGNED_BYTE, rosette(1024)); gl.generateMipmap(gl.TEXTURE_2D);
    return true;
  }
  // lathe work: every curve swings between two circles. [petals, curves, inner, outer, scallop, lobes, twist, phase]
  function rosette(size) {
    var c = document.createElement("canvas"), g = c.getContext("2d"), R = size / 2 - 3, m = size / 2; c.width = c.height = size;
    g.fillStyle = "#000"; g.fillRect(0, 0, size, size); g.strokeStyle = "#fff"; g.lineWidth = 1.5; g.lineJoin = "round"; g.globalAlpha = 0.9;
    [[24, 14, 0.86, 1, 0, 6, 0, 0], [12, 20, 0.56, 0.88, 0.25, 12, 0.7, 0.3], [8, 22, 0.24, 0.6, 0.2, 8, 1.1, 0], [5, 20, 0.05, 0.3, 0, 5, 0.5, 0]].forEach(function (q) {
      var mid = (q[2] + q[3]) / 2, amp = (q[3] - q[2]) / 2;
      for (var j = 0; j < q[1]; j++) {
        g.beginPath();
        for (var i = 0; i <= 720; i++) { var t = i / 720 * TAU, r = R * (mid * (1 + q[4] * Math.sin(q[5] * t + q[7]) * 0.35) + amp * Math.sin(q[0] * t + TAU * j / q[1] + q[6] * Math.sin(q[5] * t))); g.lineTo(m + r * Math.cos(t), m + r * Math.sin(t)); }
        g.stroke();
      }
    });
    return c;
  }
  // loose threads in the paper: they glow under the lamp, as on real money
  function fibres() {
    var c = document.createElement("canvas"), g = c.getContext("2d"), n = phone ? 110 : 170, ink = ["#ff7a3d", "#f4f77a", "#7cf7b8", "#ff9e6b"], s = 5;
    function luck1() { s = (s * 16807) % 2147483647; return s / 2147483647; }
    c.width = Math.round(W); c.height = Math.round(H); g.fillStyle = "#000"; g.fillRect(0, 0, W, H); g.lineWidth = 1.4; g.lineCap = "round";
    for (var i = 0; i < n; i++) { var x = luck1() * W, y = luck1() * H, t = luck1() * TAU, l = 7 + luck1() * 13, b = luck1() * 18 - 9, C = Math.cos(t), S = Math.sin(t); g.strokeStyle = ink[(luck1() * 4) | 0]; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + l * 0.5 * C - b * S, y + l * 0.5 * S + b * C, x + l * C, y + l * S); g.stroke(); }
    return c;
  }
  function fit() {                                           // the picture's size, and what depends on it
    if (!gl) return;
    var d = Math.min(phone ? 1.75 : 1.5, dpr) * quality;
    canvas.width = Math.round(W * d); canvas.height = Math.round(H * d); gl.viewport(0, 0, canvas.width, canvas.height);
    gl.activeTexture(gl.TEXTURE3); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, fibres());
    gl.uniform2f(at.uRes, W, H); gl.uniform1f(at.uDpr, d); gl.uniform4f(at.uWordBox, word[0], word[1], word[2], word[3]);
    var k = phone ? word[2] / 392 : word[2] / 1377, gap = phone ? 4.7 * Math.max(0.9, k) : 7.5 * Math.max(0.72, k);
    gl.uniform1f(at.uGap, gap); gl.uniform1f(at.uReach, reach); gl.uniform1f(at.uLift, gap * (phone ? 1.75 : 2.6)); gl.uniform1f(at.uShake, phone ? 15 : 26); gl.uniform1f(at.uRow, H * 0.23); gl.uniform1f(at.uFat, phone ? 0.8 : 0.95);
  }
  function picture(done) {
    var im = new Image(); im.decoding = "async"; im.src = phone ? "/look/word-ph.webp" : "/look/word-pc.webp";
    im.onload = function () { if (gl) { gl.activeTexture(gl.TEXTURE0); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im); ready = true; } done(); };
  }

  // ------------------------------------------------------------ the heartbeat
  var ONE = new Float32Array(200), B0 = -0.32, B1 = 0.42;
  (function () { for (var i = 0; i < 200; i++) { var x = B0 + (B1 - B0) * i / 199, y = 0;
    [[-0.17, 0.12, 0.035], [-0.045, -0.2, 0.016], [0, 1, 0.017], [0.045, -0.42, 0.02], [0.2, 0.22, 0.05]].forEach(function (p) { y += p[1] * Math.exp(-Math.pow((x - p[0]) / p[2], 2)); });
    ONE[i] = y; } })();
  function luck(n) { var s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }
  function pulse(x) {                                        // uneven on purpose: no two gaps and no two beats are the same
    var c = Math.floor(x / 0.92), y = 0;
    for (var n = c - 1; n <= c + 1; n++) { var d = x - (n * 0.92 + luck(n) * 0.5); if (d > B0 && d < B1) y += ONE[((d - B0) / (B1 - B0) * 199) | 0] * (0.62 + 0.75 * luck(n + 40)); }
    return y;
  }
  var warm = null;
  function drawBeat(calm, time, shown, fade) {
    gb.setTransform(dpr, 0, 0, dpr, 0, 0); gb.clearRect(0, 0, W, BH);
    if (shown <= 0 || fade <= 0) return;
    if (!warm || warm.w !== W) { warm = gb.createLinearGradient(0, 0, W, 0); warm.w = W; warm.addColorStop(0, "#ff6a33"); warm.addColorStop(0.4, "#ffb04a"); warm.addColorStop(0.68, "#e9f77a"); warm.addColorStop(1, "#8df7b4"); }
    var unit = phone ? 122 : Math.max(120, W * 0.132), high = (phone ? 62 : Math.min(118, W * 0.09)) * calm, end = W * (phone ? 0.95 : 0.82), mid = BH / 2, step = phone ? 1 : 1.6, ys = [], xs = [];
    for (var x = -4; x <= W + 4; x += step) { xs.push(x); ys.push(pulse(x / unit - time * 0.42) * high * Math.pow(clamp(1 - x / end, 0, 1), 1.05)); }
    gb.save(); gb.lineJoin = "round"; gb.lineCap = "round"; gb.strokeStyle = warm;
    if (shown < 1) { gb.beginPath(); gb.rect(0, 0, W * shown, BH); gb.clip(); }
    function line(off, k) { gb.beginPath(); for (var i = 0; i < xs.length; i++) gb.lineTo(xs[i], mid + off - ys[i] * k); gb.stroke(); }
    gb.globalAlpha = 0.10 * fade; gb.lineWidth = 16; line(0, 1); gb.globalAlpha = 0.18 * fade; gb.lineWidth = 8; line(0, 1);
    gb.lineWidth = 1; for (var d = 1; d < 6; d++) { gb.globalAlpha = (0.62 - 0.1 * d) * fade; line(d * (phone ? 4.2 : 5.2), 1 - 0.17 * d); }
    gb.globalAlpha = fade; gb.lineWidth = phone ? 2.1 : 2.6; line(0, 1); gb.restore();
  }
  function shake(calm, time) {                               // the same beat, softened, for the whole field
    var unit = phone ? 122 : Math.max(120, W * 0.132);
    for (var i = 0; i < 256; i++) { var x = i / 255 * W, y = 0; for (var k = -3; k <= 3; k++) y += pulse((x + k * 5) / unit - time * 0.42); beatRow[i] = clamp(Math.round(((y / 7) * calm * Math.pow(clamp(1 - x / (W * 0.8), 0, 1), 0.8) + 0.7) / 2 * 255), 0, 255); }
    gl.activeTexture(gl.TEXTURE1); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 256, 1, gl.LUMINANCE, gl.UNSIGNED_BYTE, beatRow);
  }

  // ------------------------------------------------------------ the loop
  var running = false, last = 0, clock = 0, odd = false, born = 0, scrollP = 0, lamp = null, wish = null, held = 0, lean = [0, 0], base = null, slow = 0, count = 0;
  function frame(now) {
    if (!running) return;
    if (!onScreen || document.hidden || !landing()) { running = false; return; }
    var raw = (now - last) / 1000 || 0.016, dt = Math.max(0, Math.min(0.05, raw)); last = now; clock += dt;   // never backwards: after a long wait the browser hands out a frame time from before the wake
    var k = function (s) { return 1 - Math.exp(-dt / s); };
    var want = clamp(-hero.getBoundingClientRect().top / (H * 0.84), 0, 1);
    scrollP += (want - scrollP) * k(0.09);
    var age = (now - born) / 1000, free = now - held > 3500;
    // where the lamp wants to be: your hand, or a slow walk along the word; in the end, the middle of the screen
    var tx = home[0] + Math.sin(clock * 0.31) * W * (phone ? 0.24 : 0.2) + lean[0], ty = home[1] + Math.sin(clock * 0.47 + 1) * word[3] * (phone ? 0.24 : 0.5) + lean[1];
    if (wish && !free) { tx = wish[0]; ty = wish[1]; }
    var e = gl ? smooth(0.35, 1, scrollP) : 0; tx += (W / 2 - tx) * e; ty += (H * 0.52 - ty) * e;
    if (!lamp) lamp = [W * -0.1, ty];
    var g = k(wish && !free ? 0.09 : 0.7); lamp[0] += (tx - lamp[0]) * g; lamp[1] += (ty - lamp[1]) * g;
    var gone = (gl ? smooth(0.04, 0.26, want) : 0).toFixed(3);
    if (gone !== frame.gone) { frame.gone = gone; hero.style.setProperty("--gone", gone); hero.classList.toggle("words-gone", gone > 0.98); }
    // moving at 60; when only the heart beats, 30 is plenty
    var busy = age < 2.4 || Math.abs(want - scrollP) > 0.0006 || (wish && !free);
    odd = !odd;
    if (busy || odd) {
      var calm = Math.pow(1 - smooth(0, 0.6, scrollP), 1.3);
      drawBeat(calm, clock, smooth(0, 1.1, age), gl ? 1 - smooth(0.45, 0.75, scrollP) : 1);
      stage.style.setProperty("--lx", lamp[0].toFixed(1) + "px"); stage.style.setProperty("--ly", lamp[1].toFixed(1) + "px");
      if (gl && ready) {
        shake(calm, clock);
        gl.uniform2f(at.uLamp, lamp[0], lamp[1]); gl.uniform1f(at.uTime, clock); gl.uniform1f(at.uCalm, scrollP); gl.uniform1f(at.uOn, smooth(0.1, 1.2, age));
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        if (!stage.classList.contains("is-live")) stage.classList.add("is-live");
      }
      spots();
      // a slower graphics chip gets a softer picture instead of a slower one
      if (busy && gl && ready && age > 2.4) { count++; if (raw > 1 / 42) slow++; if (count >= 90) { if (slow > 34 && quality > 0.55) { quality = quality > 0.8 ? 0.75 : 0.55; fit(); } count = slow = 0; } }
    }
    requestAnimationFrame(frame);
  }
  function wake() {
    if (running || still() || !onScreen || document.hidden || !landing() || !W) return;
    running = true; last = performance.now(); requestAnimationFrame(frame);
  }

  // ------------------------------------------------------------ hands on the lamp
  function hold(e) { var r = stage.getBoundingClientRect(); wish = [e.clientX - r.left, e.clientY - r.top]; held = performance.now(); }
  hero.addEventListener("pointermove", function (e) { if (!still()) hold(e); }, { passive: true });
  hero.addEventListener("pointerdown", function (e) { if (!still()) hold(e); }, { passive: true });
  hero.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") held = performance.now() - 3000; });
  window.addEventListener("deviceorientation", function (e) {   // phones that share it without asking: tilt to lean the light
    if (!phone || e.gamma === null || !onScreen) return;
    if (!base) base = [e.gamma, e.beta];
    base[0] += (e.gamma - base[0]) * 0.01; base[1] += (e.beta - base[1]) * 0.01;
    lean = [clamp((e.gamma - base[0]) * 7, -W * 0.4, W * 0.4), clamp((e.beta - base[1]) * 6, -150, 150)];
  }, { passive: true });

  // ------------------------------------------------------------ the three notes (computers)
  var notes = document.querySelector(".hotspots[data-own]"), dots = notes ? [].slice.call(notes.querySelectorAll(".hotspot")) : [], on = null;
  dots.forEach(function (d) { d.addEventListener("click", function () { var o = !d.classList.contains("open"); shut(); d.classList.toggle("open", o); }); });
  function shut() { dots.forEach(function (o) { o.classList.remove("open"); }); }
  document.addEventListener("click", function (e) { if (!e.target.closest(".hotspot")) shut(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") shut(); });
  function spots() {
    if (!notes) return;
    var show = !phone && onScreen && window.scrollY < H * 0.1 && landing();
    if (show !== on) {
      on = show; notes.hidden = false; notes.classList.toggle("on", show);
      dots.forEach(function (d) { d.tabIndex = show ? 0 : -1; if (!show) { d.classList.remove("open"); if (d === document.activeElement) d.blur(); } });
      if (show) { var P = { green: [word[0] + word[2] * 0.285, word[1] - 4], gold: [word[0] + word[2] * 0.93, word[1] + 6], seam: [W * 0.62, line] };
        dots.forEach(function (d) { var q = P[d.dataset.spot]; d.style.transform = "translate(" + q[0].toFixed(1) + "px," + q[1].toFixed(1) + "px)"; d.classList.toggle("flip", q[0] > W - 310); }); }
    }
  }

  // ------------------------------------------------------------ start
  var made = false;
  function start(again) {
    measure(); on = null;
    if (still()) { running = false; root.classList.remove("lamp-live"); stage.classList.remove("is-live"); hero.style.removeProperty("--gone"); hero.classList.remove("words-gone"); stage.style.setProperty("--lx", home[0] + "px"); stage.style.setProperty("--ly", home[1] + "px"); drawBeat(1, 0.4, 1, 1); spots(); return; }
    if (!again) born = performance.now() + (root.classList.contains("loader-on") && !root.classList.contains("loader-done") ? 480 : 40);
    if (!made) { made = true; build(); canvas.addEventListener("webglcontextlost", function (e) { e.preventDefault(); ready = false; stage.classList.remove("is-live"); }); canvas.addEventListener("webglcontextrestored", function () { if (build()) { fit(); picture(wake); } }); }
    root.classList.toggle("lamp-live", !!gl);                 // the extra room is only worth scrolling when the lines can move
    fit(); ready = false; picture(wake); wake();
  }
  start(false);
  var rt = 0, w0 = W, h0 = H;
  window.addEventListener("resize", function () {
    if (phone && root.clientWidth === w0 && Math.abs(stage.offsetHeight - h0) < 4) return;   // a phone's address bar coming or going
    clearTimeout(rt); rt = setTimeout(function () { w0 = root.clientWidth; h0 = stage.offsetHeight; start(true); }, 120);
  });
  window.addEventListener("scroll", function () { if (still()) spots(); else wake(); }, { passive: true });
  document.addEventListener("visibilitychange", wake);
  // the scroll bar can come or go without the window changing: measure again when the opening's own width does
  if (window.ResizeObserver) new ResizeObserver(function () { if (W && Math.abs(root.clientWidth - W) > 0.5) window.dispatchEvent(new Event("resize")); }).observe(hero);
  if (reduce.addEventListener) reduce.addEventListener("change", function () { start(true); });
  new MutationObserver(function () { var l = landing(); if (body.classList.contains("opening-on") && !l) body.classList.remove("opening-on"); else if (l && onScreen && !body.classList.contains("opening-on")) seen(true); }).observe(body, { attributes: true, attributeFilter: ["class"] });
})();
