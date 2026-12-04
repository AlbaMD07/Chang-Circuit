#!/bin/sh
# Chang International Circuit, build B1: the track and its race logic at EA's standard, no AC scenery yet
# (one build, one question: does Chang load, drive and race like a stock track?).  Aragón's build_all.sh, adapted:
# the steps that import Fenryr's scenery (his ground, walls, trees, stands, huts, pit wall) are left out; they come
# back with Chang's own AC scenery in B2.
# Run from the repo root:  sh tools/chang/build_b1.sh [tag]      (logs and outputs in work/, private)
set -e
TAG="${1:-b1}"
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
collision.run(Path("$R/work/chang_v1/Chang International_collision.obj"), Path("$W/collision"), gamedata=gd,
              aispline_xml=out / "buriram_ai_track.aispline.xml", code="buriram")
PY
TRN="$W/collision/buriram_terrain.trn"

# EA's garage set along the AC pit boxes: Mitja Bonca's boxes run s_pit 488-769 m, 10.4 m from the lane line from
# s_pit 518 to 680 (then 16.3 m: a second row); 11 garages at EA's 15 m pitch centred on that stretch
GAR_FIRST=525; GAR_PITCH=15; GAR_LAT=10.4
$PY tools/chang/garage_boxes.py "$GD" $GAR_FIRST $GAR_PITCH $GAR_LAT "$W/garage_boxes.json" > "$W/garage_boxes.log"

log "terrain (trackgen's ground only: B1)"
# B1 has no AC scenery: Aragon's hooks for his scenery (keep-out, his soil as one ground, apron meeting his ground) are off
# and the apron is drawn in EA's grass (Buriram's green), not KMT's Kuwait sand (lesson 13)
export ARAGON_KEEPOUT=0 ARAGON_ONE_GROUND=1 CHANG_GRASS_GROUND=1 ARAGON_APRON_MEET=0
mkdir -p "$W/terrain"
( cd vendor/kuwait-f1-mod/tools/terraingen && $PY "$R/tools/chang/scenery/tg_run.py" terraingen build \
    --obj "$R/work/chang_v1/Chang International_visual.obj" --gamedata "$GD" --out "$W/terrain" \
    --cache "$R/work/scenery/cache" > "$W/terrain.log" 2>&1 ) || { tail -20 "$W/terrain.log"; exit 1; }
T_ERP=$(ls "$W"/terrain/*terrain*.erp | head -1)
$PY tools/chang/terrain_ns.py "$T_ERP" "$W/terrain/buriram_terrain_ns.erp" > "$W/terrain_ns.log"
mv "$W/terrain/buriram_terrain_ns.erp" "$W/terrain/buriram_terrain.erp"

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

PODIUM_S=$($PY -c "import csv; b=[float(r['s_pit']) for r in csv.DictReader(open('$GD/pit_boxes.csv'))]; print(round(min(b) - 64.9, 1))")
run racescenes $K kuwaitpkg.racescenes --base "$H/full/package" --gamedata "$GD" --collision "$TRN" --pit-wall-csv "$W/pit_wall_follow.csv" \
    --podium-s "$PODIUM_S" --podium-face 15.15 --out "$H/racescenes" --tag "$TAG"
run trackside $K kuwaitpkg.trackside --base "$H/racescenes/package" --gamedata "$GD" --collision "$TRN" \
    --terrain-erp "$W/terrain/buriram_terrain.erp" --config "$R/tracks/buriram/trackside.json" \
    --out "$H/trackside" --tag "$TAG"
prev="$H/trackside/package"
for d in worlds regate tsreach garages full racescenes trackside; do rm -rf "${H:?}/${d:?}/package"; done
next_stage() { old="$prev"; prev="$1"; case "$old" in "$H"/*/package) [ "$old" != "$prev" ] && rm -rf "${old:?}" ;; esac; return 0; }
for m in stocklayers camfix introcams pittriggers introflag wallscenes; do
    run $m $K kuwaitpkg.$m --base "$prev" --out "$H/$m" --tag "$TAG"
    next_stage "$H/$m/package"
done
# after camfix / introcams, which re-place the spectator cameras (lesson 18): spectator cameras mirrored across pit box 2 (Chang's pit set is mirrored from Bahrain's, as Aragon's; lesson 18) and the
# F1Garage placements turned along the lane's travel (Aragon 0.44)
run specfix env PYTHONPATH="$PYTHONPATH:$R/vendor/kuwait-f1-mod/tools/camtrack" $PY "$R/tools/chang/specfix.py" "$prev" "$H/specfix/package"
next_stage "$H/specfix/package"
run ambience $K kuwaitpkg.ambience --base "$prev" --out "$H/ambience" --tag "$TAG"; next_stage "$H/ambience/package"
run myteamslots $K kuwaitpkg.myteamslots --base "$prev" \
    --bahrain-myteam "$R/third_party_private/game/2025_asset_groups/environment_package/tracks/bahrain/wep/bahrain_f1_26_myteam.erp" \
    --collision "$TRN" --out "$H/myteamslots" --tag "$TAG"; next_stage "$H/myteamslots/package"

