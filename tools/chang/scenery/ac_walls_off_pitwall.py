"""Mitja Bonca's wall faces that double trackgen's pit wall leave his wall set (Chang B2, lesson 28).

    $PY tools/chang/scenery/ac_walls_off_pitwall.py <ac walls OBJ (acexport)> <trackgen collision OBJ> <out OBJ> [near_m]

His pit wall (physical.kn5 01WALL03) runs 0.3-1.5 m (median 1.05 m) from trackgen's COL_PitWall along 450 m.  hybrid_walls
keeps trackgen's pit wall whatever stands near it, so both went into the collision: two walls with a 1 m slot between.
Trackgen's is the one EA's garages, crew perches and pit-wall pieces are laid against (pit_wall_csv.py, wallextent: B1
passed on it), and his pit wall's model is not imported; so every one of his triangles whose centre is within NEAR_M of
trackgen's pit wall (plan view) is dropped.  Nothing else changes.
"""
import json
import sys

import numpy as np
from scipy.spatial import cKDTree

NEAR_M = 3.0


def read(path):
    V, objs, cur = [], {}, None
    for line in open(path):
        if line.startswith("v "):
            V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("o "):
            cur = line.split(None, 1)[1].strip()
            objs.setdefault(cur, [])
        elif line.startswith("f "):
            ids = [int(x.split("/")[0]) - 1 for x in line.split()[1:]]
            for k in range(1, len(ids) - 1):
                objs[cur].append((ids[0], ids[k], ids[k + 1]))
    V = np.array(V)
    return {o: V[np.array(f, int).reshape(-1, 3)] for o, f in objs.items() if f}


def main(ac, tg, out, near=NEAR_M):
    near = float(near)
    A, G = read(ac), read(tg)
    pw = G["COL_PitWall"].reshape(-1, 3)[:, [0, 2]]
    # dense samples along the pit wall's triangles (their corners can be metres apart)
    T = G["COL_PitWall"]
    w = np.array([[a, b, 1 - a - b] for a in np.linspace(0, 1, 6) for b in np.linspace(0, 1, 6) if a + b <= 1])
    pw = np.einsum("sk,tkd->tsd", w, T).reshape(-1, 3)[:, [0, 2]]
    kd = cKDTree(pw)
    rep, base = {"near_m": near}, 1
    with open(out, "w") as fh:
        for o, T in A.items():
            d, _ = kd.query(T.mean(1)[:, [0, 2]])
            keep = T[d > near]
            rep[o] = {"triangles": int(len(T)), "dropped_by_pit_wall": int((d <= near).sum())}
            if not len(keep):
                continue
            fh.write(f"o {o}\nusemtl {o}\n")
            for v in keep.reshape(-1, 3):
                fh.write(f"v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n")
            for k in range(len(keep)):
                fh.write(f"f {base + 3 * k} {base + 3 * k + 1} {base + 3 * k + 2}\n")
            base += 3 * len(keep)
    print(json.dumps(rep))


if __name__ == "__main__":
    main(*sys.argv[1:])
