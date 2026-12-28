precision highp float;
uniform vec2 uRes; uniform float uTime; uniform float uOpen; uniform float uSpin; uniform vec3 uPos; uniform vec2 uTilt; uniform vec2 uLight; uniform float uSize; uniform vec4 uTouch[4];
uniform sampler2D uWord;
const float C = 5.0;
float hash(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*f*(f*(f*6.-15.)+10.); return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
vec3 srgb(float r, float g, float b){ return pow(vec3(r,g,b) / 255., vec3(2.2)); }
float ridge(float x){ float s = .5 + .5 * sin(x); return s * s * (3. - 2. * s); }
/* the cloth: long folds that lean on each other, drawn out of slow warped waves */
float cloth(vec2 p){
  float t = uTime * .10; vec2 q = p + .34 * vec2(noise(p * .75 + vec2(t, 3.)) - .5, noise(p * .7 + vec2(8., -t)) - .5) * 2.;
  float a = q.y * 1.05 - q.x * .62, b = q.y * .55 + q.x * .9; float w = noise(vec2(b * .55 + t * .5, a * .35)) * 3.1;
  float h = .46 * ridge(a * 3.1 + w * 1.55 + t * 1.2) + .22 * ridge(a * 5.7 - w * 1.9 + b * .5 - t) + .085 * ridge(a * 11.5 + w * 3.4 + b * 1.1 + t * 1.6) + .030 * ridge(a * 23. + w * 6. - b * 2.6);
  h *= .72 + .5 * noise(vec2(b * .8, a * .5) + t * .3);
  for (int i = 0; i < 4; i++) { vec4 k = uTouch[i]; if (k.w > .001) { float d = length(p - k.xy); h += k.w * .20 * sin(d * 13. - k.z * 9.) * exp(-d * 2.4) * smoothstep(k.z * 1.9, k.z * 1.9 - .5, d); } }
  return h;
}
vec3 clothN(vec2 p, float h){ float e = .0035; return normalize(vec3(h - cloth(p + vec2(e,0.)), h - cloth(p + vec2(0.,e)), e * 2.5)); }
vec3 satin(vec2 p, vec3 n, float h){
  vec3 T = normalize(vec3(.86,.50,0.) - n * dot(n, vec3(.86,.50,0.))), l1 = normalize(vec3(-.55 + uLight.x * .5,.62 + uLight.y * .3,.56)), l2 = normalize(vec3(.75,-.35,.55)), v = vec3(0.,0.,1.);
  vec3 h1 = normalize(l1 + v), h2 = normalize(l2 + v); float t1 = dot(T, h1), t2 = dot(T, h2); float s1 = pow(sqrt(max(0., 1. - t1*t1)), 26.) * clamp(dot(n, l1), 0., 1.), s2 = pow(sqrt(max(0., 1. - t2*t2)), 40.) * clamp(dot(n, l2), 0., 1.);
  float g1 = pow(clamp(dot(n, h1), 0., 1.), 10.), g2 = pow(clamp(dot(n, h2), 0., 1.), 22.), fr = pow(1. - clamp(n.z, 0., 1.), 2.2), d1 = clamp(dot(n, l1), 0., 1.);
  float th = .90 + .10 * sin((p.x * .86 + p.y * .50) * 900.) * sin((p.y * .86 - p.x * .5) * 700.);
  vec3 c = mix(srgb(3.,5.,16.), srgb(9.,28.,92.), d1 * d1 * .95); c += srgb(24.,70.,196.) * pow(g1, 1.4) * .60; c += srgb(168.,200.,255.) * (g1 * g1 * g1 * .72 + s1 * s1 * .16) * th; c += srgb(255.,150.,112.) * g2 * g2 * .62 * th; c += srgb(40.,60.,150.) * fr * .10;
  c *= .10 + 1.12 * smoothstep(.02,.66,h); return c;
}
vec3 ax, cm; float R, L;
float capI(vec3 ro, vec3 rd, vec3 pa, vec3 pb, float r){
  vec3 ba = pb - pa, oa = ro - pa; float baba = dot(ba,ba), bard = dot(ba,rd), baoa = dot(ba,oa), rdoa = dot(rd,oa), oaoa = dot(oa,oa);
  float a = baba - bard*bard, b = baba*rdoa - baoa*bard, c = baba*oaoa - baoa*baoa - r*r*baba, h = b*b - a*c; if (h < 0.) return 1e5;
  h = sqrt(h); float t = (-b - h) / a, y = baoa + t*bard; if (y > 0. && y < baba) return t; vec3 oc = y <= 0. ? oa : ro - pb; b = dot(rd,oc); c = dot(oc,oc) - r*r; h = b*b - c; return h > 0. ? -b - sqrt(h) : 1e5;
}
float soft(vec2 q, vec2 b, float s){ vec2 d = smoothstep(b + s, b - s, abs(q)); return d.x * d.y; }
vec3 env(vec3 d, vec3 P){
  vec3 c = mix(srgb(6.,10.,28.), srgb(28.,64.,150.), smoothstep(-.9,.2,-d.z) * (.35 + .65 * noise(P.xy * 1.1 + d.xy * 1.5))) * smoothstep(1.1,-.3,d.z);
  c += srgb(255.,240.,228.) * .55 * smoothstep(.55,1.,d.z) * smoothstep(-.35,.45,d.y + d.x * .25);
  if (d.y > .02) { vec2 q = d.xz / d.y; c += vec3(1.0,.95,.90) * 4.6 * soft(q - vec2(-.2 + uLight.x * .6,.50), vec2(1.3,.26), .10); c += srgb(150.,190.,255.) * 1.4 * soft(q - vec2(0.,-.6), vec2(1.3,.16), .10); }
  if (d.x < -.02) { vec2 q = d.yz / -d.x; c += srgb(190.,214.,255.) * 2.4 * soft(q - vec2(.2,.6), vec2(.8,.14), .08); }
  if (d.x > .02) { vec2 q = d.yz / d.x; c += srgb(255.,130.,90.) * 2.6 * soft(q - vec2(-.1,.4), vec2(.9,.30), .20); }
  if (d.y < -.02) { vec2 q = d.xz / -d.y; c += srgb(70.,120.,255.) * 1.1 * soft(q - vec2(.2,.3), vec2(1.2,.4), .30); } return c;
}
vec3 aces(vec3 x){ return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
void main(){
  vec2 p = (gl_FragCoord.xy - .5 * uRes) / uRes.y * 2.; float asp = uRes.x / uRes.y; R = uSize; L = R * 1.42; float a = uTilt.x, b = uTilt.y; ax = normalize(vec3(cos(a) * cos(b), sin(a) * cos(b), sin(b))); cm = uPos;
  float h = cloth(p); vec3 n = clothN(p, h), col = satin(p, n, h);
  /* its shadow */
  float g = uOpen * R * 1.1; vec2 sp = p - cm.xy - vec2(.16,-.24) * R * 1.9 - n.xy * .10; float al = dot(sp, ax.xy), sd = length(sp - ax.xy * clamp(al, -L - g, L + g)); col *= 1. - .80 * smoothstep(R * 1.4, R * .25, sd);
  /* the word lies between the folds: high cloth covers it */
  vec2 uv = vec2(p.x / asp, p.y) * .5 + .5 + n.xy * vec2(.004,.006); float w = texture2D(uWord, uv).r, cover = smoothstep(.62,.67,h + .16 * (noise(p * 1.3 + 2.) - .5)); vec3 ivory = srgb(255.,236.,224.) * (.80 + .35 * clamp(dot(n, normalize(vec3(-.5,.6,.6))), 0., 1.)); float under = texture2D(uWord, uv + vec2(-.004,.010)).r * (1. - cover);
  float edge = smoothstep(.50,.62,h + .16 * (noise(p * 1.3 + 2.) - .5)); col = mix(col, ivory * (1. - .62 * edge), w * (1. - cover));
  /* the pill: black lacquer and rose metal */
  vec3 ro = vec3(0.,0.,C), rd = normalize(vec3(p,0.) - ro); float best = 1e5; vec3 pc = col;
  for (int k = 0; k < 2; k++) { vec3 s = k == 0 ? -ax : ax, c = cm + s * (g + R * .010); float t = capI(ro, rd, c, c + s * L, R), dn = dot(rd, s), tp = -dot(ro - c, s) / dn; vec3 q = ro + rd * t; bool cut = false; if (t < 1e4 && dot(q - c, s) < 0.) t = 1e5; if (dn > 0. && length(ro + rd * tp - c) < R && tp < t) { t = tp; cut = true; }
    if (t < best) { best = t; vec3 P = ro + rd * t; float hh = clamp(dot(P - c, s), 0., L); vec3 N = cut ? -s : normalize(P - c - s * hh); float along = dot(P - c, s) / R; float f = pow(1. - clamp(-dot(rd, N), 0., 1.), 5.); vec3 r = reflect(rd, N);
      if (k == 0) { if (along < .16 && !cut) N = normalize(N + s * .28 * sin(along * 74.)); r = reflect(rd, N); vec3 ev = env(r, P); float lu = dot(ev, vec3(.35,.45,.20)); pc = mix(ev, vec3(lu) * 1.25, .82) * mix(vec3(1.0,.50,.33), vec3(1.,.86,.78), f * .8 + .35 * smoothstep(.6,2.,lu)) + vec3(.030,.010,.006); }
      else { pc = srgb(7.,14.,44.) + env(r, P) * (.13 + .85 * f); if (along < .055 && !cut) pc = env(reflect(rd, N), P) * vec3(1.0,.60,.47); }
      if (cut) { float rr = length(P - c) / R; pc = mix(srgb(255.,214.,186.) * 1.5, srgb(196.,64.,30.), smoothstep(.0,.9,rr)) * step(rr,.86) + step(.86,rr) * vec3(1.0,.60,.47) * .7; } } }
  col = best < 1e4 ? pc : col;
  col = aces(col * 1.25); col = pow(col, vec3(1. / 2.2)); vec2 v = gl_FragCoord.xy / uRes - .5; col *= 1. - dot(v,v) * .42; col += (hash(gl_FragCoord.xy + fract(uTime)) - .5) * .024; gl_FragColor = vec4(col, 1.);
}