log "AI pace (EA car model, own line, timing-line re-time, EA braking, race build, ERS)"
( cd "$R" && PACE_WORK="$H/pace" PACE_SEED="$R/work/pace" sh tools/chang/pace/run_pace.sh "$prev" > "$H/pace.log" 2>&1 ) \
    || { tail -30 "$H/pace.log"; exit 1; }
grep -E "^\| ai\.|origin|worst" "$H/pace.log" || true
next_stage "$H/pace/race/package"
rm -rf "${H:?}/pace/base" "${H:?}/pace/r0" "${H:?}/pace/build" "${H:?}/pace/relined.erp"

run colourfix $K kuwaitpkg.colourfix --base "$prev" --out "$H/colourfix" --tag "$TAG"; next_stage "$H/colourfix/package"
run minimap $K kuwaitpkg.minimapfix --base "$prev" --out "$H/minimap" --tag "$TAG"; next_stage "$H/minimap/package"
[ -d "$R/work/data/ui_art" ] || $PY "$R/tools/chang/career/menu_art.py" make "$R/work/data/ui_art" > "$H/menu_art_make.log" 2>&1
run menu_art $PY "$R/tools/chang/career/menu_art.py" apply "$prev" "$R/work/data/ui_art" "$H/menu_art/package" --tag "$TAG"
next_stage "$H/menu_art/package"
run markupfix $K markupfix "$prev" "$GD" "$H/markupfix/package"; next_stage "$H/markupfix/package"
run pitmerge $K pit_merge "$prev" "$GD" "$H/pitmerge/package"; next_stage "$H/pitmerge/package"
run pitspace $K pit_space "$prev" "$GD" "$H/pitspace/package"; next_stage "$H/pitspace/package"
run prune $K prune_aragon "$prev" "$H/prune/package"; next_stage "$H/prune/package"
# no pit building with a balcony in B1: the podium (racescenes: Bahrain's 3.9 m over the lane, 4.4 m over our ground)
# stands on EA's site cabin against the wall beside it (KMT H27's podiumbase), before functional turns its crowd (lesson 17)
run podiumbase $K kuwaitpkg.podiumbase --base "$prev" --gamedata "$GD" --collision "$TRN" --out "$H/podiumbase" --tag "$TAG"
next_stage "$H/podiumbase/package"
run functional env CHANG_NO_GANTRY=1 $K functional "$prev" "$GD" "$H/functional/package"; next_stage "$H/functional/package"
run dress $K kuwaitpkg.dressing --base "$prev" --gamedata "$GD" --collision "$TRN" --terrain-erp "$W/terrain/buriram_terrain.erp" \
    --out "$H/dress" --tag "$TAG"; next_stage "$H/dress/package"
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
$K pace_gate "$prev/buriram.erp" "$R/tracks/buriram/ai_pace_reference.json" > "$H/gate_pace.log" 2>&1 || G_FAIL="$G_FAIL pace"
$K fom_gate "$prev/buriram.erp" > "$H/gate_fom.log" 2>&1 || G_FAIL="$G_FAIL fom"
$K pkg_audit "$prev" --bahrain "$B/bahrain_common.erp" --b2 "$R/vendor/kuwait-f1-mod/game_files/decoded/b2pkg" \
    --json "$H/pkg_audit.json" > "$H/gate_pkg.log" 2>&1 || G_FAIL="$G_FAIL pkg_audit"
$K origin_test "chang=$prev/buriram.erp" > "$H/gate_origin.log" 2>&1
$PY -c "import re,sys; m=re.search(r'a line\+route: median +([-+0-9]+)', open('$H/gate_origin.log').read()); sys.exit(0 if m and abs(int(m.group(1))) <= 10 else 1)" \
    || G_FAIL="$G_FAIL origin"
cat "$H/gate_pace.log" "$H/gate_fom.log"; tail -1 "$H/gate_pkg.log"; tail -1 "$H/gate_origin.log"
echo "$prev" > "$H/final_package.txt"
if [ -n "$G_FAIL" ]; then log "GATES FAILED:$G_FAIL (no zip)"; exit 1; fi
log "gates PASS"
ln -sfn "$H" "$W/h.new" && mv -T "$W/h.new" "$W/h"
log "done: $prev"
