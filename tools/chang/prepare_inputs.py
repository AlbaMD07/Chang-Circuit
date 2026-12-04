"""Chang trackgen inputs from Mitja Bonca's AC GP layout (adapted from MotorLand-Aragon tools/aragon/prepare_inputs.py) (private: output goes under work/, never committed).

    python tools/chang/prepare_inputs.py <AC track folder> <out dir>

Frame: trackgen's local metric frame, x = east, y = north, z = up.  AC is y-up and right-handed; the map
(x, y, z)_AC -> (x, -z, y) is a proper rotation, so the lap keeps its direction (anticlockwise).

Writes:
  centerline.csv          s_m,x,y,z         middle of the asphalt (physics.kn5 ASPH), cut around the AI line,
                                            bulges > 1 m over each side's 81 m median cut back (junctions); 1 m resample from the finish line
  edges_ac.csv            left_x,left_y,right_x,right_y    the AC edges (drivable edge, kerbs included)
  width_asph.csv          x,y,half_left_m,half_right_m     asphalt edge from physics.kn5 ASPH (kerbs not
                          counted: the white line is the limit)
  pit_lane.csv            x,y,z             the AC pit-lane AI line
  markers.json            finish line, sector lines, grid slots, pit boxes in the local frame + their s
  surfaces.json           physics surface triangles per class, local frame (for kerbs / run-off later)
"""
from __future__ import annotations

import csv
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "vendor/kuwait-f1-mod/tools/acformats"))
sys.path.insert(0, str(HERE.parent))
from acformats import kn5  # noqa: E402
import ac_markers  # noqa: E402


def to_local(p):
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], axis=-1)


def ai_points(p: Path):
    b = p.read_bytes()
    _v, n, _l, _s = struct.unpack_from("<4i", b, 0)
    return np.array([struct.unpack_from("<3f", b, 16 + i * 20) for i in range(n)])


def edges(p: Path):
    """AC side_l/side_r.csv: x, y, z with z NEGATED relative to the AI files and meshes (checked on gp: the AI
    line, the timing markers and the physics mesh agree; the edge files only after z -> -z)."""
    return np.array([[float(r[0]), float(r[1]), -float(r[2])] for r in csv.reader(p.open()) if r])


def edges_by_fraction(pl: Path, pr: Path, n=20000):
    """Chang's edge files have different row counts (10,204 / 7,860) and a 4th column, the lap fraction: both
    are interpolated onto one fraction grid (as ac_to_traced_chang.py) so their rows pair up."""
    f = np.linspace(0, 1, n, endpoint=False)
    out = []
    for p in (pl, pr):
        E = np.loadtxt(p, delimiter=",")
        o = np.argsort(E[:, 3]); E = E[o]
        fr = np.r_[E[:, 3] - 1, E[:, 3], E[:, 3] + 1]; Ex = np.vstack([E, E, E])
        P = np.column_stack([np.interp(f, fr, Ex[:, i]) for i in range(3)])
        P[:, 2] *= -1
        out.append(P)
    return out[0], out[1]


def resample_closed(P, step=1.0):
    seg = np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    L = s[-1]
    q = np.arange(0, L, step)
    Q = np.column_stack([np.interp(q, s, np.r_[P[:, i], P[0, i]]) for i in range(P.shape[1])])
    return q, Q, L


def fix_junctions(Lft, Rgt, win=31, tol=1.5):
    """Where the other layouts' roads branch off, one AC edge follows the side road (gp: the left edge at
    s ~ 3,300 m and ~ 3,970 m), and the midpoint swings into it.  A row whose width exceeds the rolling median
    (31 rows, ~50 m) by more than tol gets that edge rebuilt from the other edge at the median width, along
    the same cross direction as its neighbours.  Returns (fixed edge, rows fixed)."""
    from scipy.ndimage import median_filter
    W = np.linalg.norm(Lft[:, [0, 2]] - Rgt[:, [0, 2]], axis=1)
    med = median_filter(W, size=win, mode="wrap")
    bad = W > med + tol
    # the cross direction R->L, smoothed over good rows only
    v = (Lft - Rgt)[:, [0, 2]] / W[:, None]
    good = np.where(~bad)[0]
    vs = np.column_stack([np.interp(np.arange(len(W)), good, v[good, k], period=len(W)) for k in (0, 1)])
    vs /= np.linalg.norm(vs, axis=1)[:, None]
    out = Lft.copy()
    out[bad, 0] = Rgt[bad, 0] + vs[bad, 0] * med[bad]
    out[bad, 2] = Rgt[bad, 2] + vs[bad, 1] * med[bad]
    out[bad, 1] = Rgt[bad, 1]
    return out, int(bad.sum())


