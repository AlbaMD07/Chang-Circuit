#!/bin/sh
# 1.3.5 (lesson 44): the race AI slowed by its records' shape (ai_shape.py, +3.0% on every record; the hairpin's
# approach kept), on 1.3.4's package; then every gate (the pace gate against the new reference).
#   sh tools/chang/b45_patch.sh   (repo root)
set -e
R="$PWD"
. tools/chang/env.sh
W="$R/work/a1/h_b45"; rm -rf "$W"; mkdir -p "$W/pkg"
cp -r "$R/work/a1/final_b44/manifest.json" "$R/work/a1/final_b44/ui" "$W/pkg/"
( cd "$R/vendor/kuwait-f1-mod/tools/package" && \
  PYTHONPATH="$PYTHONPATH:$R/tools/chang/pace:$R/vendor/kuwait-f1-mod/tools/audit/community/audit" \
  $PY "$R/tools/chang/kmt_run.py" ai_shape "$R/work/a1/final_b44/buriram.erp" "$W/pkg/buriram.erp" 3.0 "$W/ai_shape.json" ) | tail -1
PYTHONPATH="$PYTHONPATH:$R/../Dubai-Autodrome/tools/dubai:$R/vendor/kuwait-f1-mod/tools/audit/community/audit" \
  $PY tools/chang/kmt_run.py cue_check "$W/pkg" "$W/cue_check.json" > "$W/cue_check.txt" 2>&1
grep "^route" "$W/cue_check.txt"
sh tools/chang/gates.sh "$W/pkg" "$W/gates" "$R/work/a1/h_b41/patch/pit_space.json"
