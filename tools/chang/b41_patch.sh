#!/bin/sh
# B4.1 from B4's finished package (lesson 37): pit_space again after B4's tsreach + ts_span, then lint and every gate.
#   sh tools/chang/b41_patch.sh <B4 package> <build dir, e.g. work/a1/h_b41>   (repo root)
# The same result as b4_patch.sh (now with pit_space after ts_span) from B3: pit_space reads only the track space, the
# collision, the vehicles and safety-car layers and the centre line, which B4's terrain and crowd steps do not touch.
set -e
R="$PWD"
SRC="$(cd "$1" && pwd)"
mkdir -p "$2"; H="$(cd "$2" && pwd)"
. tools/chang/env.sh
K="$PY $R/tools/chang/kmt_run.py"
GD="$R/work/chang_v1/gamedata"
G="$H/patch"; P="$G/package"
rm -rf "${G:?}"; mkdir -p "$G"
echo "[$(date +%H:%M:%S)] pit lane track space (pit_space)"
$K pit_space "$SRC" "$GD" "$P" > "$G/pit_space.log" 2>&1 || { tail -20 "$G/pit_space.log"; exit 1; }
grep -E "clipped|widened" "$G/pit_space.log" | tr -d ' \n'; echo
sh tools/chang/gates.sh "$P" "$G" "$G/pit_space.json" || exit 1
echo "$P" > "$H/final_package.txt"
echo "[$(date +%H:%M:%S)] done: $P"