class Frame:
    """Projection onto the closed centreline: s and signed lateral d (left positive)."""

    def __init__(self, C):
        self.C = C
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C[:, :2], axis=0), axis=1))]
        t = np.gradient(C[:, :2], axis=0)
        self.t = t / np.linalg.norm(t, axis=1)[:, None]
        self.n = np.column_stack([-self.t[:, 1], self.t[:, 0]])
        self.kd = cKDTree(C[:, :2])

    def project(self, xy):
        xy = np.atleast_2d(xy)[:, :2]
        _, i = self.kd.query(xy)
        v = xy - self.C[i, :2]
        along = (v * self.t[i]).sum(1)
        return self.s[i] + along, (v * self.n[i]).sum(1)


# Chang's physics keys -> the names this script (Aragón's) uses: ROAD = asphalt, PITLANE = pit lane
KEYMAP = {"ROAD": "ASPH", "PITLANE": "PITS"}


def physics(root: Path):
    # Chang: physics meshes are in physical.kn5 AND chang.kn5 (13 ROAD, 12 CURB, CONCRETEON/OFF, DRAIN, CARPET, WALL:
    # the strip between the pit lane's fast lane and its working lane, among others).  Both are read.
    out = {}
    import re
    nodes = []
    for f in ("physical.kn5", "chang.kn5"):
        k = kn5.read(str(root / f), load_textures=False)
        nodes += [(n, m) for n, m in k.world_meshes() if re.match(r"^\d+[A-Z]+", n.name)]
    for node, m in nodes:
        mm = re.match(r"^\d*([A-Z]+)", node.name)
        if not mm or node.verts is None:
            continue
        # raw positions, as KMT's importer reads them (the root nodes' matrices are identity)
        v = np.asarray(node.verts["pos"], float)
        tri = to_local(v)[np.asarray(node.indices).reshape(-1, 3)]
        out.setdefault(KEYMAP.get(mm.group(1), mm.group(1)), []).append(tri)
    return {c: np.concatenate(t) for c, t in out.items()}


def asphalt_widths(fr: Frame, tris, L, bin_m=1.0, max_d=20.0):
    """Per 1 m of s: where a lateral line from the centre leaves the asphalt (ASPH) on each side.

    The asphalt triangles are merged into one polygon; each station's lateral segment is cut by it and the piece
    containing the centre point is kept (separate asphalt, e.g. the pit lane, isn't counted)."""
    import shapely
    from shapely.ops import unary_union
    poly = unary_union(shapely.polygons(tris[:, :, :2])).buffer(0.02).buffer(-0.02)
    shapely.prepare(poly)
    sg = np.arange(0, L, bin_m)
    i = np.minimum(np.searchsorted(fr.s, sg), len(fr.s) - 1)
    c, n = fr.C[i, :2], fr.n[i]
    left, right = np.full(len(sg), np.nan), np.full(len(sg), np.nan)
    lines = shapely.linestrings(np.stack([c - n * max_d, c + n * max_d], axis=1))
    cuts = shapely.intersection(lines, poly)
    for k, g in enumerate(cuts):
        if g.is_empty:
            continue
        parts = getattr(g, "geoms", [g])
        cen = shapely.points(c[k])
        for part in parts:
            if part.geom_type == "LineString" and part.distance(cen) < 0.05:
                xy = np.asarray(part.coords)
                d = (xy - c[k]) @ n[k]
                left[k], right[k] = d.max(), -d.min()
                break
    return sg, left, right


