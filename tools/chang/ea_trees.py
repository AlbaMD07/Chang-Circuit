"""EA's trees where Fenryr's tree cards stood (step 4b, 0.32; Dubai lesson 38 / eadress.py, the user 16 Nov: "everything
EA has").

His trees (aragon.kn5 trees_a / trees_b / trees_c: flat cards) become EA's speedtrees from Bahrain's layer, one per
card: broadleaf for his tall trees (>= BROADLEAF_M), mesquite for the rest (EA's palms are left out: they'd be wrong in
Aragón's dry steppe).  Each stands on the drawn ground at the card's position (the package's own terrain mesh: his
ground, ours where he has none), sunk TREE_SINK_M (KMT dressing), random yaw, scaled to the card's height against the
EA model's own height (from Bahrain's instances of it: their scale), clamped to Bahrain's range.  The cards leave the
import (build_scenery.sh EA_TREES=1).  Nothing within REACH_M of the track edge without a wall between (lint
scene.drivable after; Dubai's drop_reachable).

    python kmt_run.py ea_trees <pkg> <gamedata> <chang> <out pkg>
"""
from __future__ import annotations

import csv
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from egoformats.erp import Erp, Resource
from egoformats.track import CODE
from egoformats.trnquery import Ground
from kuwaitpkg import trackside as TS
from kuwaitpkg.assemble import pkg_bytes_fresh
from kuwaitpkg.pkgfmt import Pkg, Val, get_path
from kuwaitpkg.stockbundle import bundle

T = f"eaid://environment_package/tracks/{CODE}/wep/"
LAYER = "speedtrees"
SRC = "bahrain_common__bahrain-speedtrees.layer.temp0.bin"
BROADLEAF_M, TREE_SINK_M = 9.0, 0.15
# Chang (lesson 26): Mitja Bonca's trees are land.kn5's ksTree models (Material #638: 1,068 trees, 6.5-11.4 m); his
# trees2d01 strips (12 cards ~200 m wide, distant tree walls) are not single trees and stay out.  Buriram is tropical:
# EA's palm for his shorter trees, broadleaf for his tall ones (Aragón used mesquite, a dry-steppe tree)
TREE_KN5, TREE_MATS = "land.kn5", ("Material #638",)
SHORT_KIND = "palm"
GROUND_KEYS = ("grass", "sand", "rock", "apron", "gravel", "dirt", "soil", "grandstandhill", "concrete_ext", "terrain")
EDGE_CLEAR_M = 6.0
MAX_TREES = 1550           # Bahrain's own count (1,542 speedtrees): his 4,449 cards as full EA trees ran a render out of
                           # memory, and the game would carry 3x Bahrain's tree load.  Thinned evenly (a minimum gap,
                           # found by bisection), so his layout stays (rows, wooded hills) at Bahrain's density


def cards(fn: Path) -> np.ndarray:
    """(x, z, height) of every tree card."""
    from acformats import kn5
    k = kn5.read(str(fn / TREE_KN5), load_textures=False)
    Ts = []
    for n, M in k.world_meshes():
        if n.verts is not None and k.materials[n.material].name in TREE_MATS:
            P = np.c_[n.verts["pos"].astype(float), np.ones(len(n.verts))] @ M
            Ts.append(P[n.indices.reshape(-1, 3), :3])
    Tt = np.concatenate(Ts)
    _, inv = np.unique(np.round(Tt.reshape(-1, 3), 3), axis=0, return_inverse=True)
    f = inv.ravel().reshape(-1, 3)
    N = int(f.max()) + 1
    A = coo_matrix((np.ones(3 * len(f)), (np.r_[f[:, 0], f[:, 1], f[:, 2]], np.r_[f[:, 1], f[:, 2], f[:, 0]])), shape=(N, N))
    _, lab = connected_components(A, directed=False)
    tl = lab[f[:, 0]]
    out = []
    for g in np.unique(tl):
        Q = Tt[tl == g].reshape(-1, 3)
        out.append([*Q[:, [0, 2]].mean(0), Q[:, 1].max() - Q[:, 1].min()])
    return np.array(out)


def thin(K: np.ndarray, n_max: int) -> np.ndarray:
    """At most n_max cards, evenly: greedy, tallest first, none within gap of a kept one (gap by bisection)."""
    if len(K) <= n_max:
        return K
    order = np.argsort(-K[:, 2])

    def keep(gap):
        kept, kd = [], None
        pts = []
        for i in order:
            p = K[i, :2]
            if pts and np.min(np.linalg.norm(np.array(pts) - p, axis=1)) < gap:
                continue
            pts.append(p); kept.append(i)
        return kept
    lo, hi = 0.0, 40.0
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        if len(keep(mid)) > n_max:
            lo = mid
        else:
            hi = mid
    return K[keep(hi)]


