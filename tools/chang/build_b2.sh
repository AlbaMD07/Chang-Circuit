#!/bin/sh
# Chang International Circuit, build B2: B1's track and race logic with Chang's own scenery (one build, one question:
# does it look like Buriram?).  B1's chain (tools/chang/build_b1.sh) plus Aragón's scenery stages, adapted (lessons 24-29):
#   his buildings in the terrain (build_scenery_chang.sh: stands, pit building, gantry; cut where EA's garages and start
#   lights stand), his walls in the collision (build_walls_chang.sh) with EA's barriers on every wall (eabarriers.py),
#   EA's crowd in his stand tiers (crowd_seats.py), EA's trees at his tree positions (ea_trees.py), EA's start lights
#   hung from his gantry (functional.py), EA's podium north of his pit building (racescenes --podium-s).
# Run from the repo root:  sh tools/chang/build_b2.sh [tag]      (logs and outputs in work/, private)
set -e
TAG="${1:-b2}"
R="$PWD"
sh tools/chang/link_game_files.sh > /dev/null
. tools/chang/env.sh
export PYTHONPATH="$PYTHONPATH:$R/vendor/kuwait-f1-mod/tools/camtrack:$R/tools/chang/dubai:$R/vendor/kuwait-f1-mod/tools/telemetry:$R/vendor/kuwait-f1-mod/tools/audit/community/audit"
K="$PY $R/tools/chang/kmt_run.py"
W="$R/work/a1"
GD="$R/work/chang_v1/gamedata"
mkdir -p "$W"
rm -rf "${ERP_ZSTD_CACHE:?}"
log() { echo "[$(date +%H:%M:%S)] $*"; }

log "geometry"
$PY tools/chang/prepare_inputs.py third_party_private/chang work/inputs_v1 > "$W/prepare.log"
cp tracks/buriram/trackgen/chang.yaml work/inputs_v1/
rm -rf "${R:?}/work/chang_v1"
( cd vendor/kuwait-f1-mod/tools/package && $K trackgen.cli build --centerline "$R/work/inputs_v1/centerline.csv" \
    --config "$R/work/inputs_v1/chang.yaml" --out "$R/work/chang_v1" > "$W/trackgen.log" 2>&1 )
# EA's garage set paints every team's box: trackgen's own box marks are dropped (Aragón 0.51, the user's choice)
$PY tools/chang/visual/strip_objects.py "$R/work/chang_v1/Chang International_visual.obj" Pit_BoxMarks \
    > "$W/strip_boxmarks.log" || { cat "$W/strip_boxmarks.log"; exit 1; }

log "collision"
$PY - <<PY > "$W/collision.log"
from pathlib import Path
import sys; sys.path.insert(0, "$R/tools/chang"); import kmt_run; kmt_run.install()
from kuwaitpkg import aispline, collision
gd, out = Path("$GD"), Path("$W/track")
out.mkdir(parents=True, exist_ok=True)
aispline.write_aispline(gd, out, "buriram")
collision.run(Path("$R/work/chang_v1/Chang International_collision.obj"), Path("$W/collision_tg"), gamedata=gd,
              aispline_xml=out / "buriram_ai_track.aispline.xml", code="buriram")
PY
TRN0="$W/collision_tg/buriram_terrain.trn"     # trackgen's collision: the ground his buildings and walls stand on

# EA's garage set along the AC pit boxes: Mitja Bonca's boxes run s_pit 488-769 m, 10.4 m from the lane line from
# s_pit 518 to 680 (then 16.3 m: a second row); 11 garages at EA's 15 m pitch centred on that stretch
GAR_FIRST=525; GAR_PITCH=15; GAR_LAT=10.4
$PY tools/chang/garage_boxes.py "$GD" $GAR_FIRST $GAR_PITCH $GAR_LAT "$W/garage_boxes.json" > "$W/garage_boxes.log"

