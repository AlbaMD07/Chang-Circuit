"""Track-space outer edges that cover the run-off between two sections (lesson 36).

    python tools/chang/ts_span.py <pkg dir in (after kuwaitpkg.tsreach)> <out dir> <centerline.csv>

kuwaitpkg.tsreach pushes each cross-section's outer edge to the barrier it meets, but the volume between two sections
is a quad: its outer edge is the straight line between their two ends. Where the wall steps out between them (Chang
s 625 L: the wall 10 m out at one section and 23 m at the next, in a bay between) that line cuts off a triangle of
reachable run-off, and a car driving into it is taken out of the circuit and reset (lint trackspace.reach, B3: 160 m2
at s 600-650 L, 4225 L, 4400 R, 975 L).

Here each volume's outer edge is sampled at SAMPLES points between its sections: the barrier (tsreach's own
Ground2D.reach) is found along the interpolated section direction, and where it lies beyond the straight edge both
ends are pushed out by the shortfall, never past tsreach's MAX_M nor across the half-way line to another part of the
lap (tsreach's Parts.limit). Pit-lane volumes are not avoided: at the pit entry and exit the pit road joins the
run-off with no wall between, and EA's own Bahrain holds 63% of its pit-lane volume area in main volumes too (Chang:
53% after tsreach, 61% after this pass; holding the pushes out of the pit volumes left 103 m2 unreachable there). A section whose outer point tsreach fanned (the inside of a tight corner: its outer point
is not on its own direction) is kept. Track limits, the pit list and every other resource are unchanged; lint's
trackspace.overlap and the crossing check below hold the result."""
import json
import shutil
import sys
from pathlib import Path

import numpy as np

from egoformats import bxml
from egoformats.erp import Erp
from kuwaitpkg import aigen as A
from kuwaitpkg import route6 as R6
from kuwaitpkg import trackspacedata as TD
from kuwaitpkg import tsreach as T

SAMPLES = 9
MIN_SHORT_M = 0.5


def main(pkg, out, centerline):
    pkg, out = Path(pkg), Path(out)
    e = Erp.read(pkg / f"{R6.CODE}.erp")
    res = list(e.resources)
    ground = T.Ground2D(next(r for r in res if r.name == R6.N_TRN).fragments[0].data())
    parts = T.Parts(Path(centerline))
    i_ts = next(i for i, r in enumerate(res) if r.name.endswith(".trackspacedata"))
    doc = bxml.parse(res[i_ts].fragments[0].data())
    main_ = next(v for v in doc.root.elements("VolumeList") if v.get("type") == "main")
    vols = [v.find("Gates").elements() for v in main_.elements()]
    m = len(vols)
    secs = [[T._pt(v[0], k) for k in (1, 2, 3, 4)] for v in vols]
    lim = {0: [s[1] for s in secs], 1: [s[2] for s in secs]}           # track limit, right / left
    cur = {0: [s[0] for s in secs], 1: [s[3] for s in secs]}           # outer edge as tsreach left it
    # the section direction: the previous build's (ts_rebuild) square to the road, tsreach only lengthened it
    dirs, length, fanned = {}, {}, {}
    for sd in (0, 1):
        d = [c - l for c, l in zip(cur[sd], lim[sd])]
        length[sd] = np.array([np.linalg.norm(x[[0, 2]]) for x in d])
        dirs[sd] = [x / max(n, 1e-9) for x, n in zip(d, length[sd])]
    # a fanned outer point is not square to the road: compare with the section's own track-limit line
    for sd in (0, 1):
        fanned[sd] = set()
        for i in range(m):
            across = secs[i][1] - secs[i][2] if sd == 0 else secs[i][2] - secs[i][1]
            across = across[[0, 2]] / max(np.linalg.norm(across[[0, 2]]), 1e-9)
            if abs(float(dirs[sd][i][[0, 2]] @ across)) < 0.97:
                fanned[sd].add(i)
    new = {sd: length[sd].copy() for sd in (0, 1)}
    pushed = []
    for sd in (0, 1):
        for i in range(m):
            j = (i + 1) % m
            if i in fanned[sd] or j in fanned[sd]:
                continue
            short = 0.0
            for t in np.linspace(0, 1, SAMPLES + 2)[1:-1]:
                st = lim[sd][i] * (1 - t) + lim[sd][j] * t
                u = dirs[sd][i] * (1 - t) + dirs[sd][j] * t
                r, why = ground.reach(st, st + u)
                if why != "wall":
                    continue
                # where the straight outer edge crosses this sample's line (2-D)
                a, b = (lim[sd][i] + dirs[sd][i] * new[sd][i])[[0, 2]], (lim[sd][j] + dirs[sd][j] * new[sd][j])[[0, 2]]
                p, w = st[[0, 2]], u[[0, 2]] / max(np.linalg.norm(u[[0, 2]]), 1e-9)
                M = np.array([w, a - b]).T
                if abs(np.linalg.det(M)) < 1e-9:
                    continue
                k = np.linalg.solve(M, a - p)[0]
                short = max(short, r - k)
            if short > MIN_SHORT_M:
                for k in (i, j):
                    cap = min(T.MAX_M, parts.limit(lim[sd][k], lim[sd][k] + dirs[sd][k],
                                                   parts.s_of(((secs[k][1] + secs[k][2]) / 2)[[0, 2]])))
                    new[sd][k] = min(max(new[sd][k], length[sd][k] + short), cap)
                pushed.append({"volume": i, "side": "right" if sd == 0 else "left", "short_m": round(short, 1)})

    def outer(i, sd):
        return lim[sd][i] + dirs[sd][i] * new[sd][i] if i not in fanned[sd] else cur[sd][i]

    def crosses(i, sd):
        j = (i + 1) % m
        a0, a1, b0, b1 = outer(i, sd), lim[sd][i], outer(j, sd), lim[sd][j]
        return TD._segs_cross(a0, a1, b0, b1) or TD._segs_cross(a0, b0, a1, b1)

    bad = [(i, sd) for i in range(m) for sd in (0, 1) if crosses(i, sd)]
    if bad:
        raise SystemExit(f"outer edges cross after the push: {bad[:10]}")
    for i, v in enumerate(vols):
        for g, k in ((v[0], i), (v[1], (i + 1) % m)):
            T._set(g, 1, outer(k, 0))
            T._set(g, 4, outer(k, 1))
    res[i_ts] = A.replace_data(res[i_ts], [bxml.encode_stream(doc), bxml.string_stats(doc)]
                               if len(res[i_ts].fragments) == 2 else [bxml.encode_stream(doc)])
    if out.exists():
        shutil.rmtree(out)
    pk = out / "package"
    shutil.copytree(pkg, pk, ignore=shutil.ignore_patterns("*.erp"))
    o = Erp(e.version)
    o.resources = res
    o.write(pk / f"{R6.CODE}.erp")
    rep = {"volumes_pushed": len(pushed), "fanned_kept": {k: sorted(v) for k, v in fanned.items()}, "pushed": pushed}
    (out / "ts_span.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "pushed"}), json.dumps(pushed))


if __name__ == "__main__":
    main(*sys.argv[1:])
