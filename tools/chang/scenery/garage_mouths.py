"""A doorway in the collision wall across every EA garage's mouth (0.53), in place on the hybrid collision OBJ.

    python tools/chang/scenery/garage_mouths.py <hybrid collision OBJ> <garage_boxes.json>

The user (25 Nov): back in the garage in practice, "front wing damage", a minute's wait.  hybrid_walls.py's flood from
the track stops at Fenryr's building front, and its ribbon wall (2.2 m tall) runs straight across every EA garage's
mouth, 2.7 m behind the box (his building is cut from what is drawn there, SC_CUT; its front stayed in the collision).
The game drives the car box (0, 0) -> drive-in point (0, -3.3) -> its spot (+-3.8, -7.3), all in the box's frame, so
the car met the wall at z -2.7.

Here every wall face (COL_Wall, COL_PitWall) that crosses a garage's footprint (its box frame: x and z within the
box's own extents from garage_boxes.json, the box EA's garage stands in and his drawn building is cut from) is clipped
against the footprint: the parts outside it stay (his front between and beyond the garages, his back walls), the part
inside goes.  The kept parts are appended as new faces (same object and material); vertices stay, so every other face
keeps its indices.

Chang B2 (lesson 33): Aragón's 5 m doorway (DOOR_HALF_M, DOOR_Z_M: kept as the fallback for a box without extents)
was too narrow for EA's garage, which parks two cars side by side (spots at x +-3.8): KMT's pit_system found all 22
garages' working paths blocked by his front at z -3.5, x 2.6-7 m, and eabarriers had stood 37 concrete blocks on it in
front of the garages.  A wall inside the footprint is invisible (his building is cut from what is drawn there).
"""
import json
import sys
from pathlib import Path

import numpy as np

DOOR_HALF_M = 2.5                   # 5 m doorway for a 2 m car (the drive-in point is within 0.35 m of the centre line)
DOOR_Z_M = (-4.5, -1.0)             # his front stands at z -2.5 .. -3.0 in every box's frame
WALL_OBJECTS = {"COL_Wall", "COL_PitWall"}
TOL_M = 0.01                        # a face must reach 1 cm into a footprint: the pieces clipped on its edge do not


def area(poly):
    p = np.asarray(poly, float)
    return 0.5 * float(np.linalg.norm(sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(p) - 1))))


def clip(poly, ax, o, sign, at):
    """Sutherland-Hodgman: the part of poly (n, 3) with sign * (x_local - at) >= 0, x_local = (p_xz - o) . ax."""
    out = []
    f = [sign * ((p[[0, 2]] - o) @ ax - at) for p in poly]
    for i in range(len(poly)):
        a, b, fa, fb = poly[i], poly[(i + 1) % len(poly)], f[i], f[(i + 1) % len(poly)]
        if fa >= 0:
            out.append(a)
        if (fa >= 0) != (fb >= 0):
            out.append(a + (b - a) * (fa / (fa - fb)))
    return out


def main(argv):
    path, boxes = Path(argv[1]), json.load(open(argv[2]))
    doors = []
    for b in boxes:
        F = np.array(b["frame"], float).reshape(4, 4)
        xs = tuple(b.get("x", (-DOOR_HALF_M, DOOR_HALF_M)))
        zs = tuple(b.get("z", DOOR_Z_M))
        doors.append((F[3, [0, 2]], F[0, [0, 2]] / np.linalg.norm(F[0, [0, 2]]), F[2, [0, 2]] / np.linalg.norm(F[2, [0, 2]]),
                      xs, zs))
    lines = path.read_text().splitlines(keepends=True)
    V = np.array([[float(t) for t in ln.split()[1:4]] for ln in lines if ln.startswith("v ")])
    out, cur, mat = [], None, None
    added = {}                                           # (object, material) -> list of polygons kept
    per, cut = {}, 0
    for ln in lines:
        if ln.startswith("o "):
            cur = ln[2:].strip()
        elif ln.startswith("usemtl "):
            mat = ln[7:].strip()
        elif ln.startswith("f ") and cur in WALL_OBJECTS:
            idx = [int(t.split("/")[0]) - 1 for t in ln.split()[1:]]
            P = V[idx]
            hit = None
            for g, (o, ax, az, xs, zs) in enumerate(doors):
                x = (P[:, [0, 2]] - o) @ ax
                z = (P[:, [0, 2]] - o) @ az
                if x.min() < xs[1] - TOL_M and x.max() > xs[0] + TOL_M and z.max() > zs[0] + TOL_M and z.min() < zs[1] - TOL_M:
                    hit = g
                    break
            if hit is not None:
                o, ax, az, xs, zs = doors[hit]
                mid = clip(clip(list(P), ax, o, 1.0, xs[0]), ax, o, -1.0, xs[1])     # the band across the garage
                pieces = [clip(list(P), ax, o, -1.0, xs[0]), clip(list(P), ax, o, 1.0, xs[1])]
                if len(mid) >= 3:
                    pieces += [clip(mid, az, o, -1.0, zs[0]), clip(mid, az, o, 1.0, zs[1])]
                added.setdefault((cur, mat), []).extend(p for p in pieces if len(p) >= 3 and area(p) > 1e-4)
                per[hit + 1] = per.get(hit + 1, 0) + 1
                cut += 1
                continue
        out.append(ln)
    n = len(V)
    tail = []
    for (obj, m), polys in added.items():
        tail.append(f"o {obj}\n")
        if m:
            tail.append(f"usemtl {m}\n")
        for poly in polys:
            for p in poly:
                tail.append(f"v {p[0]:.5f} {p[1]:.5f} {p[2]:.5f}\n")
            k = list(range(n + 1, n + 1 + len(poly)))
            for i in range(1, len(poly) - 1):
                tail.append(f"f {k[0]} {k[i]} {k[i + 1]}\n")
            n += len(poly)
    path.write_text("".join(out + tail))
    print(json.dumps({"wall_faces_cut": cut, "per_garage": per, "cleared": "each garage box's footprint (x, z)"}))
    return cut


if __name__ == "__main__":
    # a face clipped by one box keeps the parts outside it, which may lie in the next box (the boxes touch: pitch
    # 14.8-15.1 m, width 14.8): passes until nothing is cut
    for _ in range(6):
        if main(sys.argv) == 0:
            break
    else:
        raise SystemExit("faces still cut after 6 passes")
