#!/bin/sh
# A run-off / ground change tested in ~15 min, not a full build (~60): trackgen on a copy of the inputs (a variant yaml),
# its collision ground (TRN0), the barriers stage (Fenryr's walls, hybrid, refill) on the last terrain's drape, then the
# lint's ground and track-space checks with that TRN in the last package.  Passing here is not shipping: the change
# still goes through build_all.sh and every gate.  Leaves work/inputs_v1 alone (a build may be reading it).
#   sh tools/chang/scenery/ground_quick.sh <out dir> <variant yaml> [<package dir>]
set -e
export ARAGON_TEST_MAX_CELLS=1100     # report the count instead of failing (never in a build)
R="$PWD"; mkdir -p "$1/in"; OUT="$(cd "$1" && pwd)"; Y="$2"; PKG="${3:-$R/work/a1/h/prune/package}"
. tools/chang/env.sh
K="$PY $R/tools/chang/kmt_run.py"
cp work/inputs_v1/* "$OUT/in/" 2>/dev/null || true
cp "$Y" "$OUT/in/aragon.yaml"
$PY tools/chang/scenery/runoff_fenryr.py third_party_private/chang "$OUT/in/centerline.csv" "$OUT/in/runoff_fenryr.geojson" \
    > "$OUT/runoff.log"
( cd vendor/kuwait-f1-mod/tools/package && $K trackgen.cli build --centerline "$OUT/in/centerline.csv" \
    --config "$OUT/in/aragon.yaml" --out "$OUT/tg" > "$OUT/trackgen.log" 2>&1 )
GD="$OUT/tg/gamedata"
$PY - <<PY > "$OUT/collision_tg.log"
from pathlib import Path
import sys; sys.path.insert(0, "$R/tools/chang"); import kmt_run; kmt_run.install()
from kuwaitpkg import aispline, collision
collision.MAX_CELLS = 1100
gd, out = Path("$GD"), Path("$OUT/track")
out.mkdir(parents=True, exist_ok=True)
aispline.write_aispline(gd, out, "buriram")
collision.run(Path("$OUT/tg/Chang International_collision.obj"), Path("$OUT/collision_tg"), gamedata=gd,
              aispline_xml=out / "buriram_ai_track.aispline.xml", code="buriram")
PY
sh tools/chang/scenery/build_walls.sh "$OUT/collision" "$OUT/tg/Chang International_collision.obj" \
    "$OUT/tg/Chang International_visual.obj" "$GD" "$OUT/collision_tg/buriram_terrain.trn" \
    "$OUT/track/buriram_ai_track.aispline.xml" "$R/work/a1/terrain/align/drape.npz" || true
grep -E '"cells"|FAILED' "$OUT/collision/walls/collision.log" | tail -2
[ -f "$OUT/collision/buriram_terrain.trn" ] || exit 1
( cd vendor/kuwait-f1-mod/tools/package && $PY "$R/tools/chang/scenery/lint_trn.py" "$PKG" "$GD" \
    "$OUT/collision/buriram_terrain.trn" )
