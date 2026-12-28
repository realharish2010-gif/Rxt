precision highp float;
uniform vec2 uRes; uniform float uTime; uniform float uOpen; uniform float uSpin; uniform vec3 uPos; uniform vec2 uTilt; uniform vec2 uLight; uniform float uSize; uniform float uEdge; uniform float uFlute; uniform float uEnd;
uniform sampler2D uWord;
float hash(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
vec3 srgb(float r, float g, float b){ return pow(vec3(r,g,b) / 255., vec3(2.2)); }
float soft(vec2 q, vec2 b, float s){ vec2 d = smoothstep(b + s, b - s, abs(q)); return d.x * d.y; }
vec3 env(vec3 d){
  vec3 c = mix(srgb(255.,214.,186.), srgb(214.,230.,240.), smoothstep(-.4,.7,d.y)) * .75;
  if (d.y > .02) { vec2 q = d.xz / d.y; c += vec3(3.4) * soft(q - vec2(-.35 + uLight.x * .5,.35), vec2(1.1,.32), .12); }
  if (d.x < -.02) { vec2 q = d.yz / -d.x; c += vec3(1.8) * soft(q - vec2(.1,.5), vec2(.8,.16), .05); c *= 1. - .75 * soft(q - vec2(.1,.86), vec2(1.2,.10), .05); }
  if (d.x > .02) { vec2 q = d.yz / d.x; c = mix(c, srgb(255.,96.,40.) * 1.6, soft(q - vec2(-.3,.4), vec2(1.2,.6), .5)); }
  return c;
}
/* colour in the air: a low sun and what it lights */
vec3 field(vec2 q){
  float asp = uRes.x / uRes.y, t = uTime * .05; vec2 w = q + .10 * vec2(noise(q * 1.6 + t) - .5, noise(q * 1.6 - t + 7.) - .5) * 2.;
  vec3 c = mix(srgb(250.,236.,222.), srgb(176.,206.,222.), smoothstep(-.1,1.25,w.y + .18 * w.x));
  c = mix(c, srgb(255.,176.,120.), smoothstep(.55,-.55,w.y + .22 * (noise(w * vec2(1.,2.) + 3. + t) - .5)) * .9);
  c = mix(c, srgb(214.,60.,38.), smoothstep(-.28,-1.15,w.y + .30 * (noise(w * vec2(.9,1.8) - t) - .5)));
  c = mix(c, srgb(74.,16.,44.), smoothstep(-.72,-1.35,w.y - .12 * w.x));
  vec2 s = q - vec2(asp * .46 + uLight.x * .12, .16 + uLight.y * .1); float r = length(s); float disc = smoothstep(.545,.525,r); vec3 sun = mix(srgb(255.,214.,120.), srgb(255.,74.,22.), smoothstep(.45,-.55,s.y));
  c = mix(c, sun * 1.25, disc); c += srgb(255.,140.,70.) * .55 * exp(-max(0., r - .53) * 3.2) * (1. - disc);
  return c;
}
vec3 ax, cm; float R, L;
vec2 capIv(vec3 ro, vec3 rd, vec3 pa, vec3 pb, float r){
  vec3 ba = pb - pa, oa = ro - pa; float baba = dot(ba,ba), bard = dot(ba,rd), baoa = dot(ba,oa), rdoa = dot(rd,oa), oaoa = dot(oa,oa);
  float a = baba - bard*bard, b = baba*rdoa - baoa*bard, c = baba*oaoa - baoa*baoa - r*r*baba, h = b*b - a*c; if (h < 0.) return vec2(1., -1.);
  h = sqrt(h); float t0 = (-b - h) / a, y0 = baoa + t0*bard;
  if (y0 <= 0. || y0 >= baba) { vec3 oc = y0 <= 0. ? oa : ro - pb; float bb = dot(rd,oc), cc = dot(oc,oc) - r*r, hh = bb*bb - cc; if (hh < 0.) return vec2(1.,-1.); t0 = -bb - sqrt(hh); }
  return vec2(t0, t0 + 1.);
}
vec3 pill(vec2 p, vec3 c, vec3 s, float kind, inout float a, inout float depth, vec3 prev){
  vec3 ro = vec3(p, 4.), rd = vec3(0.,0.,-1.); vec2 k = capIv(ro, rd, c - s * .0001, c + s * L, R); 
  /* the flat cut */
  float dn = dot(rd, s), tp = -dot(ro - c, s) / dn; vec3 q = ro + rd * tp; bool cut = false; float t = k.x; if (k.x > k.y) t = 1e5;
  vec3 P = ro + rd * t; if (t < 1e4 && dot(P - c, s) < 0.) t = 1e5; if (dn > 0. && length(q - c) < R) { if (tp < t) { t = tp; cut = true; } }
  if (t > 1e4 || t > depth) return prev; depth = t; P = ro + rd * t; float h = clamp(dot(P - c, s) / L, 0., 1.); vec3 n = cut ? -s : normalize(P - c - s * h * L); float al = dot(P - c, s) / L;
  vec3 l = normalize(vec3(-.45,.75,.65)); float dif = clamp(dot(n, l) * .5 + .5, 0., 1.), f = pow(1. - clamp(n.z, 0., 1.), 4.); vec3 col;
  if (kind < .5) { /* opal: light goes in and wanders */
    vec3 deep = mix(srgb(255.,168.,120.), srgb(255.,240.,226.), smoothstep(.15,.95,dif)); col = deep * (.62 + .5 * dif); col += srgb(255.,120.,60.) * .42 * smoothstep(.6,.0,dif) * (1. - n.z * .5); col += srgb(150.,196.,226.) * .20 * smoothstep(.2,1.,n.y) ;
    if (cut) { float r = length(P - c) / R; col = mix(srgb(255.,226.,196.) * 1.25, srgb(255.,120.,58.), smoothstep(.3,1.,r)); }
  } else { /* persimmon glass, lit from behind */
    float g = noise(vec2(al * 2.4 - uTime * .1, dot(P - c, vec3(0.,1.,0.)) / R * 1.8 + uSpin)); col = mix(srgb(196.,28.,14.), srgb(255.,92.,24.), smoothstep(.1,.9,dif * .6 + g * .55)); col += srgb(255.,196.,110.) * .75 * pow(clamp(1. - abs(n.y + .35) * 1.2, 0., 1.), 3.) * (.4 + g); col *= .9; if (cut) { float r = length(P - c) / R; col = mix(srgb(255.,170.,80.) * 1.3, srgb(200.,30.,12.), smoothstep(.1,1.,r)); }
  }
  vec3 rf = env(reflect(rd, n)); col = mix(col, rf, .045 + .75 * f); col += rf * .055 * step(1.6, rf.r); a = 1.; return col;
}
vec3 scene(vec2 p, float inside){
  float asp = uRes.x / uRes.y; vec3 wall = mix(srgb(243.,240.,235.), srgb(226.,224.,222.), smoothstep(-.3,1.,noise(p * .8 + 4.) + .5 * p.y * .4)); float ca = p.x - uEdge; vec2 cp = p; cp.x += p.y * .42; float st = .5 + .5 * sin((cp.x - uEdge) * 6.2832 / uFlute * .62); st = pow(st, 3.); vec3 thrown = field(vec2(uEdge + .35 - (cp.x - uEdge) * .55, p.y * .8 - .28)); float cf = exp(-abs(ca + .1) * 1.05) * smoothstep(.75,-.9,p.y + .12 * noise(p * 3.)) * step(ca, 0.); wall *= mix(vec3(1.), thrown * 1.12 + .12, cf * (.34 + .56 * st)); vec3 c = mix(wall, field(p), inside);
  /* its shadow on whatever is behind */
  float g = uOpen * R * .8; vec2 sp = p - cm.xy - vec2(.10,-.20) * R * 2.2; float al = dot(sp, ax.xy), sd = length(sp - ax.xy * clamp(al, -L - g, L + g)); c *= 1. - .52 * smoothstep(R * 1.35, R * .2, sd) * mix(vec3(1.), vec3(.55,.9,1.), inside);
  if (inside < .5) { vec2 uv = vec2(p.x / asp, p.y) * .5 + .5; float w = texture2D(uWord, uv).r; c = mix(c, srgb(20.,17.,26.), w); } float a = 0., d = 1e4; vec3 col = c; col = pill(p, cm - ax * (g + .004), -ax, 1., a, d, col); col = pill(p, cm + ax * (g + .004), ax, 0., a, d, col);
  /* discs in the gap */
  if (uOpen > .01) for (int i = 0; i < 5; i++) { float f = float(i) - 2.; vec3 cc = cm + ax * f * g * .36; vec3 ro = vec3(p,4.), rd = vec3(0.,0.,-1.); float dn = dot(rd, ax), tp = (-R * .05 * sign(-dn) * -1. - dot(ro - cc, ax)) / dn; vec3 q = ro + rd * tp; float r = length(q - cc) / (R * .74); vec3 q2 = q - ax * R * .11 * sign(-dn) * -1.; if (r < 1. && tp < d) { d = tp; float an = atan(dot(q - cc, vec3(0.,1.,0.)), dot(q - cc, normalize(cross(ax, vec3(0.,1.,0.))))); float st = pow(abs(cos(an + uSpin * .4 + f)), 22.) + .5 * pow(abs(cos(an + 1.2)), 50.); col = mix(srgb(196.,148.,120.), srgb(255.,232.,214.), st) * (.9 + .1 * sin(r * 140.)); col *= .75 + .25 * smoothstep(1.,.96,r) ; } }
  return col;
}
void main(){
  vec2 p = (gl_FragCoord.xy - .5 * uRes) / uRes.y * 2.; float asp = uRes.x / uRes.y; R = uSize; L = R * 1.42; float a = uTilt.x, b = uTilt.y; ax = normalize(vec3(cos(a) * cos(b), sin(a) * cos(b), sin(b))); cm = uPos;
  vec3 col; float e = uEdge, fw = uFlute, px = 2. / uRes.y;
  if (p.x < e || p.x > uEnd) { col = scene(p, 0.); float sh = p.x < e ? exp(-(e - p.x) * 13.) : exp(-(p.x - uEnd) * 13.); col *= 1. - .22 * sh; col = mix(col, field(vec2(p.x < e ? e + (e - p.x) : p.x, p.y)), .16 * exp(-abs(p.x - e) * 5.) * step(p.x, e)); }
  else {
    float id = floor((p.x - e) / fw), u = fract((p.x - e) / fw) * 2. - 1.; float slope = u * .5 + u * u * u * .5; vec3 s = vec3(0.);
    for (int k = 0; k < 5; k++) { float j = (float(k) - 2.) / 2.; float o = slope * fw * 1.75 + j * fw * .14; vec2 q = vec2(e + (id + .5) * fw - o, p.y + j * .004); vec3 g = scene(q, 1.); s += g * vec3(1. + j * .10, 1., 1. - j * .10); } s /= 5.;
    float rim = pow(abs(u), 9.); s *= 1. - .34 * pow(abs(u), 5.); s += vec3(1.,.97,.93) * (.42 * exp(-pow((u + .62) * 7.5, 2.)) + .10 * exp(-pow((u - .74) * 9., 2.))) * (.45 + .55 * smoothstep(-1.2,1.,p.y)); s *= 1. - .30 * smoothstep(.93,1.,abs(u)); col = s;
    float ed = min(p.x - e, uEnd - p.x); col += vec3(1.) * .9 * smoothstep(px * 5., px * 1., ed); vec2 uv = vec2(p.x / asp, p.y) * .5 + .5; float ws = texture2D(uWord, uv + vec2(-.0035,.008)).r * .35 + texture2D(uWord, uv + vec2(-.007,.015)).r * .25; col *= 1. - .30 * ws; float w = texture2D(uWord, uv).r; col = mix(col, vec3(1.0,.985,.965), w);
  }
  col = pow(clamp(col, 0., 1.), vec3(1. / 2.2)); col += (hash(gl_FragCoord.xy + fract(uTime)) - .5) * .018; gl_FragColor = vec4(col, 1.);
}
