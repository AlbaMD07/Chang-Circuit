"""Swap a rebuilt terrain's geometry into a finished package (lesson 35: the flicker fix without the 70-minute chain).

    python terrain_swap.py <package dir> <buriram_terrain.erp (rebuilt)> <out package dir>

The chain copies the terrain stage's geometry into the package byte for byte (B2: the render TerrainRes, its index
buffer and its 15 vertex buffers, and the outer terrain's, all identical to work/a1/terrain's); later stages change only
its materials (colourfix and others) and textures. So a terrain rebuilt with only its vertices moved goes in by
replacing exactly those resources by name. Refused unless the rebuilt terrain has the same resources of those kinds and
the same material list in the same order (the draw ranges point at materials by index), so nothing else can change."""
import json
import shutil
import sys
from pathlib import Path

from egoformats.erp import Erp, Resource
from egoformats.track import CODE

GEOMETRY = ("TerrainRes", "GfxBufferRes", "GfxMatBindRes")


def main(pkg, terrain, out):
    pkg, out = Path(pkg), Path(out)
    e = Erp.read(pkg / f"{CODE}.erp")
    t = Erp.read(terrain)
    new = {r.name: r for r in t.resources if r.type in GEOMETRY and "/terrain/idf/" in r.name}
    idx = {r.name: i for i, r in enumerate(e.resources)}
    old = {n for n, i in idx.items() if e.resources[i].type in GEOMETRY and "/terrain/idf/" in n}
    if set(new) != old:
        raise SystemExit(f"terrain resources differ: only rebuilt {sorted(set(new) - old)[:5]}, only package {sorted(old - set(new))[:5]}")
    from egoformats.terrain import TerrainRes
    rep = {"replaced": 0, "unchanged": 0}
    for n, r in new.items():
        i = idx[n]
        a = b"".join(f.data() for f in e.resources[i].fragments)
        b = b"".join(f.data() for f in r.fragments)
        if a == b:
            rep["unchanged"] += 1
            continue
        if r.type == "TerrainRes":
            ma = TerrainRes.parse(e.resources[i].fragments[0].data()).materials
            mb = TerrainRes.parse(r.fragments[0].data()).materials
            if list(ma) != list(mb):
                raise SystemExit(f"{n}: material list differs")
        e.resources[i] = Resource.like(n, e.resources[i], [f.data() for f in r.fragments])
        rep["replaced"] += 1
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(pkg, out, ignore=shutil.ignore_patterns("*.erp"))
    e.write(out / f"{CODE}.erp")
    print(json.dumps(rep))


if __name__ == "__main__":
    main(*sys.argv[1:])
