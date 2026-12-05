"""Layered faces in a terrain (lesson 35: the main building flickered in B2): every imported face lying within 4 cm of
a parallel face it overlaps, of any surface, its own material included (checks.py's coplanar test skips a material's own
faces, and grandStand12 / grandStand12_FAR, 3 mm apart in one material, was the largest pair).

    python layered_faces.py <buriram_terrain.erp or package dir> [<hits json>]

Same-facing pairs are the flicker (two faces drawn at one depth); back-to-back pairs show only if the material draws
both sides. A face counts only where its centre lies strictly inside the other's outline (neighbours sharing an edge do
not), so a split face is not counted twice for one overlap."""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from egoformats.erp import Erp
from egoformats.track import CODE
from terraingen.verify import mesh_from_erp

TOL_M = 0.04
MAIN_BUILDING = (-640, -440, -120, 200)          # x0, x1, z0, z1: his main stand and pit building


def surfaces(path):
    p = Path(path)
    e = Erp.read(p / f"{CODE}.erp" if p.is_dir() else p)
    base = next(r.name for r in e.resources if r.name.endswith("_terrain.idf?context=render")
                and "outer" not in r.name).split(".idf")[0]
    m = mesh_from_erp(e, base)
    out = {}
    for k, name in enumerate(m.res.materials):
        if m.res.material_streams[k] and len(m.material_triangles(k)):
            out[name.rsplit("/", 1)[-1].removesuffix(".material")] = \
                m.stream_group(k)["position"][m.material_triangles(k)][..., :3].astype(float)
    return out


def main(path, hits_out=None):
    S = surfaces(path)
    names = list(S)
    O = np.concatenate([S[k] for k in names])
    own = np.concatenate([np.full(len(S[k]), i) for i, k in enumerate(names)])
    on = np.cross(O[:, 1] - O[:, 0], O[:, 2] - O[:, 0])
    a = np.linalg.norm(on, axis=1)
    ok = a > 1e-6
    on[ok] /= a[ok, None]
    oc = O.mean(1)
    orad = np.linalg.norm(O - oc[:, None], axis=2).max(1)
    rmax = min(float(np.percentile(orad[ok], 99.9)), 20.0)
    tree = cKDTree(oc)
    isac = np.array([names[o].startswith("ac_") for o in own])
    x0, x1, z0, z1 = MAIN_BUILDING
    tot, main, pairs, hits = Counter(), Counter(), Counter(), []
    for j in np.where(ok & isac)[0]:
        c = np.array(tree.query_ball_point(oc[j], rmax), int)
        c = c[(c != j) & ok[c]]
        c = c[np.linalg.norm(oc[c] - oc[j], axis=1) <= orad[c] + 0.05]
        c = c[np.abs(on[c] @ on[j]) > 0.995]
        d = ((oc[j] - O[c, 0]) * on[c]).sum(1)
        k = np.abs(d) < TOL_M
        c, d = c[k], d[k]
        if not len(c):
            continue
        p = oc[j][None] - d[:, None] * on[c]
        v0, v1, v2 = O[c, 1] - O[c, 0], O[c, 2] - O[c, 0], p - O[c, 0]
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        den = np.maximum(d00 * d11 - d01 * d01, 1e-12)
        u, w = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
        m = (u >= 0.01) & (w >= 0.01) & (u + w <= 0.99)
        if not m.any():
            continue
        q = int(np.argmin(np.abs(d[m])))
        o = c[m][q]
        kind = "same" if on[o] @ on[j] > 0 else "back"
        A = float(a[j] / 2)
        tot[kind] += A
        if x0 < oc[j, 0] < x1 and z0 < oc[j, 2] < z1:
            main[kind] += A
        pairs[(names[own[j]], names[own[o]], kind)] += A
        hits.append([names[own[j]], names[own[o]], kind, *oc[j].round(2).tolist(), round(float(d[m][q]) * 1000, 1), round(A, 3)])
    rep = {"same_facing_m2": round(tot["same"]), "back_to_back_m2": round(tot["back"]),
           "main_building": {"same_facing_m2": round(main["same"]), "back_to_back_m2": round(main["back"])},
           "pairs": [[*k, round(v, 1)] for k, v in pairs.most_common(15)]}
    if hits_out:
        Path(hits_out).write_text(json.dumps(hits))
    print(json.dumps(rep, indent=1))
    return rep


if __name__ == "__main__":
    main(*sys.argv[1:])