def ground_of(erp: Erp) -> Ground:
    sys.path.insert(0, str(Path(TS.__file__).resolve().parents[2] / "terraingen"))
    from terraingen.verify import mesh_from_erp
    tris = []
    for r in erp.resources:
        if not r.name.endswith("terrain.idf?context=render"):
            continue
        m = mesh_from_erp(erp, r.name.split(".idf")[0])
        for k, name in enumerate(m.res.materials):
            if m.res.material_streams[k] and any(s in name.lower() for s in GROUND_KEYS):
                F = m.material_triangles(k)
                if len(F):
                    tris.append(m.stream_group(k)["position"][:, :3][F].astype(float))
    return Ground(np.concatenate(tris))


def protos():
    p = Pkg.parse((TS.B2 / SRC).read_bytes())
    by = {}
    for it in get_path(p.root, "instances").items:
        s = str(TS.to_jsonable(it))
        for kind in ("mesquite", "broadleaf", "palm"):
            if f"spt_{kind}" in s:
                M = np.array(get_path(it, "overrides.WorldObject.transform").as_floats()).reshape(4, 4)
                by.setdefault(kind, []).append((it, float(np.linalg.norm(M[1, :3]))))
    return p, by


def main(pkg, gd, fn, out):
    pkg, gd, fn, out = Path(pkg), Path(gd), Path(fn), Path(out)
    cl = list(csv.DictReader(open(gd / "centerline.csv")))
    C = np.array([[float(r["x"]), -float(r["y"])] for r in cl])
    N = np.array([[float(r["nx"]), -float(r["ny"])] for r in cl])
    WL = np.array([float(r["width_left_m"]) for r in cl]); WR = np.array([float(r["width_right_m"]) for r in cl])
    kd = cKDTree(C)
    e = Erp.read(pkg / f"{CODE}.erp")
    G = ground_of(e)
    K = cards(fn)
    K = thin(K, MAX_TREES)
    p, by = protos()
    rng = np.random.default_rng(16)
    items, rep = [], {"cards_kept": int(len(K)), "placed": {}, "no_ground": 0, "near_track": 0}
    _, i = kd.query(K[:, :2])
    lat = ((K[:, :2] - C[i]) * N[i]).sum(1)
    edge = np.where(lat > 0, lat - WL[i], -lat - WR[i])
    for (x, z, h), ed in zip(K, edge):
        if ed < EDGE_CLEAR_M:
            rep["near_track"] += 1
            continue
        hits = np.asarray(G.hits(float(x), float(z))[0], float)
        if not len(hits):
            rep["no_ground"] += 1
            continue
        kind = "broadleaf" if h >= BROADLEAF_M else SHORT_KIND
        it, s0 = by[kind][rng.integers(len(by[kind]))]
        smin, smax = min(s for _, s in by[kind]), max(s for _, s in by[kind])
        sc = float(np.clip(s0 * rng.uniform(0.85, 1.15), smin * 0.8, smax * 1.2))
        a = rng.uniform(0, 2 * np.pi)
        M = np.eye(4)
        M[0, :3] = [np.cos(a) * sc, 0, -np.sin(a) * sc]
        M[1, :3] = [0, sc, 0]
        M[2, :3] = [np.sin(a) * sc, 0, np.cos(a) * sc]
        M[3, :3] = [x, float(hits.max()) - TREE_SINK_M, z]
        items.append(TS.place(it, LAYER, f"ea_tree_{len(items):05d}", M))
        rep["placed"][kind] = rep["placed"].get(kind, 0) + 1
    res = list(e.resources)
    p.root.get("layer").value = LAYER
    get_path(p.root, "instances").items = items
    tmpl = next(r for r in res if r.type == "WOInstances")
    new = Resource.like(T + f"{CODE}-{LAYER}.layer", tmpl, [pkg_bytes_fresh(p)])
    res = [r for r in res if r.name != new.name]
    at = max(i for i, r in enumerate(res) if r.type == "WOInstances")
    res.insert(at + 1, new)
    wn = T + f"{CODE}_common.wep"
    wi = next(i for i, r in enumerate(res) if r.name == wn)
    w = Pkg.parse(res[wi].fragments[0].data())
    lay = w.root.get("layers")
    if new.name not in {str(v.value) for v in lay.items}:
        lay.items.append(Val.str(new.name))
    res[wi] = Resource.like(wn, res[wi], [pkg_bytes_fresh(w)])
    res, st = bundle(res, [new])
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(pkg, out, ignore=shutil.ignore_patterns("*.erp"))
    e.resources = res
    e.write(out / f"{CODE}.erp")
    rep["stock"] = st
    (out.parent / "ea_trees.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


if __name__ == "__main__":
    main(*sys.argv[1:])
