"""Which track-space volumes hold points beside pit_1 (lesson 37).  python ts_probe.py <erp> <s0> <s1> <step> <lat,lat,...>
lateral + = towards the track (pit_space's sense), from the garages' side found from the PitGarages."""
import sys
import numpy as np
from matplotlib.path import Path as MP
from egoformats import bxml
from egoformats.erp import Erp
from kuwaitpkg.aigen import ts_knots
from kuwaitpkg.pkgfmt import Pkg, get_path
import pit_space as PS
res = Erp.read(sys.argv[1]).resources
K = ts_knots(bxml.parse(next(r for r in res if r.name.endswith('_ai_track.trackspacespline')).fragments[0].data()))
F = PS.PitFrame(np.array(K['pit_1'])[:, [0, 2]])
veh = next(r for r in res if r.name.endswith('-vehicles.layer'))
gs = np.sign(np.mean([F.at(np.array(get_path(it, 'overrides.WorldObject.transform').as_floats())[[12, 14]])[2]
                      for it in get_path(Pkg.parse(veh.fragments[0].data()).root, 'instances').items
                      if get_path(it, 'name').text().split('$')[-1].startswith('PitGarage')]))
doc = bxml.parse(next(r for r in res if r.name.endswith('.trackspacedata')).fragments[0].data())
V = []
for vl in doc.root.elements('VolumeList'):
    for v in vl.elements():
        g = v.find('Gates').elements()
        pt = lambda a, k: PS.P3(g[a].get(f'point{k}'))[[0, 2]]
        V.append((MP(np.array([pt(0, 1), pt(0, 4), pt(1, 4), pt(1, 1)])), vl.get('type')[0] + v.get('id')))
lats = [float(x) for x in sys.argv[5].split(',')]
for s in np.arange(float(sys.argv[2]), float(sys.argv[3]) + 1e-6, float(sys.argv[4])):
    i = int(np.clip(np.searchsorted(F.ss, s), 0, len(F.ss) - 1))
    row = []
    for l in lats:
        q = F.P[i] - gs * F.N[i] * l
        row.append(f"{l:+.0f}:{'/'.join(n for m, n in V if m.contains_point(q)) or '--'}")
    print(f"s {s:6.1f} " + ' '.join(row))
