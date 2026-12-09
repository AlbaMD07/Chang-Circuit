"""The pit lane's track space as a gate (lesson 37; Brno lesson 40, Aragón PITLANE_CHECKLIST §1).

    python lane_gate.py <erp> <pitmeasure json> <pit_space.json>

The same measurement as lanecheck.py (Brno's, whole lane), with pass marks:
  * no main volume more than 0.5 m in from a standing wall over the lane anywhere pit_space found the lane apart from
    the track (its apart_s), short of the last EDGE_M where the lane opens onto the track at the exit;
  * no lane asphalt (to the wall or the asphalt's edge, lanecheck's measure) in neither list (a car there is off the
    circuit and reset; B3 13 samples, B4.1 0);
  * every pit object (PitBox, F1Garage, PitGarage, the safety car) in the pit list and not in the main list.
B3 (driven by the user) fails the second (13 samples at the pit wall's ends); B4 failed the first (main volumes 0.5-1 m
from pit_1 along the whole box row and at the entry and exit, 665 samples); B4.1 passes all three."""
import json
import sys

import numpy as np
from matplotlib.path import Path as MP

from egoformats import bxml
from egoformats.erp import Erp
from kuwaitpkg.aigen import ts_knots
from kuwaitpkg.pkgfmt import Pkg, get_path

EDGE_M = 20.0

res = Erp.read(sys.argv[1]).resources
rows = json.load(open(sys.argv[2]))
apart = json.load(open(sys.argv[3]))["apart_s"]
ms = np.array([r["s"] for r in rows])
K = ts_knots(bxml.parse(next(r for r in res if r.name.endswith("_ai_track.trackspacespline")).fragments[0].data()))
pit = np.array(K["pit_1"])[:, [0, 2]]
s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pit, axis=0), axis=1))]
doc = bxml.parse(next(r for r in res if r.name.endswith(".trackspacedata")).fragments[0].data())
Pv, Mv = [], []
for vl in doc.root.elements("VolumeList"):
    for v in vl.elements():
        g = v.find("Gates").elements()
        pt = lambda a, k: np.array([float(c) for c in g[a].get(f"point{k}").split(",")])[[0, 2]]
        (Pv if vl.get("type") == "pit" else Mv).append(MP(np.array([pt(0, 1), pt(0, 4), pt(1, 4), pt(1, 1)])))
inP = lambda q: any(m.contains_point(q) for m in Pv)
inM = lambda q: any(m.contains_point(q) for m in Mv)

intr, near = [], []
for ss in np.arange(100, s[-1] - 10, 2.0):
    i = np.searchsorted(s, ss)
    p = pit[i]
    t = pit[min(i + 1, len(pit) - 1)] - pit[i - 1]
    t /= np.linalg.norm(t)
    nr = np.array([t[1], -t[0]])
    r = rows[int(np.argmin(abs(ms - ss)))]
    for sg, a, w in ((-1, r["asph_l"], r["wall_l"]), (1, r["asph_r"], r["wall_r"])):
        mo = [o for o in np.arange(0, min(a, w), 0.1) if inM(p + sg * o * nr)]
        if mo and w < 30 and w - min(mo) > 0.5 and apart[0] <= ss <= apart[1] - EDGE_M:
            intr.append((int(ss), round(float(w - min(mo)), 1)))
        for o in np.arange(0.0, min(a, w) - 0.1, 0.25):
            q = p + sg * o * nr
            if not inP(q) and not inM(q):
                near.append((int(ss), round(float(sg * o), 2)))

bad_obj = []
for r in res:
    nm = r.name.split("/")[-1]
    if not (nm.endswith("-vehicles.layer") or nm.endswith("safety_car.layer")):
        continue
    for it in get_path(Pkg.parse(r.fragments[0].data()).root, "instances").items:
        on = get_path(it, "name").text().split("$")[-1]
        if not on.startswith(("PitBox", "F1Garage", "PitGarage", "VehiclePlacement")):
            continue
        xz = np.array(get_path(it, "overrides.WorldObject.transform").as_floats())[[12, 14]]
        if not inP(xz) or inM(xz):
            bad_obj.append(on)

print(f"lane_gate: main over the lane inside s {apart[0]:.0f}-{apart[1] - EDGE_M:.0f}: {len(intr)} {intr[:10]}; "
      f"lane asphalt in no list: {len(near)} {near[:10]}; pit objects not pit-only: {bad_obj}")
sys.exit(0 if not intr and not near and not bad_obj else 1)
