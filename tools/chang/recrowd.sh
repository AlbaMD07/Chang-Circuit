#!/bin/sh
# Re-seat the crowd in a finished build's package, then lint and gate it again (lesson 30).
#   sh tools/chang/recrowd.sh <build dir, e.g. work/a1/h_b2>          (from the repo root)
# crowd_seats.py replaces only its own zones (ids from ZID0 up): no later stage reads them (functional turns Bahrain's
# podium crowd, the manifest's crowd colours are per track), so re-seating the final package gives what a full rebuild
# with the new crowd_seats would, without the 70-minute chain.  Writes <build>/recrowd/package and points
# <build>/final_package.txt at it only if every gate passes.
set -e
R="$PWD"
H="$(cd "$1" && pwd)"
. tools/chang/env.sh
export PYTHONPATH="$PYTHONPATH:$R/vendor/kuwait-f1-mod/tools/camtrack:$R/tools/chang/dubai:$R/vendor/kuwait-f1-mod/tools/telemetry:$R/vendor/kuwait-f1-mod/tools/audit/community/audit"
K="$PY $R/tools/chang/kmt_run.py"
GD="$R/work/chang_v1/gamedata"
SRC="$(cat "$H/final_package.txt")"
case "$SRC" in "$H/recrowd/package") echo "already re-seated: $SRC"; exit 1 ;; esac
P="$H/recrowd/package"
mkdir -p "$H/recrowd"
log() { echo "[$(date +%H:%M:%S)] $*"; }

log "crowd (replace)"
$K crowd_seats "$SRC" "$GD" "$P" > "$H/recrowd/crowd.log" 2>&1 || { tail -20 "$H/recrowd/crowd.log"; exit 1; }
tail -1 "$H/recrowd/crowd.log" | cut -c1-200

log "lint"
$K kuwaitpkg.lint --pkg "$P" --gamedata "$GD" --out "$H/recrowd/lint" > "$H/recrowd/lint.log" 2>&1 || true
sed -n 3p "$H/recrowd/lint/LINT.md"
grep -E "^\| [a-z]" "$H/recrowd/lint/LINT.md" | grep -v "| PASS |" | cut -c1-200

log "gates (the same as build_b2.sh's)"
B="$R/third_party_private/game/2025_asset_groups/environment_package/tracks/bahrain"
G="$H/recrowd"; G_FAIL=""
grep -E "^\| [a-z.]+ \| \*\*FAIL" "$G/lint/LINT.md" | grep -v "^| trackspace.overlap " > "$G/gate_lint.log" && G_FAIL="$G_FAIL lint"
$K barrier_gate "$P" > "$G/gate_barriers.log" 2>&1 || G_FAIL="$G_FAIL barriers"
$K pace_gate "$P/buriram.erp" "$R/tracks/buriram/ai_pace_reference.json" > "$G/gate_pace.log" 2>&1 || G_FAIL="$G_FAIL pace"
$K fom_gate "$P/buriram.erp" > "$G/gate_fom.log" 2>&1 || G_FAIL="$G_FAIL fom"
$K pkg_audit "$P" --bahrain "$B/bahrain_common.erp" --b2 "$R/vendor/kuwait-f1-mod/game_files/decoded/b2pkg" \
    --json "$G/pkg_audit.json" > "$G/gate_pkg.log" 2>&1 || G_FAIL="$G_FAIL pkg_audit"
$K origin_test "chang=$P/buriram.erp" > "$G/gate_origin.log" 2>&1
$PY -c "import re,sys; m=re.search(r'a line\+route: median +([-+0-9]+)', open('$G/gate_origin.log').read()); sys.exit(0 if m and abs(int(m.group(1))) <= 10 else 1)" \
    || G_FAIL="$G_FAIL origin"
cat "$G/gate_barriers.log" "$G/gate_pace.log" "$G/gate_fom.log"; tail -1 "$G/gate_pkg.log"; tail -1 "$G/gate_origin.log"
if [ -n "$G_FAIL" ]; then log "GATES FAILED:$G_FAIL (no zip)"; exit 1; fi
echo "$P" > "$H/final_package.txt"
log "gates PASS; done: $P"
