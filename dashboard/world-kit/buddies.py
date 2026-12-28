"""The coin buddy on his own: he looks over the edge of pop-ups and sits on empty pages. python3 buddies.py <happy|think|wow> <width> <samples>"""
from bits import *
sys.path.insert(0, BUDDY_KIT)
which, W, spp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); reset(5); import kit, buddy; gold(); gold_satin()
L, R = {'happy': ('up', 'up'), 'think': ('idle', 'up'), 'wow': ('out', 'out')}[which]
buddy.build((0, 0, 0.0), L, R, which, 1.0, 0.0)
world(col='ffe9c4', top='9fd8ee', strength=0.62); sun((52, 0, -46), 8.0, 'ffdca0', 2.0); area((4.5, -5, 2.5), (0, 0, 1.2), 420, 'ffd9a0', 2.5); area((-5, 3, 3), (0, 0, 1.2), 700, '9ff0d0', 2.5)
setup(W, W, spp, 'AgX - Punchy', exposure=0.6); camera((0, -17, 3.2), (0, 0, 1.15), 150)
shoot('buddy-' + which)
