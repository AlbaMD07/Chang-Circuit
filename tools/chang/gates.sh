#!/bin/sh
# Lint and every gate on a finished package (lesson 37: one copy for every patch; was the tail of b4_patch.sh).
#   sh tools/chang/gates.sh <package dir> <out dir> [<pit_space.json>]   (repo root; needs env from the caller or sources it)
# Writes <out dir>/gate_*.log; exits 1 if any gate fails.
set -e
R="$PWD"
P="$(cd "$1" && pwd)"
mkdir -p "$2"; G="$(cd "$2" && pwd)"
PSJ="${3:-}"
. tools/chang/env.sh
export PYTHONPATH="$PYTHONPATH:$R/vendor/kuwait-f1-mod/tools/camtrack:$R/tools/chang/dubai:$R/vendor/kuwait-f1-mod/tools/telemetry:$R/vendor/kuwait-f1-mod/tools/audit/community/audit"
K="$PY $R/tools/chang/kmt_run.py"
GD="$R/work/chang_v1/gamedata"
PK="$R/vendor/kuwait-f1-mod/tools/package"
PW="$R/work/a1/h_b2/pace"
log() { echo "[$(date +%H:%M:%S)] $*"; }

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
# lesson 43: the pit limit ends past the exit's last bend before the hand-over (1.3.3: cars out of the pits flat out into it)
PYTHONPATH="$PYTHONPATH:$R/tools/chang/audit" $K exit_bend_gate "$P/buriram.erp" > "$G/gate_exit_bend.log" 2>&1 \
    || G_FAIL="$G_FAIL exit_bend"
$K origin_test "chang=$P/buriram.erp" > "$G/gate_origin.log" 2>&1
$PY -c "import re,sys; m=re.search(r'a line\+route: median +([-+0-9]+)', open('$G/gate_origin.log').read()); sys.exit(0 if m and abs(int(m.group(1))) <= 10 else 1)" \
    || G_FAIL="$G_FAIL origin"
cat "$G/gate_barriers.log" "$G/gate_pace.log" "$G/gate_fom.log"; tail -1 "$G/gate_pkg.log"; tail -1 "$G/gate_origin.log"
cut -c1-120 "$G/gate_brakelines.log" | tail -1; cut -c1-60 "$G/gate_zones.log"; tail -1 "$G/gate_pitloss.log"; cat "$G/gate_pitpaths.log"
# lesson 37 (Brno 40, Aragón PITLANE_CHECKLIST §1): no main volume over the pit lane, no lane in neither list, every pit
# object in the pit list only (lane_gate.py, after Aragón's pitmeasure)
if [ -n "$PSJ" ]; then
    sh tools/chang/audit/run.sh pitmeasure "$P/buriram.erp" "$G/kmt_pitmeasure" > "$G/pitmeasure.log" 2>&1
    sh tools/chang/audit/run.sh lane_gate "$P/buriram.erp" "$G/kmt_pitmeasure.json" "$(cd "$(dirname "$PSJ")" && pwd)/$(basename "$PSJ")" \
        > "$G/gate_lane.log" 2>&1 || G_FAIL="$G_FAIL lane"
    tail -1 "$G/gate_lane.log" | cut -c1-300
else
    G_FAIL="$G_FAIL lane(no_pit_space_json)"
fi
if [ -n "$G_FAIL" ]; then log "GATES FAILED:$G_FAIL (no zip)"; exit 1; fi
log "gates PASS: $P"