def asphalt_centre(guide, tris, step=1.0, med_m=81.0, sigma_m=2.0, passes=2):
    """Centreline from the asphalt itself: lateral cuts through the ASPH polygon around a guide line (the AI
    line), each side's reach median-filtered over med_m (junction mouths and other layouts' roads are not
    track), the middle taken, and the whole repeated from the new line.  Returns (s, C (n,3), hl, hr)."""
    import shapely
    from scipy.ndimage import gaussian_filter1d, median_filter
    from shapely.ops import unary_union
    poly = unary_union(shapely.polygons(tris[:, :, :2])).buffer(0.05).buffer(-0.05)
    shapely.prepare(poly)
    zkd = cKDTree(tris.reshape(-1, 3)[:, :2])
    zv = tris.reshape(-1, 3)[:, 2]
    _, G, _ = resample_closed(guide, step)
    for _ in range(passes):
        P = G[:, :2]
        t = np.roll(P, -3, 0) - np.roll(P, 3, 0)
        t = gaussian_filter1d(t, 5, axis=0, mode="wrap")
        t /= np.linalg.norm(t, axis=1)[:, None]
        n = np.column_stack([-t[:, 1], t[:, 0]])
        cuts = shapely.intersection(shapely.linestrings(np.stack([P - n * 25, P + n * 25], 1)), poly)
        hl, hr = np.full(len(P), np.nan), np.full(len(P), np.nan)
        for k, g in enumerate(cuts):
            best = None
            for part in getattr(g, "geoms", [g]):
                if part.is_empty or part.geom_type != "LineString":
                    continue
                dist = part.distance(shapely.points(P[k]))
                if best is None or dist < best[0]:
                    best = (dist, part)
            if best is not None and best[0] < 3.0:
                d = (np.asarray(best[1].coords) - P[k]) @ n[k]
                hl[k], hr[k] = d.max(), -d.min()
        ok = ~np.isnan(hl)
        idx = np.arange(len(P))
        hl = np.interp(idx, idx[ok], hl[ok], period=len(P))
        hr = np.interp(idx, idx[ok], hr[ok], period=len(P))
        # junction bulges: a side more than 1 m wider than its median over med_m is cut back to that median;
        # everywhere else the measured reach stands (a plain median over med_m would cut every corner)
        win = int(med_m / step) | 1
        hl = np.where(hl > median_filter(hl, win, mode="wrap") + 1.0, median_filter(hl, win, mode="wrap"), hl)
        hr = np.where(hr > median_filter(hr, win, mode="wrap") + 1.0, median_filter(hr, win, mode="wrap"), hr)
        hl, hr = median_filter(hl, 9, mode="wrap"), median_filter(hr, 9, mode="wrap")
        off = gaussian_filter1d((hl - hr) / 2, sigma_m / step, mode="wrap")
        Cxy = P + n * off[:, None]
        z = zv[zkd.query(Cxy)[1]]
        z = gaussian_filter1d(z, 2.0 / step, mode="wrap")
        _, G, _ = resample_closed(np.column_stack([Cxy, z]), step)
    q, C, L = resample_closed(G, step)
    return q, C, L, ok.mean()


