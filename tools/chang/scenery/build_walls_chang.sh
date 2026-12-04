#!/bin/sh
# Chang B2: the collision with Mitja Bonca's walls (private build: his wall positions come from his files).
#   sh tools/chang/scenery/build_walls_chang.sh <out dir> <trackgen collision OBJ> <gamedata> <TRN (trackgen's)>
#        <aispline xml> <drape.npz (build_scenery_chang.sh's)> <garage_boxes.json>
# From the repo root.  Aragón's build_walls.sh with Chang's files (lesson 28): his wall physics is physical.kn5's
# 01WALL01-05 (the outer and inner barrier lines, the pit wall, the pit exit).  chang.kn5's 03WALL01 (the concrete
# ramps by the straight's footbridge) stays out: its model is not imported, and a wall without a model is invisible.
set -e
R="$PWD"
mkdir -p "$1/walls"
OUT="$(cd "$1" && pwd)"
COBJ="$2"; GD="$3"; TRN0="$4"; XML="$5"; DRAPE="$6"; BOXES="$7"
FN="$R/third_party_private/chang"
. tools/chang/env.sh
export ARAGON_TRN="$TRN0" ARAGON_OBJ="$(echo "$COBJ" | sed "s/_collision.obj$/_visual.obj/")"
$PY tools/chang/scenery/identity_alignment.py "$OUT/walls/alignment.json"
# 1. his WALL physics stood on our ground with the terrain's drape; none on our road or pit lane (keepout)
( cd vendor/kuwait-f1-mod/tools/terraingen && $PY "$R/tools/chang/scenery/tg_run.py" terraingen.acexport physics \
    --kn5 "$FN/physical.kn5" --alignment "$OUT/walls/alignment.json" --field "$DRAPE" \
    --keys WALL --keepout "$GD" --out "$OUT/walls/ac_walls_raw.obj" > "$OUT/walls/export.log" 2>&1 )
# 1b. his pit wall doubles trackgen's 1 m away (lesson 28): his faces within 3 m of it leave
$PY tools/chang/scenery/ac_walls_off_pitwall.py "$OUT/walls/ac_walls_raw.obj" "$COBJ" "$OUT/walls/ac_walls.obj" \
    > "$OUT/walls/off_pitwall.log"
# 2. his walls as the barriers, trackgen's first-barrier walls kept only where his leave a way off the track (Aragón
#    0.24's settings: within 8 m behind his they go; 20 m near), all as ribbons on the reachable area's edge
$PY tools/chang/scenery/hybrid_walls.py --trackgen "$COBJ" --ac "$OUT/walls/ac_walls.obj" --gamedata "$GD" --trn "$TRN0" \
    --out "$OUT/walls/hybrid_collision.obj" --report "$OUT/walls/hybrid.json" --near 20 --behind 8 --ribbons-all \
    --png "$OUT/walls/hybrid.png" > "$OUT/walls/hybrid.log" 2>&1
# 2b. a 5 m doorway in any wall across an EA garage's mouth (Aragón 0.53)
$PY tools/chang/scenery/garage_mouths.py "$OUT/walls/hybrid_collision.obj" "$BOXES" \
    > "$OUT/walls/garage_mouths.log" || { cat "$OUT/walls/garage_mouths.log"; exit 1; }
# 3. the TRN (cells must stay <= 1000)
( cd vendor/kuwait-f1-mod/tools/package && $PY "$R/tools/chang/scenery/build_collision.py" "$OUT/walls/hybrid_collision.obj" \
    "$OUT" "$GD" "$XML" > "$OUT/walls/collision.log" 2>&1 )
# 4. the cracks the builder opens: filled, built once more
if $PY tools/chang/scenery/refill.py "$OUT/buriram_terrain.trn" "$OUT/walls/hybrid_collision.obj" "$OUT/walls/refill.json" \
        > "$OUT/walls/refill.log" 2>&1; then
    ( cd vendor/kuwait-f1-mod/tools/package && $PY "$R/tools/chang/scenery/build_collision.py" "$OUT/walls/hybrid_collision.obj" \
        "$OUT" "$GD" "$XML" > "$OUT/walls/collision.log" 2>&1 )
fi
grep -E '"cells"' "$OUT/walls/collision.log" || true
