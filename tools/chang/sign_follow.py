"""The 80 and end-of-limit boards moved to where the package's pit limit now is (lesson 43: pit_limiter_ea's exit-bend
rule moved the limit's end; functional.py placed the boards at the old one). Only those two transforms change; the
start lights and the pit-exit light (at the lane's exit) stay.

    python kmt_run.py sign_follow <erp in> <gamedata dir> <erp out>"""
import json
import sys
from pathlib import Path

import numpy as np

from egoformats.erp import Erp
from kuwaitpkg.assemble import pkg_bytes_fresh
from kuwaitpkg.pkgfmt import Pkg, Val, get_path, set_path
from egoformats.erp import Resource

sys.path.insert(0, str(Path(__file__).resolve().parent))
import functional as FN  # noqa: E402


def main(src, gd, dst):
    e = Erp.read(src); res = list(e.resources)
    M = FN.placements(Path(gd), FN.limiter_xz(res))
    i = next(i for i, r in enumerate(res) if r.name.endswith(f"-{FN.LAYER}.layer"))
    p = Pkg.parse(res[i].fragments[0].data())
    rep = {}
    for it in get_path(p.root, "instances").items:
        nm = str(get_path(it, "name").value).split("$")[-1]
        k = nm.rsplit("_", 1)[0]
        if k in ("sign80", "signend"):
            old = np.array(get_path(it, "overrides.WorldObject.transform").as_floats()).reshape(4, 4)
            set_path(it, "overrides.WorldObject.transform", Val.mat4([float(v) for v in M[k].ravel()]))
            rep[k] = {"from": old[3, :3].round(2).tolist(), "to": M[k][3, :3].round(2).tolist(),
                      "moved_m": round(float(np.linalg.norm(old[3, :3] - M[k][3, :3])), 1)}
    assert set(rep) == {"sign80", "signend"}, rep
    res[i] = Resource.like(res[i].name, res[i], [pkg_bytes_fresh(p)])
    o = Erp(e.version); o.resources = res; o.write(dst)
    print(json.dumps(rep))


if __name__ == "__main__":
    main(*sys.argv[1:])
