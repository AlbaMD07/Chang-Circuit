"""Pit exit geometry around a world xz point: pit_1, main, collision walls (the user, 9 Dec: cars out of the pits into a wall).
    python pitexit_look.py <erp> [x z r]"""
import sys
import numpy as np
from egoformats import bxml
from egoformats.erp import Erp
from egoformats.trn import WALL_MATERIALS, TrackCollision
from kuwaitpkg.aigen import ts_knots

e = Erp.read(sys.argv[1]); res = e.resources
K = ts_knots(bxml.parse(next(r for r in res if r.name.endswith("_ai_track.trackspacespline")).fragments[0].data()))
print({k: len(v) for k, v in K.items()})
P = np.array(K["pit_1"]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, [0, 2]], axis=0), axis=1))]
print("pit_1 length", round(s[-1], 1))
for f in (0.45, 0.48, 0.52, 0.55, 0.6, 0.65, 0.7, 0.72, 0.748, 0.8, 0.9, 1.0):
    i = np.searchsorted(s, f * s[-1]); i = min(i, len(P) - 1)
    t = P[min(i + 1, len(P) - 1), [0, 2]] - P[max(i - 1, 0), [0, 2]]
    print(f"pit_1 {f:.3f} s{s[i]:7.1f} x{P[i,0]:8.1f} z{P[i,2]:8.1f} heading {np.degrees(np.arctan2(t[1], t[0])):6.1f}")
M = np.array(K.get("main", K.get("main_1", list(K.values())[0])))
