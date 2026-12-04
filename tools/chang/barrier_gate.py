"""Gate (lesson 28): the package draws its walls.  B1 shipped trackgen's walls in the collision with no barrier layer at
all (invisible walls, Dubai lesson 58); lint did not flag it.  Passes when the common world lists a barriers_static
layer holding at least MIN_PIECES of EA's pieces.

    python kmt_run.py barrier_gate <pkg dir>
"""
import json
import sys
from pathlib import Path

from egoformats.erp import Erp
from egoformats.track import CODE

from kuwaitpkg.pkgfmt import Pkg, get_path

MIN_PIECES = 500


def main(pkg):
    e = Erp.read(Path(pkg) / f"{CODE}.erp")
    T = f"eaid://environment_package/tracks/{CODE}/wep/"
    by = {r.name: r for r in e.resources}
    lay = T + f"{CODE}-barriers_static.layer"
    w = Pkg.parse(by[T + f"{CODE}_common.wep"].fragments[0].data())
    listed = lay in {str(v.value) for v in w.root.get("layers").items}
    n = len(get_path(Pkg.parse(by[lay].fragments[0].data()).root, "instances").items) if lay in by else 0
    ok = listed and n >= MIN_PIECES
    print(json.dumps({"barriers_static_listed": listed, "pieces": n, "min": MIN_PIECES, "pass": ok}))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(*sys.argv[1:])
