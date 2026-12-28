"""Turn finished renders into the files the site loads. python3 export.py [what...]  (writes only into dashboard/public/world)"""
import sys, os, json, base64, io
from PIL import Image, ImageEnhance, ImageFilter
O = os.environ.get('WORLD_OUT', '/tmp/rxt-world') + '/'; D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/public/world/'
def alpha_safe(im, f):
    a = im.getchannel('A'); rgb = f(im.convert('RGB')); rgb.putalpha(a); return rgb
def bleed(im, r=3):
    """Colour just outside the edge follows the edge, so no dark fringe shows when the picture is scaled."""
    a = im.getchannel('A'); return im
def grade(im, sat=1.28, con=1.05, bri=1.0, warm=0.0):
    def f(x):
        x = ImageEnhance.Brightness(x).enhance(bri); x = ImageEnhance.Contrast(x).enhance(con) if con == 1 else x.point([min(255, max(0, round(((i / 255 - 0.42) * con + 0.42) * 255))) for i in range(256)] * 3); x = ImageEnhance.Color(x).enhance(sat)
        if warm: r, g, b = x.split(); r = r.point([min(255, round(i * (1 + warm))) for i in range(256)]); b = b.point([round(i * (1 - warm)) for i in range(256)]); x = Image.merge('RGB', (r, g, b))
        return x
    return alpha_safe(im, f)
def save(im, name, w=None, q=52, wq=76, webp_w=None, avif=True, webp=True):
    def fit(i, w): return i if not w or w == i.width else i.resize((w, round(i.height * w / i.width)), Image.LANCZOS)
    s = []
    if avif: p = D + name + '.avif'; fit(im, w).save(p, 'AVIF', quality=q, speed=5); s.append(os.path.getsize(p) // 1024)
    if webp: p = D + name + '.webp'; fit(im, webp_w or w).save(p, 'WEBP', quality=wq, method=6, alpha_quality=80); s.append(os.path.getsize(p) // 1024)
    print(name, s, flush=True)
G = {'morning': (1.34, 1.08, 1.02, 0.03), 'midday': (1.5, 1.14, 1.06, 0.02), 'evening': (1.24, 1.06, 1.02, 0.0), 'night': (1.2, 1.06, 1.1, 0.0)}
what = sys.argv[1:]
def stale(src, name):
    d = D + name + '.webp'; return os.path.exists(O + src + '.png') and (not os.path.exists(d) or os.path.getmtime(d) < os.path.getmtime(O + src + '.png'))
for l in G:
    for v, w, ww in (('w', 2200, 1700), ('t', 900, 900)):
        for y in ('back', 'mid', 'front'):
            n = f'{v}-{l}-{y}'
            if ('land' in what and stale(n, n)) or n in what: save(grade(Image.open(O + n + '.png').convert('RGBA'), *G[l]), n, w, 54, 74, ww)
if 'ship' in what:
    for i in range(16):
        n = 'ship-%02d' % i
        if stale(n, n): save(grade(Image.open(O + n + '.png').convert('RGBA'), 1.16, 1.04), n, 920, 56, 80, 760)
    if os.path.exists(O + 'ship.json'):
        j = json.load(open(O + 'ship.json')); json.dump([j[str(i)] for i in range(len(j))], open(D + 'ship.json', 'w'), separators=(',', ':'))
    for n in ('ship-front', 'ship-back'):
        if os.path.exists(O + n + '-00.png'): save(grade(Image.open(O + n + '-00.png').convert('RGBA'), 1.16, 1.04), n, 920, 56, 80, 760)
if 'bits' in what:
    save(grade(Image.open(O + 'sun.png').convert('RGBA'), 1.12, 1.03, 1.04), 'sun', 420, avif=False, wq=84); save(Image.open(O + 'moon.png').convert('RGBA'), 'moon', 420, avif=False, wq=84)
    save(grade(Image.open(O + 'chute.png').convert('RGBA'), 1.2, 1.05), 'chute', 420, avif=False, wq=80)
    for i in range(4): save(grade(Image.open(O + 'cloud-%d.png' % i).convert('RGBA'), 1.05, 1.12, 1.1), 'puff-%d' % (i + 1), 900, avif=False, wq=78)
if 'coins' in what:
    s = Image.new('RGBA', (24 * 112, 112))
    for i in range(24): s.paste(grade(Image.open(O + 'coin-%02d.png' % i).convert('RGBA'), 1.12, 1.03, 1.05).resize((112, 112), Image.LANCZOS), (i * 112, 0))
    save(s, 'coins', None, 60, 82)
if 'probe' in what:
    b = io.BytesIO(); Image.new('RGB', (2, 2), (200, 180, 90)).save(b, 'AVIF', quality=50); print(base64.b64encode(b.getvalue()).decode())

if 'scale' in what:
    for a, b, w in (('w5', 'w5', 320), ('w3', 'w3', 320), ('w2', 'w2', 320), ('w1', 'w1', 320), ('like', 'like', 200), ('pan', 'scale-pan', 620), ('base', 'scale-base', 1000), ('beam', 'scale-beam', 1400)):
        if stale('scale-' + a, b): save(grade(Image.open(O + 'scale-' + a + '.png').convert('RGBA'), 1.18, 1.05, 1.02), b, w, avif=False, wq=80)
if 'isles' in what:
    for n in [f[:-4] for f in os.listdir(O) if f.startswith('isle-') and f.endswith('.png')]:
        i = Image.open(O + n + '.png').convert('RGBA')
        if (i.width >= 700 or n == 'isle-stamp') and stale(n, n): save(grade(i, 1.3, 1.07, 1.02), n, 360 if n == 'isle-stamp' else 1000, avif=False, wq=80)
if 'desk' in what:
    for n in ('desk-lit', 'desk-dim'):
        i = Image.open(O + n + '.png').convert('RGB')
        if i.width > 1500 and stale(n, n): i = ImageEnhance.Color(i).enhance(1.15); save(i, n, 1900, 56, 74, 1600)
if 'buddies' in what:
    for k in ('happy', 'think', 'wow'):
        if not stale('buddy-' + k, 'buddy-' + k): continue
        i = bleed(grade(Image.open(O + 'buddy-' + k + '.png').convert('RGBA'), 1.3, 1.16, 1.06)); i = i.crop(i.getbbox())
        i.resize((300, round(i.height * 300 / i.width)), Image.LANCZOS).save(D + 'buddy-' + k + '.webp', quality=84, method=6)
