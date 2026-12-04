"""Assetto Corsa layout -> KMT-style traced inputs (centreline, widths, corners, start line, pit lane).

    python -I ac_to_traced.py <chang folder> circuit_gp <out dir>

Sources inside the AC track (Mitja Bonca's chang v0.82, private use; adapted from Dubai-Autodrome tools/dubai/ac_to_traced.py):
  <layout>/data/side_l.csv, side_r.csv   track edges, columns x, y, -z, lap fraction (z negated against
                                         the kn5/.ai frame: checked against the AI line and timing line)
  <layout>/ai/fast_lane.ai, pit_lane.ai  AI racing line and pit line
  acobjects*.kn5 AC_TIME_0_L/R           the timing line; grid.kn5 AC_START_n, AC_PIT_n

Output frame ("ac"): x = AC x, y = -AC z (so x, y is a right-handed map frame seen from above), z = AC y.
The AC frame's true north is not known from the files; see docs/SOURCE_REVIEW.md.
s = 0 is the timing line (EA's convention for every pace record), increasing in race direction.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Dubai-Autodrome" / "tools" / "dubai"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "kuwait-f1-mod" / "tools" / "acformats"))
import acai  # noqa: E402
from acformats import kn5  # noqa: E402

ACOBJ = {"circuit_gp": "layout_gp.kn5"}


def dummies(path):
    k = kn5.read(path, load_textures=False, load_mesh=False)
    out, stack = {}, [(k.root, np.eye(4))]
    while stack:
        n, m = stack.pop()
        if n.cls == 1 and n.matrix is not None:
            m = n.matrix @ m
        if n.name.startswith("AC_"):
            out[n.name] = m[3, :3].copy()
        stack.extend((c, m) for c in n.children)
    return out


def to_map(p):  # AC (x, y, z) -> map (x, -z, y)
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


def closed_resample(P, step):
    Q = np.vstack([P, P[:1]])
    seg = np.linalg.norm(np.diff(Q[:, :2], axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    L = s[-1]
    t = np.arange(0, L - 1e-6, step)
    return np.stack([np.interp(t, s, Q[:, i]) for i in range(Q.shape[1])], 1), L


def main(root, layout, out):
    root, out = Path(root), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    d = root / layout / "data"
    Ls = np.loadtxt(d / "old_side_l.csv", delimiter=","); Rs = np.loadtxt(d / "old_side_r.csv", delimiter=",")
    # match the two edges by lap fraction on a common grid
    f = np.linspace(0, 1, 20000, endpoint=False)
    def at(E):
        fr = E[:, 3]
        o = np.argsort(fr); fr = fr[o]; E = E[o]
        frx = np.concatenate([fr - 1, fr, fr + 1]); Ex = np.vstack([E, E, E])
        P = np.stack([np.interp(f, frx, Ex[:, i]) for i in range(3)], 1)
        P[:, 2] *= -1          # side_l/side_r.csv store z with the opposite sign to the kn5 and .ai files
        return to_map(P)
    left, right = at(Ls), at(Rs)
    centre = 0.5 * (left + right)
    width = np.linalg.norm((left - right)[:, :2], axis=1)
    C, L = closed_resample(np.column_stack([centre, width, left[:, :2], right[:, :2]]), 1.0)
    # timing line
    dm = dummies(root / ACOBJ[layout])
    tl, tr = to_map(dm["AC_TIME_0_L"]), to_map(dm["AC_TIME_0_R"])
    # direction: AI line order
    ai = acai.read(root / layout / "ai" / "fast_lane.ai")
    aip = to_map(ai.pos)
    # orient C like the AI line
    i0 = np.argmin(np.linalg.norm(C[:, :2] - aip[0, :2], axis=1)); i1 = np.argmin(np.linalg.norm(C[:, :2] - aip[40, :2], axis=1))
    if ((i1 - i0) % len(C)) > len(C) / 2:
        C = C[::-1].copy(); C[:, [4, 5, 6, 7]] = C[:, [6, 7, 4, 5]]
    # start at the timing line: the centre point closest to the segment tl-tr
    a, b = tl[:2], tr[:2]
    ab = b - a
    tt = np.clip(((C[:, :2] - a) @ ab) / (ab @ ab), 0, 1)
    dist = np.linalg.norm(C[:, :2] - (a + tt[:, None] * ab), axis=1)
    k = int(np.argmin(dist))
    C = np.roll(C, -k, axis=0)
    C, L = closed_resample(C, 1.0)
    xy = C[:, :2]
    tang = np.roll(xy, -1, 0) - np.roll(xy, 1, 0)
    head = np.degrees(np.arctan2(tang[:, 1], tang[:, 0]))
    hd = np.unwrap(np.radians(head))
    curv = np.gradient(hd) / 1.0
    area = 0.5 * np.sum(xy[:, 0] * np.roll(xy[:, 1], -1) - np.roll(xy[:, 0], -1) * xy[:, 1])
    direction = "anticlockwise" if area > 0 else "clockwise"
    s = np.arange(len(C)) * 1.0
    hdr = "s_m,x,y,z,heading_deg,curvature_1pm,width_m,left_x,left_y,right_x,right_y"
    np.savetxt(out / f"{layout}_centerline_1m.csv", np.column_stack([s, C[:, :3], head, curv, C[:, 3:8]]),
               delimiter=",", header=hdr, comments="", fmt="%.4f")
    # corners: smoothed curvature peaks
    from scipy.ndimage import gaussian_filter1d
    ks = gaussian_filter1d(curv, 12, mode="wrap")
    corners = []
    thr = 1 / 250.0
    on = np.abs(ks) > thr
    # contiguous runs on a closed loop
    idx = np.where(on)[0]
    runs = []
    if len(idx):
        start = idx[0]; prev = idx[0]
        for i in idx[1:]:
            if i != prev + 1 or np.sign(ks[i]) != np.sign(ks[prev]):
                runs.append((start, prev)); start = i
            prev = i
        runs.append((start, prev))
    for a0, b0 in runs:
        seg = slice(a0, b0 + 1)
        turn = float(np.degrees(np.sum(curv[seg])))
        if abs(turn) < 20:
            continue
        ap = a0 + int(np.argmax(np.abs(ks[seg])))
        corners.append(dict(s_m=float(s[ap]), s_from=float(s[a0]), s_to=float(s[b0]),
                            direction="left" if turn > 0 else "right", heading_change_deg=round(turn, 1),
                            radius_m=round(1 / max(abs(ks[ap]), 1e-6), 1), x=round(float(xy[ap, 0]), 2),
                            y=round(float(xy[ap, 1]), 2)))
    # pit lane and grid
    pit = acai.read(root / layout / "ai" / "pit_lane.ai")
    pitp = to_map(pit.pos)
    np.savetxt(out / f"{layout}_pitline_ai.csv", pitp, delimiter=",", header="x,y,z", comments="", fmt="%.4f")
    np.savetxt(out / f"{layout}_fastlane_ai.csv",
               np.column_stack([aip, ai.extra.get("speed", np.zeros(len(aip))) * 3.6]),
               delimiter=",", header="x,y,z,ac_speed_kph", comments="", fmt="%.4f")
    grid = dummies(root / "layout_gp.kn5")
    starts = sorted((int(n.split("_")[-1]), to_map(p)) for n, p in grid.items() if n.startswith("AC_START_"))
    boxes = sorted((int(n.split("_")[-1]), to_map(p)) for n, p in grid.items() if n.startswith("AC_PIT_"))
    meta = dict(layout=layout, frame="ac map frame: x = AC x, y = -AC z, z = AC y (true north unknown)",
                centreline_length_m=round(L, 1), ai_line_length_m=round(ai.length, 1), direction=direction,
                width_m=dict(zip(["p1", "p10", "p50", "p90", "p99"], np.percentile(C[:, 3], [1, 10, 50, 90, 99]).round(2).tolist())),
                z_m=dict(min=round(float(C[:, 2].min()), 2), max=round(float(C[:, 2].max()), 2)),
                timing_line=dict(left=tl.round(3).tolist(), right=tr.round(3).tolist()),
                timing_line_offset_from_centre_point_m=round(float(dist[k]), 3),
                grid_slots=len(starts), pit_boxes=len(boxes), pit_line_length_m=round(pit.length, 1),
                corners_detected=len(corners), corners=corners)
    (out / f"{layout}_meta.json").write_text(json.dumps(meta, indent=1))
    (out / f"{layout}_grid.json").write_text(json.dumps(
        dict(start=[[i, *p.round(3).tolist()] for i, p in starts], pit=[[i, *p.round(3).tolist()] for i, p in boxes]), indent=0))
    return meta, C, aip, pitp, starts, boxes, corners, tl, tr


if __name__ == "__main__":
    meta, *_ = main(*sys.argv[1:4])
    print(json.dumps({k: v for k, v in meta.items() if k != "corners"}, indent=1))
    for i, c in enumerate(meta["corners"], 1):
        print(i, c)
