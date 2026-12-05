"""Placed objects against the terrain and each other (lesson 36; KMT H102: "a flicker the user puts on one object can
come from the surface it hangs on ... measure every pair of surfaces in the area").

    python placed_fight.py <package dir> <gamedata> <out json> [x0 x1 z0 z1]   (default: the whole circuit)

Every layer instance's LOD-0 triangles (lint's model_tris, placed by its matrix) and every terrain triangle: a face
within TOL_M of a parallel face it overlaps (centre strictly inside), same-facing or back to back, of another object or
of the terrain. KMT H50: 3 cm still flickered in game; Dubai 24: 6 cm apart is clear. TOL_M = 0.06."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from kuwaitpkg import lint as L
from kuwaitpkg import dressing as D

TOL_M = 0.06
SMALL_R_M = 2.0


def placed(cx, box):
    out = []
    for r in cx.erp.resources:
        m = re.search(r"-([^/]+)\.layer$", r.name)
        if not m or not r.name.endswith(".layer"):
            continue
        layer = m.group(1)
        for it in cx.items(layer):
            T = cx.model_tris(it["model"])
            if T is None:
                continue
            P = np.c_[T.reshape(-1, 3), np.ones(len(T) * 3)] @ it["M"]
            W = P[:, :3].reshape(-1, 3, 3)
            if box:
                c = W.mean(1)
                if not ((c[:, 0] > box[0]) & (c[:, 0] < box[1]) & (c[:, 2] > box[2]) & (c[:, 2] < box[3])).any():
                    continue
            out.append((f"{layer}:{it['model']}", it["name"], W))
    return out


def main(pkg, gd, out, *box):
    box = [float(b) for b in box] if box else None
    cx = L.Ctx(Path(pkg), Path(gd))
    groups = [(f"terrain:{k}", "terrain", T) for k, T in cx.surfaces.items()]
    if box:                                         # only terrain faces that reach into the box (plus a margin)
        def inbox(T, m=10.0):
            lo, hi = T[..., [0, 2]].min(1), T[..., [0, 2]].max(1)
            return (hi[:, 0] > box[0] - m) & (lo[:, 0] < box[1] + m) & (hi[:, 1] > box[2] - m) & (lo[:, 1] < box[3] + m)
        groups = [(a, b, T[inbox(T)]) for a, b, T in groups]
        groups = [g for g in groups if len(g[2])]
    groups += placed(cx, box)
    O = np.concatenate([g[2] for g in groups])
    gid = np.concatenate([np.full(len(g[2]), i) for i, g in enumerate(groups)])
    on = np.cross(O[:, 1] - O[:, 0], O[:, 2] - O[:, 0])
    a = np.linalg.norm(on, axis=1)
    ok = a > 1e-7
    on[ok] /= a[ok, None]
    oc = O.mean(1)
    orad = np.linalg.norm(O - oc[:, None], axis=2).max(1)
    small = ok & (orad <= SMALL_R_M)                # small faces through a tight tree, the few large ones directly
    si, big = np.nonzero(small)[0], np.nonzero(ok & ~small)[0]
    tree = cKDTree(oc[si])
    isp = np.array([not groups[g][0].startswith("terrain:") for g in gid])
    sel = ok & isp
    if box:
        sel &= (oc[:, 0] > box[0]) & (oc[:, 0] < box[1]) & (oc[:, 2] > box[2]) & (oc[:, 2] < box[3])
    pairs, hits = Counter(), []
    for j in np.where(sel)[0]:
        c = np.r_[si[np.array(tree.query_ball_point(oc[j], orad[j] + SMALL_R_M + 0.05), int)], big]
        c = c[(gid[c] != gid[j])]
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
        pairs[(groups[gid[j]][0], groups[gid[o]][0], kind)] += A
        hits.append([groups[gid[j]][0], groups[gid[j]][1], groups[gid[o]][0], groups[gid[o]][1], kind,
                     *oc[j].round(2).tolist(), round(float(d[m][q]) * 1000, 1), round(A, 3)])
    rep = {"objects": len(groups), "pairs": [[*k, round(v, 2)] for k, v in pairs.most_common(40)]}
    Path(out).write_text(json.dumps({**rep, "hits": hits}, indent=0))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
