precision highp float;
uniform vec2 uRes; uniform float uTime; uniform float uOpen; uniform float uSpin; uniform vec3 uPos; uniform vec2 uTilt; uniform vec2 uLight; uniform float uSize; uniform float uLevel;
uniform sampler2D uWord;
const float C = 5.0; const float D = 1.05;
float hash(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
vec3 ax, c1, c2, cm; float R, L, gAng;
/* ---------- the studio: three soft boxes, a horizon of embers */
float soft(vec2 q, vec2 b, float s){ vec2 d = smoothstep(b + s, b - s, abs(q)); return d.x * d.y; }
vec3 env(vec3 d){
  vec3 c = mix(vec3(.010,.011,.015), vec3(.030,.018,.014), smoothstep(-.6,.5,-d.y));
  if (d.y > .02) { vec2 q = d.xz / d.y; c += vec3(1.0,.93,.84) * 5.2 * soft(q - vec2(uLight.x * .7, .35), vec2(1.5,.20), .10); c += vec3(.80,.90,1.0) * 1.7 * soft(q - vec2(uLight.x * .7 - .2, 1.35), vec2(1.1,.10), .07); }
  if (d.x < -.02) { vec2 q = d.yz / -d.x; c += vec3(.62,.80,1.0) * 2.6 * soft(q - vec2(.15,.55), vec2(.9,.13), .08); }
  if (d.x > .02) { vec2 q = d.yz / d.x; c += vec3(1.0,.34,.09) * 4.2 * soft(q - vec2(-.2,.25), vec2(.95,.34), .22); }
  if (d.y < -.02) { vec2 q = d.xz / -d.y; c += vec3(1.0,.30,.08) * 1.1 * soft(q - vec2(.6,.0), vec2(1.6,.7), .6); }
  return c;
}
/* ---------- what stands behind the glass: light, and the word */
vec3 back(vec2 p){
  float asp = uRes.x / uRes.y; vec2 q = p; float t = uTime * .05;
  vec3 c = vec3(.0042,.0044,.0062);
  float n = noise(q * vec2(.8,1.5) + vec2(t, -t * .7)), m = noise(q * vec2(1.7,2.6) - vec2(t * 1.3, t)), sx = smoothstep(-asp * 1.15, asp * .75, q.x);
  float y = q.y + 1.02 + .16 * (n - .5) - .10 * sx;
  c += vec3(1.0,.155,.022) * exp(-y * y * 5.2) * (.05 + .20 * m) * (.18 + sx) * .62;
  c += vec3(1.0,.36,.085) * exp(-y * y * 21.) * (.10 + .42 * m) * sx;
  c += vec3(1.0,.72,.42) * exp(-y * y * 95.) * .55 * sx * m;
  vec2 k = (q - vec2(-asp * .9, 1.05)) * vec2(.62,.95); c += vec3(.085,.16,.27) * exp(-dot(k,k) * 2.1) * (.16 + .16 * n);
  k = (q - vec2(asp * .55, .30)) * vec2(.8,1.1); c += vec3(.55,.11,.03) * exp(-dot(k,k) * 2.0) * .040;
  vec2 uv = vec2(q.x / asp, q.y) * .5 + .5; float w = 0.; if (uv.x > 0. && uv.x < 1. && uv.y > 0. && uv.y < 1.) w = texture2D(uWord, uv).r;
  float sweep = exp(-pow((q.x + q.y * .5 - uLight.x * 1.6) * 1.1, 2.));
  vec3 ink = mix(vec3(.60,.585,.565), vec3(.98,.95,.90), sweep) ; ink = mix(ink, vec3(1.0,.62,.36) * .9, smoothstep(.15,-.75,q.y) * .55);
  return mix(c, ink, w);
}
/* ---------- shapes: a capsule cut in two, and the discs it holds */
vec2 capIv(vec3 ro, vec3 rd, vec3 pa, vec3 pb, float r){
  vec3 ba = pb - pa, oa = ro - pa; float baba = dot(ba,ba), bard = dot(ba,rd), baoa = dot(ba,oa), rdoa = dot(rd,oa), oaoa = dot(oa,oa);
  float a = baba - bard*bard, b = baba*rdoa - baoa*bard, c = baba*oaoa - baoa*baoa - r*r*baba, h = b*b - a*c; if (h < 0.) return vec2(1., -1.);
  h = sqrt(h); float t0 = (-b - h) / a, t1 = (-b + h) / a, y0 = baoa + t0*bard, y1 = baoa + t1*bard;
  if (y0 <= 0. || y0 >= baba) { vec3 oc = y0 <= 0. ? oa : ro - pb; float bb = dot(rd,oc), cc = dot(oc,oc) - r*r, hh = bb*bb - cc; if (hh < 0.) return vec2(1.,-1.); t0 = -bb - sqrt(hh); }
  if (y1 <= 0. || y1 >= baba) { vec3 oc = y1 <= 0. ? oa : ro - pb; float bb = dot(rd,oc), cc = dot(oc,oc) - r*r, hh = bb*bb - cc; if (hh < 0.) return vec2(1.,-1.); t1 = -bb + sqrt(hh); }
  return vec2(t0, t1);
}
vec3 capN(vec3 p, vec3 pa, vec3 pb, float r){ vec3 ba = pb - pa; float h = clamp(dot(p - pa, ba) / dot(ba,ba), 0., 1.); return normalize(p - pa - h * ba); }
/* one half: capsule running along s from the cut at c; xy = interval, z,w = 1 if that end is the flat cut */
vec4 halfIv(vec3 ro, vec3 rd, vec3 c, vec3 s){
  vec2 k = capIv(ro, rd, c - s * .6, c + s * L, R); if (k.x > k.y) return vec4(1.,-1.,0.,0.);
  float dn = dot(rd, s), tp = -dot(ro - c, s) / dn; vec2 f = vec2(0.);
  if (dn > 0.) { if (tp > k.x) { k.x = tp; f.x = 1.; } } else { if (tp < k.y) { k.y = tp; f.y = 1.; } }
  return vec4(k, f);
}
vec3 halfN(vec3 p, vec3 c, vec3 s, float flat_){ if (flat_ > .5) return -s; vec3 n = capN(p, c - s * .6, c + s * L, R); float e = smoothstep(.030, 0., dot(p - c, s)); return normalize(n - s * e * .55); }
/* discs: polished metal coins on the axis */
float disc(vec3 ro, vec3 rd, out vec3 n, out float id, out float rr){
  float best = 1e5; n = vec3(0.); id = -1.; rr = 0.; float cr = R * .74, th = R * .062;
  for (int i = 0; i < 7; i++) {
    float f = (float(i) - 3.); vec3 c = cm + ax * (f * R * (.21 + uOpen * .30)); vec3 a2 = normalize(ax + vec3(0.,.0,0.));
    vec3 oc = ro - c; float dn = dot(rd, a2), po = dot(oc, a2); float ta = (-th - po) / dn, tb = (th - po) / dn; float s0 = min(ta,tb), s1 = max(ta,tb);
    vec3 rp = rd - a2 * dn, op = oc - a2 * po; float a = dot(rp,rp), b = dot(rp,op), k = b*b - a*(dot(op,op) - cr*cr); if (k < 0.) continue; k = sqrt(k); float u0 = (-b - k) / a, u1 = (-b + k) / a;
    float t0 = max(s0,u0), t1 = min(s1,u1); if (t0 > t1 || t0 < 1e-3 || t0 > best) continue;
    best = t0; id = f; vec3 q = oc + rd * t0; vec3 rad = q - a2 * dot(q, a2); rr = length(rad) / cr; rad = normalize(rad); gAng = atan(dot(rad, vec3(0.,1.,0.)), dot(rad, normalize(cross(a2, vec3(0.,1.,0.)))));
    if (s0 > u0) { n = -sign(dn) * a2; float ring = smoothstep(.80,.83,rr) - smoothstep(.93,.96,rr); n = normalize(n + rad * (ring > .5 ? .0 : (rr > .93 ? .5 : 0.)) + rad * .22 * (smoothstep(.76,.79,rr) - smoothstep(.79,.82,rr))); }
    else { float g = dot(cross(rad, vec3(0.,0.,1.)), ax); float ang = atan(dot(rad, vec3(0.,1.,0.)), dot(rad, normalize(cross(ax, vec3(0.,1.,0.))))) + uSpin; n = normalize(rad + cross(rad, a2) * .34 * sin(ang * 46.)); }
  } return best;
}
vec3 metal(vec3 rd, vec3 n, float rr, float id){ vec3 r = reflect(rd, n), tint = mix(vec3(1.0,.62,.36), vec3(1.0,.84,.66), .5 + .5 * sin(id * 2.1)); vec3 c = env(r) * tint; if (abs(dot(n, ax)) > .8) { float an = gAng + uSpin * .5 + id * .35; float st = pow(abs(cos(an)), 26.) * 1.1 + pow(abs(cos(an + 1.1)), 60.) * .7 + .10 * pow(abs(cos(an * 2. + .5)), 6.); c += tint * st * (.55 + .45 * smoothstep(0.,.5,rr)) * (.8 + .2 * sin(rr * 160.)); c += tint * .035; } return c + tint * .02; }
vec3 world(vec3 ro, vec3 rd){ vec3 n; float id, rr; float t = disc(ro, rd, n, id, rr); if (t < 1e4) return metal(rd, n, rr, id); if (rd.z > -.02) return env(rd) * .5; float tz = (-D - ro.z) / rd.z; vec2 q = (ro + rd * tz).xy * C / (C + D); return back(q); }
float fres(float c, float f0){ return f0 + (1. - f0) * pow(1. - c, 5.); }
/* light through one half. amber = the half that holds the light */
vec3 through(vec3 ro, vec3 rd, vec3 c, vec3 s, vec4 iv, float amber){
  vec3 p = ro + rd * iv.x, n = halfN(p, c, s, iv.z); float cs = clamp(-dot(rd, n), 0., 1.), F = fres(cs, .045); vec3 col = env(reflect(rd, n)) * F * 1.15, tr = vec3(0.);
  for (int k = 0; k < 3; k++) {
    float ior = 1.43 + (float(k) - 1.) * .018; vec3 di = refract(rd, n, 1. / ior); vec3 pi = p + di * 1e-3; vec4 ex = halfIv(pi, di, c, s); float tx = ex.y; vec3 got; float path = tx;
    vec3 dn; float id, rr; float td = amber > .5 ? 1e5 : disc(pi, di, dn, id, rr);
    if (td < tx) { got = metal(di, dn, rr, id) * .92; path = td; }
    else {
      vec3 pe = pi + di * tx, ne = -halfN(pe, c, s, ex.w); vec3 o = refract(di, ne, ior);
      if (dot(o,o) < .5) { vec3 r2 = reflect(di, ne); vec4 e2 = halfIv(pe + r2 * 1e-3, r2, c, s); vec3 p2 = pe + r2 * e2.y, n2 = -halfN(p2, c, s, e2.w); vec3 o2 = refract(r2, n2, ior); path += e2.y; got = dot(o2,o2) < .5 ? env(reflect(r2, n2)) * .8 : world(p2 + o2 * 1e-3, o2); }
      else got = world(pe + o * 1e-3, o);
    }
    vec3 ab = amber > .5 ? exp(-vec3(.22, 1.55, 4.6) * path / R * .55) : exp(-vec3(.16,.11,.10) * path / R * .5);
    if (k == 0) tr.r = got.r * ab.r; else if (k == 1) tr.g = got.g * ab.g; else tr.b = got.b * ab.b;
    if (amber > .5 && k == 1) { vec3 mid = p + di * tx * .5; float along = dot(mid - c, s) / L, dd = length(cross(mid - c, s)) / R; float swirl = noise(vec2(along * 3. - uTime * .12, dot(mid - c, vec3(0.,1.,0.)) / R * 2.2 + uSpin)) ; float core = exp(-dd * dd * 3.4) * tx / R; tr += (vec3(.95,.105,.010) * .62 + vec3(1.0,.36,.06) * 1.25 * swirl * swirl * swirl + vec3(1.0,.74,.42) * 1.6 * pow(swirl, 7.)) * core * (.35 + .8 * swirl) * uLevel; }
  }
  return col + tr * (1. - F);
}
vec3 aces(vec3 x){ return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
void main(){
  vec2 p = (gl_FragCoord.xy - .5 * uRes) / uRes.y * 2.; vec3 ro = vec3(0.,0.,C), rd = normalize(vec3(p,0.) - ro);
  R = uSize; L = R * 1.42; float a = uTilt.x, b = uTilt.y; ax = normalize(vec3(cos(a) * cos(b), sin(a) * cos(b), sin(b))); cm = uPos; float g = uOpen * R * 1.35 + R * .012; c1 = cm - ax * g; c2 = cm + ax * g;
  vec4 A = halfIv(ro, rd, c1, -ax), B = halfIv(ro, rd, c2, ax); float ta = A.x < A.y ? A.x : 1e5, tb = B.x < B.y ? B.x : 1e5; vec3 dn; float id, rr; float td = disc(ro, rd, dn, id, rr); vec3 col;
  if (td < ta && td < tb) col = metal(rd, dn, rr, id); else if (ta < tb) col = through(ro, rd, c1, -ax, A, 1.); else if (tb < 1e4) col = through(ro, rd, c2, ax, B, 0.);
  else { col = back(p); float dl = length((p - cm.xy) - ax.xy * clamp(dot(p - cm.xy, ax.xy), -L * 1.1 - g, 0.)); col += vec3(1.0,.20,.03) * .085 * exp(-dl * dl / (R * R) * .9) * uLevel; }
  float mx = max(col.r, max(col.g, col.b)); col = mix(col, mx * vec3(1.,.80,.58), smoothstep(.8,3.2,mx) * .62); col = aces(col * 1.08); col = pow(col, vec3(1. / 2.2)); vec2 v = gl_FragCoord.xy / uRes - .5; col *= 1. - dot(v,v) * .35; col += (hash(gl_FragCoord.xy + fract(uTime)) - .5) * .022;
  gl_FragColor = vec4(col, 1.);
}
