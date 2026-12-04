"""EA's crowd in Fenryr's stands (step 3, "are the stands full and alive?"; Dubai lessons 41, 68; the audit's 679 people
against Bahrain's 34,538).

His model has no crowd cards (Dubai's eacrowd.py turns AC cards into EA members): the stands are tier geometry with
a painted seat texture (`seats`) and a terraced grandstand hill (`MI_ARA_GrandStandHill_01`).  Here the seats come
from the package's own drawn terrain (every lift the import applied is in it): each tread (a connected flat strip)
gets a lattice in its own frame, SEAT_M along its length and ROW_M across (neat rows, the OCD rule), points inside
the tread kept at the tread's height + HIP_M (EA's members stand at hip height: Dubai E1), facing the track across the
tread, OCCUPANCY of them filled.  Zones as Dubai's (lesson 41): a ZONE_M grid, at most ZONE_MAX members, ids above
every id in our file and Bahrain's; Bahrain's grandstand-crowd CrowdZone prototype; our crowd placement file.

    python kmt_run.py crowd_seats <pkg dir> <gamedata dir> <out pkg dir>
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
from kuwaitpkg import trackside as TS
from kuwaitpkg.assemble import pkg_bytes_fresh
from kuwaitpkg.pkgfmt import Pkg, get_path
from kuwaitpkg.stockbundle import _POOL, Pool, bundle

SEAT_KEYS = ("seats", "grandstandhill")
SEAT_M, ROW_M, EDGE_M = 0.55, 0.85, 0.3
HIP_M, OCCUPANCY = 0.92, 0.9
ZONE_M, ZID0, ZONE_MAX = 12.0, 5000000, 120
MIN_TREAD_M2 = 2.0
# Chang (lesson 24): a tier is a narrow step (his stands' treads 0.45-1.49 m deep); a deeper flat face is a walkway, a
# landing or a roof (Dubai lesson 131: no crowd on roofs).  Stands further than MAX_TRACK_M from the circuit face the
# drag strip (grandStand_C*, 400 m away): left empty rather than seated facing the wrong way
MAX_TREAD_DEPTH_M = 1.5
# the main stand's roof slats (26-29 m, under the roof at 30-32 m) are 0.36-0.40 m deep; its tiers 0.45 m and more (lesson 30)
MIN_TREAD_DEPTH_M, MIN_TREAD_LEN_M = 0.43, 1.0
STEP_NEAR_M, STEP_DH_M = 1.2, (0.15, 1.2)
MAX_TRACK_M = 150.0


def seat_triangles(erp: Erp) -> np.ndarray:
    sys.path.insert(0, str(Path(TS.__file__).resolve().parents[2] / "terraingen"))
    from terraingen.verify import mesh_from_erp
    out = []
    for r in erp.resources:
        if not r.name.endswith("terrain.idf?context=render"):
            continue
        m = mesh_from_erp(erp, r.name.split(".idf")[0])
        for k, name in enumerate(m.res.materials):
            if not m.res.material_streams[k] or not any(s in name.lower() for s in SEAT_KEYS):
                continue
            F = m.material_triangles(k)
            if len(F):
                out.append(m.stream_group(k)["position"][:, :3][F].astype(float))
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def treads(T: np.ndarray) -> list[np.ndarray]:
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ln = np.linalg.norm(n, axis=1)
    T = T[(ln > 1e-9) & (np.abs(n[:, 1]) > 0.95 * ln)]
    _, inv = np.unique(np.round(T.reshape(-1, 3), 2), axis=0, return_inverse=True)
    f = inv.ravel().reshape(-1, 3)
    N = int(f.max()) + 1
    A = coo_matrix((np.ones(3 * len(f)), (np.r_[f[:, 0], f[:, 1], f[:, 2]], np.r_[f[:, 1], f[:, 2], f[:, 0]])), shape=(N, N))
    _, lab = connected_components(A, directed=False)
    tl = lab[f[:, 0]]
    return [T[tl == k] for k in np.unique(tl)]


def tiers(trs: list[np.ndarray]) -> list[np.ndarray]:
    """Chang (lesson 30): only treads in a flight of steps: another tread within STEP_NEAR_M (plan view) that stands
    STEP_DH_M higher or lower.  A lone flat face (a roof edge, a landing) is not a tier."""
    def shaped(t):                    # tier-shaped: its narrow side MIN..MAX_TREAD_DEPTH_M, at least MIN_TREAD_LEN_M long
        q = t.reshape(-1, 3)[:, [0, 2]]
        q = q - q.mean(0)
        a = np.linalg.svd(q, full_matrices=False)[2]
        return MIN_TREAD_DEPTH_M <= np.ptp(q @ a[1]) <= MAX_TREAD_DEPTH_M and np.ptp(q @ a[0]) >= MIN_TREAD_LEN_M

    trs = [t for t in trs if shaped(t)]   # a neighbour must be a tier too (a roof slab beside a back rail is not)
    pts, own = [], []
    for k, t in enumerate(trs):
        V = t.reshape(-1, 3)
        pts.append(V); own.append(np.full(len(V), k))
    P, own = np.concatenate(pts), np.concatenate(own)
    kd = cKDTree(P[:, [0, 2]])
    keep = []
    for k, t in enumerate(trs):
        V = t.reshape(-1, 3)
        ok = False
        for v, nb in zip(V, kd.query_ball_point(V[:, [0, 2]], STEP_NEAR_M)):
            nb = np.asarray(nb)
            nb = nb[own[nb] != k]
            dh = np.abs(P[nb, 1] - v[1])
            if ((dh >= STEP_DH_M[0]) & (dh <= STEP_DH_M[1])).any():
                ok = True
                break
        if ok:
            keep.append(t)
    return keep


def seats_on(tread: np.ndarray, track: cKDTree, C: np.ndarray):
    """Lattice points inside one tread (game x, y, z) and the yaw facing the track across it."""
    area = 0.5 * np.abs(np.cross(tread[:, 1] - tread[:, 0], tread[:, 2] - tread[:, 0])[:, 1]).sum()
    if area < MIN_TREAD_M2:
        return np.zeros((0, 3)), np.zeros(0)
    V = tread.reshape(-1, 3)
    c = V[:, [0, 2]].mean(0)
    # Chang (lesson 30): each tread's frame comes from the track, not from its own shape (his main stand's tiers are
    # split by aisles into near-square blocks, whose long axis says nothing): v points at the nearest point of the
    # track, u runs along it.  A tier is MIN..MAX_TREAD_DEPTH_M deep along v and at least MIN_TREAD_LEN_M long along u:
    # a roof rib runs towards the track (short along it) and a rail top is thinner than any tier; depth is the tread's own
    # narrow side (his stands by the straight stand at an angle to it)
    _, i = track.query(c)
    dtrack = float(np.linalg.norm(C[i][[0, 2]] - c))
    v = (C[i][[0, 2]] - c) / max(dtrack, 1e-9)                       # v points at the track
    u = np.array([-v[1], v[0]])
    uu, vv = (V[:, [0, 2]] - c) @ u, (V[:, [0, 2]] - c) @ v
    q = V[:, [0, 2]] - c
    depth = float(np.ptp(q @ np.linalg.svd(q, full_matrices=False)[2][1]))      # the tread's own narrow side
    if not (MIN_TREAD_DEPTH_M <= depth <= MAX_TREAD_DEPTH_M) or uu.max() - uu.min() < MIN_TREAD_LEN_M or dtrack > MAX_TRACK_M:
        return np.zeros((0, 3)), np.zeros(0)
    # columns on one grid along the track (c @ u + k * SEAT_M), so the seats line up from tier to tier (the OCD rule)
    u0 = float(c @ u)
    us = np.arange(np.ceil((u0 + uu.min() + EDGE_M) / SEAT_M) * SEAT_M, u0 + uu.max() - EDGE_M + 1e-6, SEAT_M) - u0
    nrow = max(1, int((vv.max() - vv.min()) // ROW_M))
    vs = vv.min() + (vv.max() - vv.min()) * (np.arange(nrow) + 0.5) / nrow
    G = np.array([c + a * u + b * v for a in us for b in vs]) if len(us) else np.zeros((0, 2))
    P, out = [], []
    A, B, Cc = tread[:, 0], tread[:, 1], tread[:, 2]
    for q in G:
        d1 = (B[:, 0] - A[:, 0]) * (q[1] - A[:, 2]) - (B[:, 2] - A[:, 2]) * (q[0] - A[:, 0])
        d2 = (Cc[:, 0] - B[:, 0]) * (q[1] - B[:, 2]) - (Cc[:, 2] - B[:, 2]) * (q[0] - B[:, 0])
        d3 = (A[:, 0] - Cc[:, 0]) * (q[1] - Cc[:, 2]) - (A[:, 2] - Cc[:, 2]) * (q[0] - Cc[:, 0])
        hit = np.flatnonzero(((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0)))
        if len(hit):
            out.append([q[0], tread[hit[0], :, 1].mean() + HIP_M, q[1]])
    yaw = float(np.arctan2(v[0], v[1]))
    return np.array(out).reshape(-1, 3), np.full(len(out), yaw)


def main(pkg, gd, out):
    pkg, gd, out = Path(pkg), Path(gd), Path(out)
    cl = list(csv.DictReader(open(gd / "centerline.csv")))
    C = np.array([[float(r["x"]), float(r["z"]), -float(r["y"])] for r in cl])
    track = cKDTree(C[:, [0, 2]])
    e = Erp.read(pkg / f"{CODE}.erp")
    T = seat_triangles(e)
    pts, yaws, ntr = [], [], 0
    for tr in tiers(treads(T)):
        p, y = seats_on(tr, track, C)
        if len(p):
            pts.append(p); yaws.append(y); ntr += 1
    P, yaw = np.concatenate(pts), np.concatenate(yaws)
    rng = np.random.default_rng(7)
    keep = rng.random(len(P)) < OCCUPANCY
    P, yaw = P[keep], yaw[keep]
    xz = P[:, [0, 2]]
    if _POOL[0] is None:
        _POOL[0] = Pool()
    crowd = TS.Crowd(_POOL[0].res)
    res = list(e.resources)
    ours = next((r for r in res if r.name == TS.OUR_CROWD), None)
    if ours is not None:
        crowd.zones = list(get_path(Pkg.parse(ours.fragments[0].data()).root, "zones").items)
    li = next(i for i, r in enumerate(res) if r.name.endswith(f"{CODE}-grandstand-crowd.layer"))
    lp = Pkg.parse(res[li].fragments[0].data())
    arr = get_path(lp.root, "instances")
    # rerun on a package it already seated (lesson 30): its own zones (ids from ZID0 up) go first, nothing else is touched
    crowd.zones = [z for z in crowd.zones if get_path(z, "id").as_int() < ZID0]
    zid_of = lambda it: get_path(it, "overrides.CrowdZone.id")
    replaced = sum(1 for it in arr.items if zid_of(it) is not None and zid_of(it).as_int() >= ZID0)
    arr.items = [it for it in arr.items if zid_of(it) is None or zid_of(it).as_int() < ZID0]
    zj, zit = next((j, it) for j, it in TS.Protos().items_where("grandstand-crowd",
                                                                   lambda j: j["template"].endswith("CrowdZone")))
    cell = np.floor(xz / ZONE_M).astype(int)
    keys, inv = np.unique(cell, axis=0, return_inverse=True)
    inv = inv.ravel()
    groups = []
    for k in range(len(keys)):
        m = np.flatnonzero(inv == k)
        ax = int(np.ptp(xz[m, 1]) > np.ptp(xz[m, 0]))
        m = m[np.argsort(xz[m, ax])]
        groups += np.array_split(m, -(-len(m) // ZONE_MAX))
    have = [get_path(z, "id").as_int() for z in crowd.zones]
    zid = max([ZID0] + [i + 1 for i in have])
    for m in groups:
        Q = P[m]
        c = 0.5 * (Q.min(0) + Q.max(0))
        half = 0.5 * (Q.max(0) - Q.min(0)) + np.array([1.0, 1.5, 1.0])
        members = [(q - c, TS.yaw_quat(float(y + rng.normal(0, 0.15))), bool(rng.random() < 0.05)) for q, y in zip(Q, yaw[m])]
        crowd.add(zid, members)
        arr.items.append(TS.zone_item(zit, "grandstand-crowd", 0, zid, c, half))
        zid += 1
    res[li] = Resource.like(res[li].name, res[li], [pkg_bytes_fresh(lp)])
    cr = crowd.resource()
    if ours is not None:
        res[[r.name for r in res].index(TS.OUR_CROWD)] = cr
    else:
        res.insert(li + 1, cr)
    res, st = bundle(res, [res[li]])
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(pkg, out, ignore=shutil.ignore_patterns("*.erp"))
    e.resources = res
    e.write(out / f"{CODE}.erp")
    ids = [get_path(z, "id").as_int() for z in crowd.zones]
    assert len(ids) == len(set(ids)), "duplicate crowd zone ids"
    assert max(len(m) for m in groups) <= ZONE_MAX
    rep = {"replaced_zones": replaced, "seat_triangles": int(len(T)), "treads": ntr, "people": int(len(P)), "zones": len(groups),
           "max_members": int(max(len(m) for m in groups)), "zone_ids": [zid - len(groups), zid - 1],
           "all_people": int(sum(len(get_path(z, "members").items) for z in crowd.zones)), "stock": st}
    (out.parent / "crowd_seats.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


if __name__ == "__main__":
    main(*sys.argv[1:])
