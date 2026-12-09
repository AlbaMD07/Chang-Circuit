#!/bin/sh
# B4 from B3's finished package (the release audit, lesson 36), then lint and every gate.
#   sh tools/chang/b4_patch.sh <B3 package> <rebuilt buriram_terrain.erp> <build dir, e.g. work/a1/h_b4>   (repo root)
#   track-space     kuwaitpkg.tsreach again, then ts_span.py: each volume's outer edge reaches the barrier between its
#                   sections too (lint trackspace.reach 160 -> 7 m2)
#   layered faces   the terrain rebuilt with tg_run's layer and ground clearing (6 cm, final geometry); its geometry
#                   swapped in by name (terrain_swap.py) and the crowd seated again (crowd_seats.py replaces its own)
# Writes <build>/patch/package and <build>/final_package.txt if every gate passes (trackspace.overlap no longer excused).
set -e
R="$PWD"
SRC="$(cd "$1" && pwd)"
TERRAIN="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
mkdir -p "$3"; H="$(cd "$3" && pwd)"
. tools/chang/env.sh
export PYTHONPATH="$PYTHONPATH:$R/vendor/kuwait-f1-mod/tools/camtrack:$R/tools/chang/dubai:$R/vendor/kuwait-f1-mod/tools/telemetry:$R/vendor/kuwait-f1-mod/tools/audit/community/audit"
K="$PY $R/tools/chang/kmt_run.py"
GD="$R/work/chang_v1/gamedata"
G="$H/patch"; P="$G/package"
rm -rf "${G:?}"; mkdir -p "$G"
PK="$R/vendor/kuwait-f1-mod/tools/package"
PW="$R/work/a1/h_b2/pace"
log() { echo "[$(date +%H:%M:%S)] $*"; }

log "track-space (tsreach, ts_span)"
$K kuwaitpkg.tsreach --base "$SRC" --out "$G/tr" --tag "$(grep -o "\"version\": *\"[^\"]*\"" "$SRC/manifest.json" | cut -d\" -f4)" --centerline "$GD/centerline.csv" > "$G/tsreach.log" 2>&1 \
    || { tail -20 "$G/tsreach.log"; exit 1; }
( cd "$PK" && $PY -c "import sys; sys.path.insert(0, '$R/tools/chang'); import kmt_run; kmt_run.install(); import ts_span; ts_span.main('$G/tr/package', '$G/zn', '$GD/centerline.csv')" ) \
    > "$G/ts_span.log" 2>&1 || { tail -20 "$G/ts_span.log"; exit 1; }
cut -c1-200 "$G/ts_span.log" | tail -1
rm -rf "${G:?}/tr"
# lesson 37: tsreach and ts_span undo pit_space's cut at the pit wall (main volumes over the lane): pit_space again
log "pit lane track space (pit_space)"
$K pit_space "$G/zn/package" "$GD" "$G/ps/package" > "$G/pit_space.log" 2>&1 || { tail -20 "$G/pit_space.log"; exit 1; }
rm -rf "${G:?}/zn"; mv "$G/ps" "$G/zn"
log "terrain geometry (layered faces separated)"
$PY "$R/tools/chang/scenery/terrain_swap.py" "$G/zn/package" "$TERRAIN" "$G/ts/package" > "$G/terrain_swap.log" 2>&1 \
    || { tail -20 "$G/terrain_swap.log"; exit 1; }
tail -1 "$G/terrain_swap.log"
log "crowd (replace)"
$K crowd_seats "$G/ts/package" "$GD" "$P" > "$G/crowd.log" 2>&1 || { tail -20 "$G/crowd.log"; exit 1; }
tail -1 "$G/crowd.log" | cut -c1-200
rm -rf "${G:?}/ts"
log "layered faces"
( cd "$PK" && $PY -c "import sys; sys.path.insert(0, '$R/tools/chang'); import kmt_run; kmt_run.install(); import egoformats.track as T; T.CODE = 'buriram'; sys.path.insert(0, '$R/tools/chang/scenery'); import layered_faces as LF; LF.TOL_M = 0.06; LF.main('$P', '$G/layered_hits.json')" ) \
    > "$G/layered_faces.json" 2>/dev/null
head -7 "$G/layered_faces.json"

sh tools/chang/gates.sh "$P" "$G" "$G/zn/pit_space.json" || exit 1
echo "$P" > "$H/final_package.txt"
log "done: $P"
