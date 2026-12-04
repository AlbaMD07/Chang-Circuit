#!/bin/sh
# MotorLand Aragón: the terrain render mesh with Fenryr's AC scenery (private: personal use only).
#   sh tools/chang/scenery/build_scenery.sh [out dir] [field: drape|zero]     (from the repo root)
# Inputs: trackgen visual OBJ, gamedata, collision TRN; by default the read-only snapshots in work/scenery/inputs,
# else SC_OBJ, SC_GD, SC_TRN (build_all.sh passes the live ones); SC_CUT: garage cut boxes (garage_boxes.py).  Writes <out>/buriram_terrain.erp (namespace
# moved to buriram by tools/chang/terrain_ns.py) and <out>/terrain_report.json.  Everything it writes contains
# Fenryr's art: personal use only, never committed or published.
set -e
R="$PWD"
OUT="$(mkdir -p "${1:-work/scenery/terrain}" && cd "${1:-work/scenery/terrain}" && pwd)"
FIELD="${2:-drape}"
S="$R/work/scenery"
IN="$S/inputs"
FN="$R/third_party_private/chang"
. tools/chang/env.sh
OBJ="${SC_OBJ:-$IN/Chang International_visual.obj}"
GD="${SC_GD:-$IN/gamedata}"
TRN="${SC_TRN:-$IN/buriram_terrain.trn}"
export ARAGON_OBJ="$OBJ" ARAGON_TRN="$TRN"
T="$PY $R/tools/chang/scenery/tg_run.py"
mkdir -p "$OUT/align" "$OUT"
$PY tools/chang/scenery/identity_alignment.py "$OUT/align/alignment.json"
cd vendor/kuwait-f1-mod/tools/terraingen
# the lift field: AC heights -> our ground (identity in x/z).  zero: none at all
if [ "$FIELD" = zero ]; then
    $PY -c "import numpy as np; np.savez('$OUT/align/zero.npz', x0=-1100.0, z0=-1100.0, grid=np.zeros((551, 551)), kind='drape')"
    F="$OUT/align/zero.npz"
else
    $T terraingen.acexport field --kn5 "$FN/physics.kn5" --alignment "$OUT/align/alignment.json" \
        --collision "$TRN" --out "$OUT/align/lift.npz" > "$OUT/align/field.log" 2>&1
    $T terraingen.acexport drape --kn5 "$FN/physics.kn5" --alignment "$OUT/align/alignment.json" \
        --collision "$TRN" --field "$OUT/align/lift.npz" --out "$OUT/align/drape.npz" > "$OUT/align/drape.log" 2>&1
    F="$OUT/align/drape.npz"
fi
# left out: ground trackgen draws (road, kerbs, lines, run-off paint, pit apron, drains; his own ground is kept
# beyond ours since 0.25: tg_run._cut_his_ground),
# AC's far terrain (top, water, horizon card, rock_d, treewall: beyond the 2,048 m grid) and AC-only objects
# (cones, the AC_SEMAPHORE lamps); null (invisible crowd/physics stand-ins) is skipped by acprops itself
EX="asphalt|asphalt_ext|asph_ext|asphalt_mid|asphalt_new|curbs|curbs_b|lines|lines_black|groove|skids|greenconc|redconc|whiteconc|edges|pits|grilles|top|water|horizon|rock_d|treewall|cone_b|lights_red|lights_green|null"
# 0.31 (step 4a, EA_BARRIERS=1): his walls, guardrails, fences and tyre walls leave the import; EA's pieces stand on
# every collision wall instead (tools/chang/eabarriers.py).  His gantry steel (galvanized) and buildings stay.
if [ "${EA_BARRIERS:-0}" = 1 ]; then EX="$EX|grail|grail_orange|grail_white|fence|fence_green|fence_net|fence_pole|tyrewall|tyres|concwall|pitfence|Small_Concrete_Wall|tarp"; fi
# 0.32 (step 4b, EA_DRESS=1): his tree cards (EA's trees stand at their places: tools/chang/ea_trees.py), his distance
# boards (EA's brake boards: kuwaitpkg.brakeboards) and sponsor boards (EA's barriers carry the adverts) leave the import
if [ "${EA_DRESS:-0}" = 1 ]; then EX="$EX|trees_a|trees_b|trees_c|dist|sponsors"; fi
$T terraingen build --obj "$OBJ" --gamedata "$GD" --out "$OUT" \
    --cache "$S/cache" --ac-kn5 "$FN/aragon.kn5" "$FN/others.kn5" "$FN/gp.kn5" \
    --ac-alignment "$OUT/align/alignment.json" --ac-field "$F" --ac-collision "$TRN" \
    --ac-keepout --ac-visible-ground --ac-exclude "$EX" ${SC_CUT:+--ac-cut-boxes "$SC_CUT"} > "$OUT/terrain.log" 2>&1
cd "$R"
$PY tools/chang/terrain_ns.py "$OUT/buriram_terrain_private.erp" "$OUT/buriram_terrain.erp"
