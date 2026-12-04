"""Drop every dressing tree a car can drive into (Chang B1, lesson 21).

    python kmt_run.py trees_trackspace <pkg dir> <gamedata dir> <out pkg dir>   (through tools/chang/kmt_run.py)

KMT's dressing plants EA's palms on open ground from TREE_BAND_M past the edge. Without barriers beyond the run-off,
Chang's track-space (where a car is not reset) reaches past that band, and lint's `scene.drivable` finds palms in it
(drive-through scenery: a flaw to see). EA's trees stand where a car can't go. Each speedtrees instance that lint's own
test (`lint.reachable`: inside a volume, no wall or barrier between it and the track edge) flags is removed; nothing
else changes.
"""
import json
import shutil
import sys
from pathlib import Path

from egoformats.erp import Erp, Resource
from egoformats.track import CODE

from kuwaitpkg import lint as LT
from kuwaitpkg import dressing as D
from kuwaitpkg.assemble import pkg_bytes_fresh
from kuwaitpkg.pkgfmt import Pkg, get_path

LAYER = "speedtrees"


def main(pkg, gd, out):
    pkg, gd, out = Path(pkg), Path(gd), Path(out)
    cx = LT.Ctx(pkg, gd)
    drop = {it["name"] for it in cx.items(LAYER) if LT.reachable(cx, it)}
    e = Erp.read(pkg / f"{CODE}.erp")
    name = D.T + f"{CODE}-{LAYER}.layer"
    i = next(i for i, r in enumerate(e.resources) if r.name == name)
    p = Pkg.parse(e.resources[i].fragments[0].data())
    lst = get_path(p.root, "instances")
    before = len(lst.items)
    lst.items = [it for it in lst.items if str(get_path(it, "name").value) not in drop]
    e.resources[i] = Resource.like(name, e.resources[i], [pkg_bytes_fresh(p)])
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(pkg, out, ignore=shutil.ignore_patterns("*.erp"))
    e.write(out / f"{CODE}.erp")
    print(json.dumps({"trees_before": before, "dropped_reachable": before - len(lst.items), "kept": len(lst.items)}))


if __name__ == "__main__":
    main(*sys.argv[1:])
