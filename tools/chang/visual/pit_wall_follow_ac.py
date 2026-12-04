"""Fenryr's pit wall for trackgen's `pit.wall_follow_csv` (0.24): where his wall's lane face runs.

    python tools/chang/visual/pit_wall_follow_ac.py <chang dir> <pit_lane.csv (trackgen's input or gamedata)> <out.csv>

Our pit wall stood 2.3 m from his (trackgen's own line); the terrain's road keep-out then dropped his wall
(concwall 504 of 638 triangles), its fence (pitfence 976 of 1,012) and the steel on it (galvanized 11,812):
the pit straight had our plain wall and none of his.  KMT met the same (H13) and gave trackgen the imported
wall's face (tools/trackgen/kuwait/pit_wall_follow.py, which reads a finished terrain build).  His wall is in
the game frame in his kn5 already (identity alignment), so this reads `concwall` directly and reuses KMT's
binning: per 2 m of pit lane, the face nearest the lane from 0.3 m below to 1.5 m above the line, on the wall side
(left of the pit lane's travel at Aragón, +1), 2-8 m out.  The wall is 2.0 m thick (lane face 2.8-3.7 m,
track face 4.8-5.7 m out): aragon.yaml sets the pit wall's thickness to match, so the collision's track face
is his too.
"""
import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[3] / "vendor/kuwait-f1-mod/tools/trackgen/kuwait"))
import pit_wall_follow as PF  # noqa: E402

PF.SEARCH_M = (2.0, 8.0)
PF.MIN_H_M, PF.MAX_H_M = -0.3, 1.5     # trackgen's input pit line is ~0.45 m above the lane trackgen lays: a window
                                       # wide enough that both give the same face (2.77-4.10 m)
SIDE = 1.0
MATERIALS = {"concwall"}


def main(argv):
    from acformats import kn5
    fn, pit_csv, out = Path(argv[1]), Path(argv[2]), Path(argv[3])
    k = kn5.read(str(fn / "aragon.kn5"), load_textures=False)
    V = np.concatenate([n.verts["pos"].astype(float) for n, _ in k.world_meshes()
                        if n.verts is not None and k.materials[n.material].name in MATERIALS])
    rows = list(csv.DictReader(open(pit_csv)))
    if "s_pit_m" not in rows[0]:                     # trackgen's input (x, y, z, ...): distance along it, as trackgen's
        P = np.array([[float(r["x"]), float(r["y"])] for r in rows])      # 2 m resample from the same first point
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        for r, v in zip(rows, s):
            r["s_pit_m"] = v
    sb, face = PF.profile(V, rows, SIDE)
    rr = PF.runs(sb, face)
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["s_pit_m", "face_m", "run"])
        for i, (s, f) in enumerate(rr):
            for x, y in zip(s, f):
                w.writerow([f"{x:.2f}", f"{y:.3f}", i])
    for i, (s, f) in enumerate(rr):
        print(f"run {i}: pit s {s[0]:.0f}-{s[-1]:.0f}, face {f.min():.2f}-{f.max():.2f} m")
    return 0 if rr else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
