#!/bin/sh
# 1.3.4 (lesson 43): the pit limit runs past the pit exit's bend (pit_limiter_ea.py's exit-bend rule) on 1.3.3's package,
# the 80 / end-of-limit boards moved with it (sign_follow.py), then every gate (gates.sh, lane_gate with 1.3.1's pit_space report: the track space is untouched).
#   sh tools/chang/b44_patch.sh   (repo root)
set -e
R="$PWD"
. tools/chang/env.sh
PK="$R/vendor/kuwait-f1-mod/tools/package"
W="$R/work/a1/h_b44"; rm -rf "$W"; mkdir -p "$W"
( cd "$PK" && PACE_WORK="$R/work/a1/h_b2/pace" $PY "$R/tools/chang/pace/pit_limiter_ea.py" "$R/work/a1/final_b43" "$W/pit/package" ) \
    > "$W/pitlimit.log" 2>&1 || { tail -20 "$W/pitlimit.log"; exit 1; }
tail -2 "$W/pitlimit.log"

mkdir -p "$W/pkg"; ( cd "$W/pit/package" && cp -r . "$W/pkg/" ); rm -f "$W/pkg/buriram.erp"
PYTHONPATH="$PYTHONPATH:$R/tools/chang" $PY tools/chang/kmt_run.py sign_follow "$W/pit/package/buriram.erp" "$R/work/chang_v1/gamedata" "$W/pkg/buriram.erp" | tail -1
sh tools/chang/gates.sh "$W/pkg" "$W/gates" "$R/work/a1/h_b41/patch/pit_space.json"
