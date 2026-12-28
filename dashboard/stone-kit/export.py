"""Turns the renders into the small files the site uses. python3 export.py [what...]"""
import sys, os, math
from PIL import Image
O = 'work/out/'; T = '../public/stone/'; what = sys.argv[1:] or ['slabs', 'cap', 'dial', 'bits', 'coin', 'frame']
def av(im, path, q): os.makedirs(os.path.dirname(T + path) or T, exist_ok=True); im.save(T + path, quality=q, speed=4); return os.path.getsize(T + path)
tot = {}
if 'slabs' in what:
    for n, q in (('hero', 70), ('quiet', 66), ('deep', 66), ('last', 66), ('jade', 62), ('jade2', 62), ('head', 68), ('ivory', 60)):
        im = Image.open(O + n + '-col.png').convert('RGB'); im = im.resize((2400, round(2400 * im.height / im.width)) if n in ('hero', 'head', 'ivory') else (1900, round(1900 * im.height / im.width)), Image.LANCZOS); print(n, av(im, n + '.avif', q) // 1024)
if 'cap' in what:
    for a, b in (('closed', 'cap-closed.avif'), ('open', 'cap-open.avif')): print(b, av(Image.open(O + 'cap-%s.png' % a), b, 58) // 1024)
    m = s = 0
    for i in range(30):
        im = Image.open(O + 'cap-part-%02d.png' % i); m += av(im, 'cap/m/p%02d.avif' % i, 44); s += av(im.resize((640, round(640 * im.height / im.width)), Image.LANCZOS), 'cap/s/p%02d.avif' % i, 42)
    print('parts', m // 1024, s // 1024); m = s = 0
    for i in range(40):
        im = Image.open(O + 'cap-ring-%02d.png' % i); m += av(im, 'cap/m/r%02d.avif' % i, 46); s += av(im.resize((round(im.width * .56), round(im.height * .56)), Image.LANCZOS), 'cap/s/r%02d.avif' % i, 44)
    print('ring', m // 1024, s // 1024, im.size)
if 'dial' in what:
    print('plate', av(Image.open(O + 'plate.png').resize((1200, 1200), Image.LANCZOS), 'dial-plate.avif', 52) // 1024)
    k = Image.open(O + 'dial-knob.png'); b = Image.open(O + 'dial-bezel.png'); n = k.width; c = n * .5; h = n * 520 / 1400 / 2; print(n, 'bezel', av(b, 'dial-bezel.avif', 50) // 1024, 'knob', av(k.crop((round(c - h), round(c - h), round(c + h), round(c + h))), 'dial-knob.avif', 50) // 1024)
if 'bits' in what:
    for n in ('loupe', 'thumb'): print(n, av(Image.open(O + n + '.png'), n + '.avif', 54) // 1024)
if 'coin' in what:
    m = 0
    for i in range(30): m += av(Image.open(O + 'coin-%02d.png' % i), 'coin/%02d.avif' % i, 46)
    print('coin', m // 1024)
if 'frame' in what:
    W, H, n = 556, 700, 260; P = []
    def side(L, off, amp, ph, k): return [(L * i / n, off + amp * math.sin(2 * math.pi * k * i / n + ph)) for i in range(n + 1)]
    def f(pts):
        q = [(round(x, 1), round(y, 1)) for x, y in pts]; return 'M%g %gl' % q[0] + ' '.join('%g %g' % (round(b[0] - a[0], 1), round(b[1] - a[1], 1)) for a, b in zip(q, q[1:]))
    for amp, k0 in ((7, 26), (4.2, 26)):
        for ph in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            kx, ky = k0, round(k0 * H / W); P += [f(side(W, 9, amp, ph, kx)), f(side(W, H - 9, amp, ph, kx)), f([(y, x) for x, y in side(H, 9, amp, ph, ky)]), f([(W - y, x) for x, y in side(H, 9, amp, ph, ky)])]
    open(T + 'frame.svg', 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" preserveAspectRatio="none"><g fill="none" stroke="#000" stroke-width=".55"><path d="%s"/><rect x="18.5" y="18.5" width="%d" height="%d"/><rect x="21.5" y="21.5" width="%d" height="%d" stroke-width="1.1"/></g></svg>' % (W, H, ''.join(P), W - 37, H - 37, W - 43, H - 43)); print('frame', os.path.getsize(T + 'frame.svg') // 1024)
