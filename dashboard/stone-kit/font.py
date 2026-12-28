"""Playfair 2.0 (SIL OFL) cut down for the site: Latin only, one width, and lining figures as the default figures."""
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont as inst
from fontTools import subset
import os
f = TTFont('work/playfair-latin-standard-normal.woff2'); f = inst(f, {'wdth': 100, 'wght': (300, 300, 700), 'opsz': (5, 60, 1200)})
def sub(tag):
    m = {}
    for fr in f['GSUB'].table.FeatureList.FeatureRecord:
        if fr.FeatureTag == tag:
            for i in fr.Feature.LookupListIndex:
                for st in f['GSUB'].table.LookupList.Lookup[i].SubTable:
                    st = getattr(st, 'ExtSubTable', st); m.update(getattr(st, 'mapping', {}) or {})
    return m
L, T = sub('lnum'), sub('tnum'); cm = f.getBestCmap(); print({chr(c): (cm[c], L.get(cm[c]), T.get(L.get(cm[c], ''), None), T.get(cm[c])) for c in range(0x30, 0x33)})
for t in f['cmap'].tables:
    for c in range(0x30, 0x3a):
        if c in t.cmap: t.cmap[c] = L.get(t.cmap[c], t.cmap[c])
u = list(range(0x20, 0x7f)) + [0xa0, 0xa9, 0xb7, 0xd7, 0xe9, 0x2013, 0x2014, 0x2018, 0x2019, 0x201c, 0x201d, 0x2022, 0x2026, 0x2032, 0x2033, 0xbd, 0xbc, 0x2116]
o = subset.Options(); o.flavor = 'woff2'; o.layout_features = ['kern', 'liga', 'lnum', 'pnum', 'tnum', 'calt', 'ccmp', 'mark']; s = subset.Subsetter(o); s.populate(unicodes=u); s.subset(f); f.flavor = 'woff2'
p = '../public/playfair-rxt.woff2'; f.save(p); print(os.path.getsize(p))
