#!/bin/sh
# B3 from B2's finished package: the two fixes from the user's B2 race, then lint and every gate.
#   sh tools/chang/b3_patch.sh <B2 package> <rebuilt buriram_terrain.erp> <build dir, e.g. work/a1/h_b3>   (repo root)
#   corner zones (lesson 34)  zone_end_fix.py: only corner_end_line gates change; no later stage reads them
#   layered faces (lesson 35) the terrain rebuilt with CHANG_LAYER_KN5 (build_scenery_chang.sh); its geometry swapped in
#                             by name (terrain_swap.py: the chain copies it byte for byte, later stages change only
#                             materials); the crowd seated again on the moved tiers (crowd_seats.py replaces its own)
# The full chain (build_b2.sh) now has both. Writes <build>/patch/package and <build>/final_package.txt if gates pass.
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

log "corner zones"
( cd "$PK" && PACE_WORK="$PW" $PY "$R/tools/chang/pace/zone_end_fix.py" "$SRC" "$G/zn/package" ) > "$G/zones.log" 2>&1 \
    || { tail -20 "$G/zones.log"; exit 1; }
tail -1 "$G/zones.log" | cut -c1-300
log "terrain geometry (layered faces separated)"
$PY "$R/tools/chang/scenery/terrain_swap.py" "$G/zn/package" "$TERRAIN" "$G/ts/package" > "$G/terrain_swap.log" 2>&1 \
    || { tail -20 "$G/terrain_swap.log"; exit 1; }
tail -1 "$G/terrain_swap.log"
log "crowd (replace)"
$K crowd_seats "$G/ts/package" "$GD" "$P" > "$G/crowd.log" 2>&1 || { tail -20 "$G/crowd.log"; exit 1; }
tail -1 "$G/crowd.log" | cut -c1-200
rm -rf "${G:?}/zn" "${G:?}/ts"
log "layered faces"
PYTHONPATH="$PYTHONPATH:$R/vendor/kuwait-f1-mod/tools/terraingen" $PY "$R/tools/chang/scenery/layered_faces.py" "$P" \
    > "$G/layered_faces.json"
head -7 "$G/layered_faces.json"

log "lint"
$K kuwaitpkg.lint --pkg "$P" --gamedata "$GD" --out "$G/lint" > "$G/lint.log" 2>&1 || true
sed -n 3p "$G/lint/LINT.md"
grep -E "^\| [a-z]" "$G/lint/LINT.md" | grep -v "| PASS |" | cut -c1-200

log "gates (the same as build_b2.sh's)"
B="$R/third_party_private/game/2025_asset_groups/environment_package/tracks/bahrain"
G_FAIL=""
grep -E "^\| [a-z.]+ \| \*\*FAIL" "$G/lint/LINT.md" | grep -v "^| trackspace.overlap " > "$G/gate_lint.log" && G_FAIL="$G_FAIL lint"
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
