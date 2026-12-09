"""lint's trackspace.reach cells (ground a car reaches that no volume holds), each placed in pit_1's frame: s along the
pit lane, lateral (+ = towards the garages), and its distance from the track edge (lesson 37).
    python reach_where.py <pkg dir> <gamedata dir>"""
import sys
import numpy as np
import kuwaitpkg.lint as LI
from egoformats import bxml
from egoformats.erp import Erp
from kuwaitpkg.aigen import ts_knots
import pit_space as PS
from pathlib import Path

cx = LI.Ctx(Path(sys.argv[1]), Path(sys.argv[2]), 2.0)
cap = {}
orig = cx.in_volumes
def spy(pts, *a, **k):
    h = orig(pts, *a, **k)
    if not a and not k:
        cap['pts'], cap['h'] = np.array(pts), h
    return h
cx.in_volumes = spy
r = LI.c_reach(cx)
print(r.summary if hasattr(r, 'summary') else r)
pts = cap['pts'][[not x for x in cap['h']]]
res = Erp.read(Path(sys.argv[1]) / 'buriram.erp').resources
K = ts_knots(bxml.parse(next(x for x in res if x.name.endswith('_ai_track.trackspacespline')).fragments[0].data()))
F = PS.PitFrame(np.array(K['pit_1'])[:, [0, 2]])
from collections import Counter
c = Counter()
for p in pts:
    i, s, lat, d = F.at(p)
    key = (int(s // 25 * 25), 'garages' if lat < 0 else 'track', int(min(abs(lat), 60) // 5 * 5)) if d < 60 else ('far',)
    c[key] += 1
for k, v in sorted(c.items(), key=lambda kv: str(kv[0])):
    if v >= 3: print(k, v)