# the terrain stage's cut boxes: the garages' + his static start-light box (EA's working unit hangs in its place)
( cd vendor/kuwait-f1-mod/tools/package && $K functional cutbox "$GD" "$W/garage_boxes.json" "$W/terrain_cut_boxes.json" ) > "$W/terrain_cut.log"
log "terrain with Chang's buildings (private build; tools/chang/scenery/build_scenery_chang.sh)"
rm -rf "${W:?}/terrain"
SC_OBJ="$R/work/chang_v1/Chang International_visual.obj" SC_GD="$GD" SC_TRN="$TRN0" SC_CUT="$W/terrain_cut_boxes.json" \
    sh tools/chang/scenery/build_scenery_chang.sh "$W/terrain" || { tail -20 "$W/terrain/terrain.log"; exit 1; }
log "walls: his barriers into the collision (tools/chang/scenery/build_walls_chang.sh; fails over 1,000 cells)"
rm -rf "${W:?}/collision"
sh tools/chang/scenery/build_walls_chang.sh "$W/collision" "$R/work/chang_v1/Chang International_collision.obj" "$GD" "$TRN0" \
    "$W/track/buriram_ai_track.aispline.xml" "$W/terrain/align/drape.npz" "$W/garage_boxes.json" > "$W/walls.log" 2>&1 \
    || { tail -20 "$W/walls.log"; tail -20 "$W/collision/walls/"*.log; exit 1; }
TRN="$W/collision/buriram_terrain.trn"          # assemble_a1.py reads this path

log "lighting"
mkdir -p "$W/lighting"
$PY tools/chang/visual/ao_bake.py "$W/terrain/buriram_terrain.erp" "$W/lighting/ao_terrain.npz" "$W/lighting/ao_terrain.png" \
    > "$W/ao.log" 2>&1
export ARAGON_AO="$W/lighting/ao_terrain.npz"
# Bahrain's baked light list (Aragon's PLAN.md: "Bahrain's light list"; its one resource is ego_package/baked_light_list,
# no code in the name): a daylight track (lesson 14)
cp third_party_private/game/2025_asset_groups/environment_package/tracks/bahrain/bake/bahrain_light_list.bake.erp \
    "$W/lighting/buriram_light_list.bake.erp"
$PY tools/chang/daylight_lightmap.py "$GD" "$W/lighting/lights_none.json" buriram "$W/lighting" > /dev/null
( cd vendor/kuwait-f1-mod/tools/lighting && $PY world_lightmap.py ddgi --gamedata "$GD" \
    --lights "$W/lighting/lights_none.json" --code buriram --out "$W/lighting" > /dev/null )

log "assemble (test1)"
rm -rf "${W:?}/assembled"
( cd vendor/kuwait-f1-mod && $PY "$R/tools/chang/assemble_a1.py" "$W/assembled" > "$W/assemble.log" 2>&1 ) \
    || { tail -30 "$W/assemble.log"; exit 1; }

cd vendor/kuwait-f1-mod/tools/package
O="$R/work/kmt_out"
CKEY=$( (cat "$R/tools/chang/kmt_run.py"; ls -lL "$R/vendor/kuwait-f1-mod/game_files" 2>/dev/null) | sha256sum | cut -c1-20)
if [ "$(cat "$O/controls.key" 2>/dev/null)" = "$CKEY" ] && [ -f "$O/test_v5/G5_control/package/buriram.erp" ]; then
    A=""; G=""; G4=""; G5=""; log "Bahrain controls reused ($CKEY)"
else
    rm -f "$O/controls.key"; A="A,"; G="G,"; G4="G4,"; G5="G5,"
fi
for step in "bisect --out ../../out/test_v2 --only ${A}B --no-validate" "route3 --out ../../out/test_v3 --only ${G}H --no-validate" \
            "route4 --out ../../out/test_v4 --only ${G4}H4" "route5 --out ../../out/test_v5 --only ${G5}H5" \
            "route6 --out ../../out/test_v6 --only H6 --collision h5" "route7 --only H7a --collision h5" \
            "route9 --collision h5" "route11 --collision h5" "route12 --only e"; do
    m="${step%% *}"; log "$m"
    $K kuwaitpkg.$step > "$W/$m.log" 2>&1 || { tail -30 "$W/$m.log"; exit 1; }
    find "$O" -name "*_PRIVATE.zip" -delete
done
if [ -n "$A" ]; then echo "$CKEY" > "$O/controls.key"; fi