def pit_widths(pit, C, hl, hr, sg, surf):
    """Half-widths of the pit lane either side of Fenryr's pit AI line, which is the line cars drive (the fast
    lane by the pit wall), not the lane's centre.  Taken as a 12 m lane's centre it reached 0.7 m into the
    track on the pit straight and trackgen built no pit wall there (A1 H16: boards 32.7 m from any wall).

      track side   40% of the gap from the line to the track's asphalt edge, 1.2-3.0 m (pit straight: the line
                   runs ~5.3 m from the edge -> ~2.1 m); trackgen's wall stands 0.8 m beyond, grass after it
      away side    the paved reach (physics ASPH + PITS) from the line, 3-14 m (13 m along the garages)
    AC's physics mesh has no pit-wall surface there (its walls are invisible collision), so the face is set by
    rule, not measured."""
    import shapely
    from shapely.ops import unary_union
    from scipy.ndimage import median_filter
    P = pit[:, :2]
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    n = np.column_stack([-t[:, 1], t[:, 0]])
    tree = cKDTree(C[:, :2])
    _, j = tree.query(P)
    to_track = ((C[j, :2] - P) * n).sum(1)
    side = np.sign(np.median(to_track))                         # +1: the track is on the lane's left
    d_c = np.abs(to_track)
    # the track's asphalt half-width on the side the lane lies (C and the width bins are both 1 m steps)
    tc = np.gradient(C[:, :2], axis=0)
    tc /= np.linalg.norm(tc, axis=1)[:, None]
    nc = np.column_stack([-tc[:, 1], tc[:, 0]])
    lane_left_of_track = ((P - C[j, :2]) * nc[j]).sum(1) > 0
    idx = np.minimum(j, len(hl) - 1)
    edge = np.where(lane_left_of_track, hl[idx], hr[idx])
    edge = np.where(np.isnan(edge), 7.0, edge)
    gap = np.clip(d_c - edge, 0.0, None)
    inner = np.clip(0.4 * gap, 1.2, 3.0)
    paved = unary_union(shapely.polygons(np.concatenate([surf["ASPH"], surf["PITS"], surf["CONCRETEON"]])[:, :, :2]).tolist()).buffer(0.05)
    # Chang: a 1.3 m CONCRETEON strip (valid track) parts the fast lane, where the AI line runs, from the working lane
    away = np.full(len(P), 3.0)
    for k in range(len(P)):
        ln = shapely.LineString([P[k], P[k] - n[k] * side * 30])
        g = ln.intersection(paved)
        for part in getattr(g, "geoms", [g]):
            if not part.is_empty and part.distance(shapely.points(P[k])) < 0.5:
                away[k] = part.length
    away = np.clip(median_filter(away, 15, mode="nearest"), 3.0, 14.0)
    left, right = (inner, away) if side > 0 else (away, inner)
    rep = dict(track_side="left" if side > 0 else "right", gap_median=round(float(np.median(gap)), 2),
               inner_median=round(float(np.median(inner)), 2), away_median=round(float(np.median(away)), 2))
    print("pit widths", rep)
    return left, right, rep


