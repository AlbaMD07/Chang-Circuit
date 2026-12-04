#!/bin/sh
# B2's chain started before three fixes; this applies them to its finished package, then lints and gates it again.
#   sh tools/chang/b2_patch.sh <build dir, e.g. work/a1/h_b2>          (from the repo root)
# Each gives what the full chain (build_b2.sh, which now has them) gives, without the 70-minute rebuild:
#   brake lines (lesson 31)  brakeline_fix.py: only brake-line gates change; no later stage reads them
#   pit limit (lesson 32)    pit_limiter_ea.py: after pit_space in the chain; no stage after it touches the pit markup
#                            or the pit pace records
#   crowd (lesson 30)        crowd_seats.py replaces only its own zones (ids from ZID0 up): functional turns Bahrain's
#                            podium crowd, the manifest's crowd colours are per track
# Writes <build>/patch/package and points <build>/final_package.txt at it only if every gate passes.
set -e
R="$PWD"
H="$(cd "$1" && pwd)"
. tools/chang/env.sh
export PYTHONPATH="$PYTHONPATH:$R/vendor/kuwait-f1-mod/tools/camtrack:$R/tools/chang/dubai:$R/vendor/kuwait-f1-mod/tools/telemetry:$R/vendor/kuwait-f1-mod/tools/audit/community/audit"
K="$PY $R/tools/chang/kmt_run.py"
GD="$R/work/chang_v1/gamedata"
SRC="$(cat "$H/final_package.txt")"
case "$SRC" in "$H/patch/package") echo "already patched: $SRC"; exit 1 ;; esac
G="$H/patch"; P="$G/package"
rm -rf "${G:?}"; mkdir -p "$G"
PK="$R/vendor/kuwait-f1-mod/tools/package"
log() { echo "[$(date +%H:%M:%S)] $*"; }

log "brake lines"
( cd "$PK" && PACE_WORK="$H/pace" $PY "$R/tools/chang/pace/brakeline_fix.py" "$SRC" "$G/bl/package" ) > "$G/brakelines.log" 2>&1 \
    || { tail -20 "$G/brakelines.log"; exit 1; }
tail -1 "$G/brakelines.log" | cut -c1-300
log "pit limit"
( cd "$PK" && PACE_WORK="$H/pace" $PY "$R/tools/chang/pace/pit_limiter_ea.py" "$G/bl/package" "$G/pit/package" ) > "$G/pitlimit.log" 2>&1 \
    || { tail -20 "$G/pitlimit.log"; exit 1; }
tail -1 "$G/pitlimit.log" | cut -c1-300
log "crowd (replace)"
$K crowd_seats "$G/pit/package" "$GD" "$P" > "$G/crowd.log" 2>&1 || { tail -20 "$G/crowd.log"; exit 1; }
tail -1 "$G/crowd.log" | cut -c1-200
rm -rf "${G:?}/bl" "${G:?}/pit"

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
( cd "$PK" && PACE_WORK="$H/pace" $PY "$R/tools/chang/pace/brakeline_fix.py" "$P" --check ) > "$G/gate_brakelines.log" 2>&1 \
    || G_FAIL="$G_FAIL brakelines"
( cd "$PK" && PACE_WORK="$H/pace" $PY "$R/tools/chang/pace/pitloss.py" "$P/buriram.erp" ) > "$G/gate_pitloss.log" 2>&1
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
cut -c1-120 "$G/gate_brakelines.log" | tail -1; tail -1 "$G/gate_pitloss.log"; cat "$G/gate_pitpaths.log"
if [ -n "$G_FAIL" ]; then log "GATES FAILED:$G_FAIL (no zip)"; exit 1; fi
echo "$P" > "$H/final_package.txt"
log "gates PASS; done: $P"