H="$W/h_$TAG"
rm -rf "${H:?}"; mkdir -p "$H"
run() { n="$1"; shift; log "$n"; "$@" > "$H/$n.log" 2>&1 || { tail -30 "$H/$n.log"; exit 1; }; }
run worlds $K kuwaitpkg.allworlds --base "$O/test_v12/H12e_kuwait/package" --db "$R/third_party_private/db/gamedatabases.2025.bin" \
    --out "$H/worlds" --tag "$TAG"
run regate $K kuwaitpkg.regate --base "$H/worlds/package" --out "$H/regate" --tag "$TAG"
run ts $PY "$R/tools/chang/ts_rebuild.py" "$H/regate/package" "$H/ts"
run tsreach $K kuwaitpkg.tsreach --base "$H/ts" --out "$H/tsreach" --tag "$TAG" --centerline "$GD/centerline.csv"

# the pit wall's lane-side face (trackgen's COL_PitWall), read by f1garages and racescenes
run pitwall $PY "$R/tools/chang/pit_wall_csv.py" "$R/work/chang_v1/Chang International_collision.obj" "$GD" "$W/pit_wall_follow.csv"
run garages $K kuwaitpkg.f1garages --base "$H/tsreach/package" --gamedata "$GD" --gamedata-out "$H/gamedata_garages" \
    --out "$H/garages" --tag "$TAG" --first-s $GAR_FIRST --pitch $GAR_PITCH --box-lat $GAR_LAT \
    --pit-wall-csv "$W/pit_wall_follow.csv"
cmp -s "$H/garages/garage_boxes.json" "$W/garage_boxes.json" || { echo "garage boxes differ from the terrain's"; exit 1; }
cp "$H/gamedata_garages/pit_boxes.csv" "$GD/pit_boxes.csv"

log "cameras and track info"
( cd ../camtrack && for c in cameras trackinfo; do $K camtrack.build $c --out ../../out/${c}_v1 > "$H/camtrack_$c.log" 2>&1 || { tail -20 "$H/camtrack_$c.log"; exit 1; }; done )
run full $K kuwaitpkg.full --base "$H/garages/package" --out "$H/full" --no-scenery --cameras --trackinfo --event-graph bahrain

# EA's podium north of his pit building (lesson 29): his building runs s_pit 434-707 on the garage side (B1's spot, 460.8
# at 15.15 m, is inside it); 405-432 is clear between it and the track's outer fence
PODIUM_S=418.0
run racescenes $K kuwaitpkg.racescenes --base "$H/full/package" --gamedata "$GD" --collision "$TRN" --pit-wall-csv "$W/pit_wall_follow.csv" \
    --podium-s "$PODIUM_S" --podium-face 20.0 --out "$H/racescenes" --tag "$TAG"
run trackside $K kuwaitpkg.trackside --base "$H/racescenes/package" --gamedata "$GD" --collision "$TRN" \
    --terrain-erp "$W/terrain/buriram_terrain.erp" --config "$R/tracks/buriram/trackside.json" \
    --out "$H/trackside" --tag "$TAG"
