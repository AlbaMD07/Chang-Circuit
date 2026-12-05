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
log "terrain geometry (layered faces separated)"
$PY "$R/tools/chang/scenery/terrain_swap.py" "$G/zn/package" "$TERRAIN" "$G/ts/package" > "$G/terrain_swap.log" 2>&1 \
    || { tail -20 "$G/terrain_swap.log"; exit 1; }
tail -1 "$G/terrain_swap.log"
log "crowd (replace)"
$K crowd_seats "$G/ts/package" "$GD" "$P" > "$G/crowd.log" 2>&1 || { tail -20 "$G/crowd.log"; exit 1; }
tail -1 "$G/crowd.log" | cut -c1-200
rm -rf "${G:?}/zn" "${G:?}/ts"
log "layered faces"
( cd "$PK" && $PY -c "import sys; sys.path.insert(0, '$R/tools/chang'); import kmt_run; kmt_run.install(); import egoformats.track as T; T.CODE = 'buriram'; sys.path.insert(0, '$R/tools/chang/scenery'); import layered_faces as LF; LF.TOL_M = 0.06; LF.main('$P', '$G/layered_hits.json')" ) \
    > "$G/layered_faces.json" 2>/dev/null
head -7 "$G/layered_faces.json"

log "lint"
$K kuwaitpkg.lint --pkg "$P" --gamedata "$GD" --out "$G/lint" > "$G/lint.log" 2>&1 || true
sed -n 3p "$G/lint/LINT.md"
grep -E "^\| [a-z]" "$G/lint/LINT.md" | grep -v "| PASS |" | cut -c1-200

log "gates (the same as build_b2.sh's)"
B="$R/third_party_private/game/2025_asset_groups/environment_package/tracks/bahrain"
G_FAIL=""
grep -E "^\| [a-z.]+ \| \*\*FAIL" "$G/lint/LINT.md" > "$G/gate_lint.log" && G_FAIL="$G_FAIL lint"
$K barrier_gate "$P" > "$G/gate_barriers.log" 2>&1 || G_FAIL="$G_FAIL barriers"
$K pace_gate "$P/buriram.erp" "$R/tracks/buriram/ai_pace_reference.json" > "$G/gate_pace.log" 2>&1 || G_FAIL="$G_FAIL pace"
$K fom_gate "$P/buriram.erp" > "$G/gate_fom.log" 2>&1 || G_FAIL="$G_FAIL fom"
$K pkg_audit "$P" --bahrain "$B/bahrain_common.erp" --b2 "$R/vendor/kuwait-f1-mod/game_files/decoded/b2pkg" \
    --json "$G/pkg_audit.json" > "$G/gate_pkg.log" 2>&1 || G_FAIL="$G_FAIL pkg_audit"
( cd "$PK" && PACE_WORK="$PW" $PY "$R/tools/chang/pace/brakeline_fix.py" "$P" --check ) > "$G/gate_brakelines.log" 2>&1 \
    || G_FAIL="$G_FAIL brakelines"
( cd "$PK" && PACE_WORK="$PW" $PY "$R/tools/chang/pace/zone_end_fix.py" "$P" --check ) > "$G/gate_zones.log" 2>&1 \
    || G_FAIL="$G_FAIL zones"
( cd "$PK" && PACE_WORK="$PW" $PY "$R/tools/chang/pace/pitloss.py" "$P/buriram.erp" ) > "$G/gate_pitloss.log" 2>&1
$PY -c "import re,sys; m=re.search(r'loss ([0-9.]+) s', open('$G/gate_pitloss.log').read()); sys.exit(0 if m and 12.4 <= float(m.group(1)) <= 28.4 else 1)" \
    || G_FAIL="$G_FAIL pitloss"
# lesson 33 (Dubai 118, 123): every garage -> box -> lane path and the AI pit route clear of collision walls (KMT pit_system)
PYTHONPATH="$PYTHONPATH:$R/../kuwait-f1-mod/tools/audit/community/audit" $K pit_system "$P/buriram.erp" "$G/pit_system.json" \
    > "$G/gate_pit_system.log" 2>&1
$PY -c "import json,sys; d=json.load(open('$G/pit_system.json')); print('pit_system:', d['paths_checked'], 'paths,', len(d['paths_blocked']), 'blocked'); sys.exit(0 if d['paths_checked'] >= 25 and not d['paths_blocked'] else 1)" > "$G/gate_pitpaths.log" 2>&1 || G_FAIL="$G_FAIL pit_paths"
$K origin_test "chang=$P/buriram.erp" > "$G/gate_origin.log" 2>&1
$PY -c "import re,sys; m=re.search(r'a line\+route: median +([-+0-9]+)', open('$G/gate_origin.log').read()); sys.exit(0 if m and abs(int(m.group(1))) <= 10 else 1)" \
    || G_FAIL="$G_FAIL origin"
cat "$G/gate_barriers.log" "$G/gate_pace.log" "$G/gate_fom.log"; tail -1 "$G/gate_pkg.log"; tail -1 "$G/gate_origin.log"
cut -c1-120 "$G/gate_brakelines.log" | tail -1; cut -c1-60 "$G/gate_zones.log"; tail -1 "$G/gate_pitloss.log"; cat "$G/gate_pitpaths.log"
if [ -n "$G_FAIL" ]; then log "GATES FAILED:$G_FAIL (no zip)"; exit 1; fi
echo "$P" > "$H/final_package.txt"
log "gates PASS; done: $P"
