#!/bin/sh
# Chang B2: the terrain render mesh with Mitja Bonca's AC buildings (private: personal use only).
#   SC_OBJ=<visual OBJ> SC_GD=<gamedata> SC_TRN=<trackgen TRN> SC_CUT=<cut boxes json> \
#       sh tools/chang/scenery/build_scenery_chang.sh <out dir>          (from the repo root)
# Writes <out>/buriram_terrain.erp (namespace moved to buriram by tools/chang/terrain_ns.py), <out>/terrain.log and the
# lift field <out>/align/drape.npz (the walls stage stands his walls on our ground with it).  Everything it writes
# contains his art: never committed or published.
#
# What comes in (docs/LESSONS_CHANG.md 24-27): buildings.kn5 only: the stands, the pit building, the gantry, the
# paddock and drag-strip buildings, poles, cameras, the castle card and his adverts on structures.  Not imported:
#   chang.kn5      road, kerbs, lines, drains (trackgen's), his walls, guardrails, fences and tyre walls (EA's barriers
#                  stand on every collision wall: eabarriers.py), his marshal huts (EA's posts), distance boards (EA's)
#   land.kn5       his ground (ours is drawn), his trees (EA's at their places: ea_trees.py), far terrain and water
#   layout_gp.kn5  skid marks, racing line, AC markers;  physical.kn5 physics only;  crowds.kn5 AC crowd stand-ins
# Inside buildings.kn5, by node (its materials are shared by unlike pieces):
#   dropped   podium0* (EA's podium stands north of the building), marshallHut* and semaphone01 (his huts and marshal
#             light panels: EA's posts), advert_Transparent01 (the adverts hung on his fences, which leave), statue
#   seats     the stand tiers: grandStand06, grandStand01b, grandStand_B0*, grandStand_C0* (crowd_seats.py)
set -e
R="$PWD"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"
FN="$R/third_party_private/chang"
. tools/chang/env.sh
export ARAGON_OBJ="$SC_OBJ" ARAGON_TRN="$SC_TRN"
export ARAGON_KEEPOUT=1 ARAGON_ONE_GROUND=1 CHANG_GRASS_GROUND=1 ARAGON_APRON_MEET=0
# his banner bridges stand 4.6-5.0 m over the road and his pit canopy 3.4-3.9 m over the lane: Aragón's 5 m line cut them
# in half (1,598 + 494 triangles); a car is ~1 m tall, so anything 2.5 m up stays whole (lesson 24)
export ARAGON_OVERHEAD_M=2.5
export CHANG_NODE_KN5=buildings.kn5
export CHANG_DROP_NODES='podium0.*|marshallHut.*|semaphone01|advert_Transparent01|chang_statue.*'
export CHANG_SEAT_NODES='grandStand06|grandStand01b|grandStand_B0[12]|grandStand_C0[12]'
# his layered panels and the grandStand12_FAR twin separated (lesson 35)
export CHANG_LAYER_KN5=buildings.kn5
T="$PY $R/tools/chang/scenery/tg_run.py"
mkdir -p "$OUT/align"
$PY tools/chang/scenery/identity_alignment.py "$OUT/align/alignment.json"
cd vendor/kuwait-f1-mod/tools/terraingen
# the lift field: his heights -> our ground (identity in x/z), from his physics ground
$T terraingen.acexport field --kn5 "$FN/physical.kn5" --alignment "$OUT/align/alignment.json" \
    --collision "$SC_TRN" --out "$OUT/align/lift.npz" > "$OUT/align/field.log" 2>&1
$T terraingen.acexport drape --kn5 "$FN/physical.kn5" --alignment "$OUT/align/alignment.json" \
    --collision "$SC_TRN" --field "$OUT/align/lift.npz" --out "$OUT/align/drape.npz" > "$OUT/align/drape.log" 2>&1
$T terraingen build --obj "$SC_OBJ" --gamedata "$SC_GD" --out "$OUT" \
    --cache "${SC_CACHE:-$R/work/scenery/cache_b2}" --ac-kn5 "$FN/buildings.kn5" \
    --ac-alignment "$OUT/align/alignment.json" --ac-field "$OUT/align/drape.npz" --ac-collision "$SC_TRN" \
    --ac-keepout ${SC_CUT:+--ac-cut-boxes "$SC_CUT"} > "$OUT/terrain.log" 2>&1
cd "$R"
T_ERP=$(ls "$OUT"/*terrain*.erp | grep -v buriram_terrain.erp | head -1)
$PY tools/chang/terrain_ns.py "$T_ERP" "$OUT/buriram_terrain.erp" > "$OUT/terrain_ns.log"