prev="$H/trackside/package"
for d in worlds regate tsreach garages full racescenes; do rm -rf "${H:?}/${d:?}/package"; done
next_stage() { old="$prev"; prev="$1"; case "$old" in "$H"/*/package) [ "$old" != "$prev" ] && rm -rf "${old:?}" ;; esac; return 0; }
for m in stocklayers camfix introcams pittriggers introflag wallscenes; do
    run $m $K kuwaitpkg.$m --base "$prev" --out "$H/$m" --tag "$TAG"
    next_stage "$H/$m/package"
done
# after camfix / introcams, which re-place the spectator cameras (lesson 18): spectator cameras mirrored across pit box 2 (Chang's pit set is mirrored from Bahrain's, as Aragon's; lesson 18) and the
# F1Garage placements turned along the lane's travel (Aragon 0.44)
run specfix env PYTHONPATH="$PYTHONPATH:$R/vendor/kuwait-f1-mod/tools/camtrack" $PY "$R/tools/chang/specfix.py" "$prev" "$H/specfix/package"
next_stage "$H/specfix/package"
run crowd $K crowd_seats "$prev" "$GD" "$H/crowd/package"; next_stage "$H/crowd/package"
run ambience $K kuwaitpkg.ambience --base "$prev" --out "$H/ambience" --tag "$TAG"; next_stage "$H/ambience/package"
run myteamslots $K kuwaitpkg.myteamslots --base "$prev" \
    --bahrain-myteam "$R/third_party_private/game/2025_asset_groups/environment_package/tracks/bahrain/wep/bahrain_f1_26_myteam.erp" \
    --collision "$TRN" --out "$H/myteamslots" --tag "$TAG"; next_stage "$H/myteamslots/package"

log "AI pace (EA car model, own line, timing-line re-time, EA braking, race build, ERS)"
( cd "$R" && PACE_WORK="$H/pace" PACE_SEED="$R/work/pace" sh tools/chang/pace/run_pace.sh "$prev" > "$H/pace.log" 2>&1 ) \
    || { tail -30 "$H/pace.log"; exit 1; }
grep -E "^\| ai\.|origin|worst" "$H/pace.log" || true
next_stage "$H/pace/race/package"
# no brake line where the records brake and no curve limits (EA: 1 of 382); B1's T5 and T8 had one (lesson 31)
( cd "$R/vendor/kuwait-f1-mod/tools/package" && PACE_WORK="$H/pace" $PY "$R/tools/chang/pace/brakeline_fix.py" "$prev" \
    "$H/brakelines/package" ) > "$H/brakelines.log" 2>&1 || { tail -20 "$H/brakelines.log"; exit 1; }
tail -1 "$H/brakelines.log" | cut -c1-300; next_stage "$H/brakelines/package"
# no corner zone that ends before its corner (EA: 47-153 m after its last brake line); B2's T4 zone ended on its line (lesson 34)
( cd "$R/vendor/kuwait-f1-mod/tools/package" && PACE_WORK="$H/pace" $PY "$R/tools/chang/pace/zone_end_fix.py" "$prev" \
    "$H/zones/package" ) > "$H/zones.log" 2>&1 || { tail -20 "$H/zones.log"; exit 1; }
tail -1 "$H/zones.log" | cut -c1-300; next_stage "$H/zones/package"
rm -rf "${H:?}/pace/base" "${H:?}/pace/r0" "${H:?}/pace/build" "${H:?}/pace/relined.erp"

run colourfix $K kuwaitpkg.colourfix --base "$prev" --out "$H/colourfix" --tag "$TAG"; next_stage "$H/colourfix/package"
run minimap $K kuwaitpkg.minimapfix --base "$prev" --out "$H/minimap" --tag "$TAG"; next_stage "$H/minimap/package"
[ -d "$R/work/data/ui_art" ] || $PY "$R/tools/chang/career/menu_art.py" make "$R/work/data/ui_art" > "$H/menu_art_make.log" 2>&1
run menu_art $PY "$R/tools/chang/career/menu_art.py" apply "$prev" "$R/work/data/ui_art" "$H/menu_art/package" --tag "$TAG"
next_stage "$H/menu_art/package"
run markupfix $K markupfix "$prev" "$GD" "$H/markupfix/package"; next_stage "$H/markupfix/package"
run pitmerge $K pit_merge "$prev" "$GD" "$H/pitmerge/package"; next_stage "$H/pitmerge/package"
run pitspace $K pit_space "$prev" "$GD" "$H/pitspace/package"; next_stage "$H/pitspace/package"
# the 80 km/h zone at Bahrain's distances from the boxes, the AI's pit pace driven again (lesson 32)
( cd "$R/vendor/kuwait-f1-mod/tools/package" && PACE_WORK="$H/pace" $PY "$R/tools/chang/pace/pit_limiter_ea.py" "$prev" \
    "$H/pitlimit/package" ) > "$H/pitlimit.log" 2>&1 || { tail -20 "$H/pitlimit.log"; exit 1; }
tail -1 "$H/pitlimit.log" | cut -c1-300; next_stage "$H/pitlimit/package"
run prune $K prune_aragon "$prev" "$H/prune/package"; next_stage "$H/prune/package"
# no pit building with a balcony in B1: the podium (racescenes: Bahrain's 3.9 m over the lane, 4.4 m over our ground)
# stands on EA's site cabin against the wall beside it (KMT H27's podiumbase), before functional turns its crowd (lesson 17);
# B2: no wall in the open spot north of his building, the cabin's back at racescenes' 20 m (lesson 33)
run podiumbase env CHANG_PODIUM_FACE_M=20.0 $K kuwaitpkg.podiumbase --base "$prev" --gamedata "$GD" --collision "$TRN" --out "$H/podiumbase" --tag "$TAG"
next_stage "$H/podiumbase/package"
run functional $K functional "$prev" "$GD" "$H/functional/package"; next_stage "$H/functional/package"
# EA's barriers on every collision wall: impact, debris fence, tyre stacks where his tyre walls are, pit wall (lesson 28)
run barriers $K eabarriers "$prev" "$GD" "$TRN" "$W/collision/walls/hybrid_collision.obj" "$R/third_party_private/chang" \
    "$H/barriers/package"; next_stage "$H/barriers/package"
run dress env CHANG_EA_TREES=1 $K kuwaitpkg.dressing --base "$prev" --gamedata "$GD" --collision "$TRN" --terrain-erp "$W/terrain/buriram_terrain.erp" \
    --out "$H/dress" --tag "$TAG"; next_stage "$H/dress/package"
# EA's trees at his tree positions (lesson 26)
run trees $K ea_trees "$prev" "$GD" "$R/third_party_private/chang" "$H/trees/package"; next_stage "$H/trees/package"
# the trees a car can drive into (lint's own test: inside the track-space, nothing in between) are dropped (lesson 21)
run trees_ts $K trees_trackspace "$prev" "$GD" "$H/trees_ts/package"; next_stage "$H/trees_ts/package"
run boards $K kuwaitpkg.brakeboards --base "$prev" --gamedata "$GD" --collision "$TRN" --out "$H/boards" --tag "$TAG" \
    --corners T1:pzero,T2:dhl,T3:louis_vuitton,T11:gulf_air; next_stage "$H/boards/package"
PYTHONPATH="$PYTHONPATH:$R/../Dubai-Autodrome/tools/dubai" run seat $K seat_fix "$prev" "$GD" "$H/seat/package" speedtrees
next_stage "$H/seat/package"
# sound after the trees: soundzones' ambient counts the speedtrees layer that dressing places (lesson 15)
run sound $K kuwaitpkg.soundzones --base "$prev" --gamedata "$GD" --out "$H/sound" --tag "$TAG"; next_stage "$H/sound/package"

log "manifest: Chang's values (database values judged against EA's, tools/chang/career/chang_values.py)"
( cd "$R/vendor/kuwait-f1-mod/tools/package" && $PY "$R/tools/chang/career/chang_values.py" "$R/third_party_private/db/gamedatabases.2025.bin" \
    "$H/values" --pkg "$prev" ) > "$H/values.log" 2>&1 || { tail -20 "$H/values.log"; exit 1; }
$PY "$R/tools/chang/manifest_chang.py" "$prev" "$GD" > "$H/manifest.log"
$PY "$R/tools/chang/career/apply_manifest.py" "$prev" "$H/values/manifest_chang.json" \
    --db "$R/third_party_private/db/gamedatabases.2025.bin" >> "$H/manifest.log" 2>&1
$PY "$R/tools/chang/pace/ar_manifest.py" "$prev" "$H/pace" >> "$H/manifest.log"
$PY "$R/../Dubai-Autodrome/tools/dubai/crowd_colours.py" "$prev" "$H/pace/stockdb.json" silverstone >> "$H/manifest.log"

log "lint"
$K kuwaitpkg.lint --pkg "$prev" --gamedata "$GD" --out "$H/lint" > "$H/lint.log" 2>&1 || true
sed -n 3p "$H/lint/LINT.md"
grep -E "^\| [a-z]" "$H/lint/LINT.md" | grep -v "| PASS |" | cut -c1-200

log "gates (docs/CONSTITUTION.md section 10): a failed gate means no zip"
B="$R/third_party_private/game/2025_asset_groups/environment_package/tracks/bahrain"
G_FAIL=""
grep -E "^\| [a-z.]+ \| \*\*FAIL" "$H/lint/LINT.md" | grep -v "^| trackspace.overlap " > "$H/gate_lint.log" && G_FAIL="$G_FAIL lint"
# lesson 28: every collision wall drawn (B1 shipped invisible walls): a barrier layer with EA's pieces, listed by the world
$K barrier_gate "$prev" > "$H/gate_barriers.log" 2>&1 || G_FAIL="$G_FAIL barriers"
$K pace_gate "$prev/buriram.erp" "$R/tracks/buriram/ai_pace_reference.json" > "$H/gate_pace.log" 2>&1 || G_FAIL="$G_FAIL pace"
$K fom_gate "$prev/buriram.erp" > "$H/gate_fom.log" 2>&1 || G_FAIL="$G_FAIL fom"
$K pkg_audit "$prev" --bahrain "$B/bahrain_common.erp" --b2 "$R/vendor/kuwait-f1-mod/game_files/decoded/b2pkg" \
    --json "$H/pkg_audit.json" > "$H/gate_pkg.log" 2>&1 || G_FAIL="$G_FAIL pkg_audit"
( cd "$R/vendor/kuwait-f1-mod/tools/package" && PACE_WORK="$H/pace" $PY "$R/tools/chang/pace/brakeline_fix.py" "$prev" --check ) \
    > "$H/gate_brakelines.log" 2>&1 || G_FAIL="$G_FAIL brakelines"
( cd "$R/vendor/kuwait-f1-mod/tools/package" && PACE_WORK="$H/pace" $PY "$R/tools/chang/pace/zone_end_fix.py" "$prev" --check ) \
    > "$H/gate_zones.log" 2>&1 || G_FAIL="$G_FAIL zones"
( cd "$R/vendor/kuwait-f1-mod/tools/package" && PACE_WORK="$H/pace" $PY "$R/tools/chang/pace/pitloss.py" "$prev/buriram.erp" ) \
    > "$H/gate_pitloss.log" 2>&1
$PY -c "import re,sys; m=re.search(r'loss ([0-9.]+) s', open('$H/gate_pitloss.log').read()); sys.exit(0 if m and 12.4 <= float(m.group(1)) <= 28.4 else 1)" \
    || G_FAIL="$G_FAIL pitloss"
# lesson 33 (Dubai 118, 123): every garage -> box -> lane path and the AI pit route clear of collision walls (KMT pit_system)
PYTHONPATH="$PYTHONPATH:$R/../kuwait-f1-mod/tools/audit/community/audit" $K pit_system "$prev/buriram.erp" "$H/pit_system.json" \
    > "$H/gate_pit_system.log" 2>&1
$PY -c "import json,sys; d=json.load(open('$H/pit_system.json')); print('pit_system:', d['paths_checked'], 'paths,', len(d['paths_blocked']), 'blocked'); sys.exit(0 if d['paths_checked'] >= 25 and not d['paths_blocked'] else 1)" > "$H/gate_pitpaths.log" 2>&1 || G_FAIL="$G_FAIL pit_paths"
$K origin_test "chang=$prev/buriram.erp" > "$H/gate_origin.log" 2>&1
$PY -c "import re,sys; m=re.search(r'a line\+route: median +([-+0-9]+)', open('$H/gate_origin.log').read()); sys.exit(0 if m and abs(int(m.group(1))) <= 10 else 1)" \
    || G_FAIL="$G_FAIL origin"
cat "$H/gate_barriers.log" "$H/gate_pace.log" "$H/gate_fom.log"; tail -1 "$H/gate_pkg.log"; tail -1 "$H/gate_origin.log"
cut -c1-120 "$H/gate_brakelines.log" | tail -1; tail -1 "$H/gate_pitloss.log"; cat "$H/gate_pitpaths.log"
echo "$prev" > "$H/final_package.txt"
if [ -n "$G_FAIL" ]; then log "GATES FAILED:$G_FAIL (no zip)"; exit 1; fi
log "gates PASS"
ln -sfn "$H" "$W/h.new" && mv -T "$W/h.new" "$W/h"
log "done: $prev"