def main(argv) -> int:
    root, out = Path(argv[1]), Path(argv[2])
    lay = root / "circuit_gp"
    out.mkdir(parents=True, exist_ok=True)
    Lft, Rgt = edges_by_fraction(lay / "data/old_side_l.csv", lay / "data/old_side_r.csv")
    Lft, n_fixed = fix_junctions(Lft, Rgt)
    surf = physics(root)
    guide = to_local(ai_points(lay / "ai/fast_lane.ai"))
    mk = json.loads(json.dumps(ac_markers.markers(root / "layout_gp.kn5")))
    fin = to_local((np.array(mk["AC_TIME_0_L"]["pos"]) + np.array(mk["AC_TIME_0_R"]["pos"])) / 2)
    i0 = int(np.argmin(np.linalg.norm(guide[:, :2] - fin[:2], axis=1)))
    guide = np.roll(guide, -i0, axis=0)                  # start the lap at the finish line
    q, C, L, cut_ok = asphalt_centre(guide, surf["ASPH"])
    # the edge-file midline, for comparison only
    _, _, L_edges = resample_closed(to_local((Lft + Rgt) / 2), 1.0)
    with (out / "centerline.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["s_m", "x", "y", "z"])
        for s, p in zip(q, C):
            w.writerow([f"{s:.3f}", f"{p[0]:.3f}", f"{p[1]:.3f}", f"{p[2]:.3f}"])
    fr = Frame(C)
    with (out / "edges_ac.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["left_x", "left_y", "right_x", "right_y"])
        for a, b in zip(to_local(Lft), to_local(Rgt)):
            w.writerow([f"{a[0]:.3f}", f"{a[1]:.3f}", f"{b[0]:.3f}", f"{b[1]:.3f}"])
    # which AC edge is on the driver's left?  (left = +d in our frame)
    _, dl = fr.project(to_local(Lft)[:, :2])
    ac_left_is_left = bool(np.median(dl) > 0)

    sg, hl, hr = asphalt_widths(fr, surf["ASPH"], L)
    ok = ~(np.isnan(hl) | np.isnan(hr))
    with (out / "width_asph.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["x", "y", "half_left_m", "half_right_m"])      # projected by trackgen: frame-independent
        idx = np.minimum(np.searchsorted(fr.s, sg), len(fr.s) - 1)
        for i, a, b in zip(idx[ok], hl[ok], hr[ok]):
            w.writerow([f"{fr.C[i, 0]:.3f}", f"{fr.C[i, 1]:.3f}", f"{a:.3f}", f"{b:.3f}"])

    pit = to_local(ai_points(lay / "ai/pit_lane.ai"))
    hl_p, hr_p, pit_rep = pit_widths(pit, C, hl, hr, sg, surf)
    with (out / "pit_lane.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["x", "y", "z", "half_left_m", "half_right_m"])
        for p, a, b in zip(pit, hl_p, hr_p):
            w.writerow([f"{p[0]:.3f}", f"{p[1]:.3f}", f"{p[2]:.3f}", f"{a:.2f}", f"{b:.2f}"])

    def loc(name):
        p = to_local(mk[name]["pos"])
        s, d = fr.project(p[:2])
        fw = to_local(mk[name]["fwd"])
        return dict(xyz=[round(float(v), 3) for v in p], s_m=round(float(s[0]) % L, 2), d_m=round(float(d[0]), 2),
                    heading_deg=round(math.degrees(math.atan2(fw[1], fw[0])), 1))
    markers = {
        "finish_line": loc("AC_TIME_0_L") | {"center": [round(float(v), 3) for v in fin]},
        "sector_lines": [],
        "grid": [loc(f"AC_START_{i}") for i in range(44) if f"AC_START_{i}" in mk],
        "pit_boxes": [loc(f"AC_PIT_{i}") for i in range(44) if f"AC_PIT_{i}" in mk],
    }
    for i in (1, 2):
        c = to_local((np.array(mk[f"AC_TIME_{i}_L"]["pos"]) + np.array(mk[f"AC_TIME_{i}_R"]["pos"])) / 2)
        s, _ = fr.project(c[:2])
        markers["sector_lines"].append(dict(ac_gate=i, center=[round(float(v), 3) for v in c], s_m=round(float(s[0]) % L, 2)))
    markers["sector_lines"].sort(key=lambda m: m["s_m"])
    fs, _ = fr.project(fin[:2])
    markers["finish_line"]["s_m"] = round(float(fs[0]) % L, 2)
    (out / "markers.json").write_text(json.dumps(markers, indent=1))
    np.savez_compressed(out / "surfaces.npz", **{k: v.astype(np.float32) for k, v in surf.items()})

    W = hl[ok] + hr[ok]
    rep = dict(centre_source="asphalt (physics ASPH), AI-line guide", asphalt_cut_hit=round(float(cut_ok), 4),
               edge_midline_length_m=round(L_edges, 1), edge_rows_fixed=n_fixed, centre_length_m=round(L, 1), official_m=4554, delta_pct=round(100 * (L - 4554) / 4554, 2),
               ac_left_edge_is_driver_left=ac_left_is_left,
               asphalt_width_m=dict(p5=round(float(np.percentile(W, 5)), 2), median=round(float(np.median(W)), 2),
                                    p95=round(float(np.percentile(W, 95)), 2), bins=int(ok.sum()), of=len(sg)),
               asphalt_offset_median_m=round(float(np.median((hl[ok] - hr[ok]) / 2)), 2),
               surfaces_tris={k: int(len(v)) for k, v in surf.items()},
               finish_s_m=markers["finish_line"]["s_m"], sectors_s_m=[m["s_m"] for m in markers["sector_lines"]],
               pole_s_m=markers["grid"][0]["s_m"], grid_slots=len(markers["grid"]), pit_boxes=len(markers["pit_boxes"]),
               pit_lane_points=len(pit))
    (out / "prepare_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
