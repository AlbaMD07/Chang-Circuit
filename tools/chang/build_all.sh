#!/bin/sh
# MotorLand Aragón, the whole build from Fenryr's layout and the user's game files to a linted package.
# Run from the repo root:  sh tools/chang/build_all.sh [tag]      (logs and outputs in work/, private)
#
# Order (docs/PLAN.md §10-11): geometry -> trackgen -> collision -> terrain -> lighting -> KMT's assemble and
# routes 2-12 (the fixes that made KMT drive) -> worlds, regate, track space -> cameras and track info ->
# race scenes, trackside, stock layers, camera and scene fixes -> lint.  AI pace (needs the stock AI
# library) and the ship-code rename come after.
set -e
TAG="${1:-0.17}"
R="$PWD"
sh tools/chang/link_game_files.sh
. tools/chang/env.sh
export PYTHONPATH="$PYTHONPATH:$R/vendor/kuwait-f1-mod/tools/camtrack:$R/tools/chang/dubai:$R/vendor/kuwait-f1-mod/tools/telemetry:$R/vendor/kuwait-f1-mod/tools/audit/community/audit"
K="$PY $R/tools/chang/kmt_run.py"
W="$R/work/a1"
GD="$R/work/chang_v1/gamedata"
mkdir -p "$W"
# the zstd frame cache (env.sh) pays off within a build (route steps recompress the same AI tables); kept across
# builds it grew 5.5 GB in four and filled the disk mid-build (0.25): emptied at each start
rm -rf "${ERP_ZSTD_CACHE:?}"
log() { echo "[$(date +%H:%M:%S)] $*"; }

log "geometry"
$PY tools/chang/prepare_inputs.py third_party_private/chang work/inputs_v1 > "$W/prepare.log"
cp tracks/buriram/trackgen/aragon.yaml work/inputs_v1/
$PY tools/chang/trees_xz.py third_party_private/chang work/inputs_v1/trees_xz.json > "$W/trees_xz.log"   # 0.30: soundzones' trees
export ARAGON_TREES="$R/work/inputs_v1/trees_xz.json"
$PY tools/chang/visual/pit_wall_follow_ac.py third_party_private/chang work/inputs_v1/pit_lane.csv \
    work/inputs_v1/pit_wall_follow_ac_line.csv > "$W/pit_wall_follow_ac_line.log"   # Fenryr's pit wall face from his line
# 0.50 (the user: the teams' stands belong in the pit lane, in front of the pit wall, as at Bahrain): his AI line runs
# 2.8-3.7 m from his wall, so the line moves 2.5 m towards the garages along the wall (tools/chang/pit_shift.py; the
# garage-side edge, boxes and garages stay: GAR_LAT drops by as much), and his wall is measured again from it
mv work/inputs_v1/pit_lane.csv work/inputs_v1/pit_lane_ac.csv
$PY tools/chang/pit_shift.py work/inputs_v1/pit_lane_ac.csv work/inputs_v1/pit_wall_follow_ac_line.csv \
    work/inputs_v1/pit_lane.csv vendor/kuwait-f1-mod/tools/trackgen/trackgen/config.yaml tracks/buriram/trackgen/aragon.yaml \
    > "$W/pit_shift.log" || { cat "$W/pit_shift.log"; exit 1; }
$PY tools/chang/visual/pit_wall_follow_ac.py third_party_private/chang work/inputs_v1/pit_lane.csv \
    work/inputs_v1/pit_wall_follow.csv > "$W/pit_wall_follow.log"     # Fenryr's pit wall face (trackgen pit.wall_follow_csv)
rm -rf "${R:?}/work/chang_v1"
( cd vendor/kuwait-f1-mod/tools/package && $K trackgen.cli build --centerline "$R/work/inputs_v1/centerline.csv" --config "$R/work/inputs_v1/aragon.yaml" \
    --out "$R/work/chang_v1" > "$W/trackgen.log" 2>&1 )         # through kmt_run: the collision road (collision_rows.py)

log "drawn ground: the run-off in Fenryr's own shapes (step 2, 0.29; runoff_fenryr.py, trackgen's traced run-off; visual only)"
$PY tools/chang/scenery/runoff_fenryr.py third_party_private/chang work/inputs_v1/centerline.csv \
    work/inputs_v1/runoff_fenryr.geojson > "$W/runoff_fenryr.log"
cat tracks/buriram/trackgen/aragon.yaml tracks/buriram/trackgen/runoff_drawn.yaml > work/inputs_v1/aragon_drawn.yaml
rm -rf "${R:?}/work/chang_v1_drawn"
( cd vendor/kuwait-f1-mod/tools/package && $K trackgen.cli build --centerline "$R/work/inputs_v1/centerline.csv" \
    --config "$R/work/inputs_v1/aragon_drawn.yaml" --out "$R/work/chang_v1_drawn" > "$W/trackgen_drawn.log" 2>&1 )
export ARAGON_GRIP_POLY="$R/work/inputs_v1/runoff_fenryr.geojson"   # the collision's grip follows the drawing (build_collision.py)
export ARAGON_GRIP_PKG="$(ls -d "$R"/work/a1/h/*/package | tail -1)"   # the last good build's track space: build_collision's step probe
# 0.37: with work/a1/h dangling (its build deleted) this was empty and build_collision ran one pass, no step
# exclusion: 46 steps, lint FAIL.  Never delete the build work/a1/h points at; and stop here if it is gone
[ -n "$ARAGON_GRIP_PKG" ] || { echo "no last good build under work/a1/h (build_collision's step probe)" >&2; exit 1; }

log "ground onto Fenryr's (trackgen's off-road ground, barriers and signs moved by his ground - ours; tools/chang/visual/ground_ac.py)"
$PY tools/chang/visual/ground_ac.py "$R/work/chang_v1" "$R/third_party_private/chang" "$W/ground_ac.json" > "$W/ground_ac.log" 2>&1
$PY tools/chang/visual/ground_ac.py "$R/work/chang_v1_drawn" "$R/third_party_private/chang" "$W/ground_ac_drawn.json" \
    > "$W/ground_ac_drawn.log" 2>&1
# 0.29c: one ground: our drawn apron clipped out wherever he has ground (tools/chang/visual/apron_clip.py)
$PY tools/chang/visual/apron_clip.py "$R/work/chang_v1_drawn/Chang International_visual.obj" "$R/third_party_private/chang" \
    "$W/apron_clip.json" > "$W/apron_clip.log" 2>&1
# 0.51 (the user: the box markings should line up with the garages): EA's garage set paints every team's box (15 m
# apart); trackgen's own plain rectangles (11, 18 m apart) are dropped from the drawn ground (the user's choice)
$PY tools/chang/visual/strip_objects.py "$R/work/chang_v1_drawn/Chang International_visual.obj" Pit_BoxMarks \
    > "$W/strip_boxmarks.log" || { cat "$W/strip_boxmarks.log"; exit 1; }

log "collision"
$PY - <<PY > "$W/collision.log"
from pathlib import Path
import sys; sys.path.insert(0, "$R/tools/chang"); import kmt_run; kmt_run.install()
from kuwaitpkg import aispline, collision
collision.MAX_CELLS = 1100      # this TRN is only the ground the scenery and walls stand on; the shipped one (walls) keeps 1,000
gd, out = Path("$GD"), Path("$W/track")
out.mkdir(parents=True, exist_ok=True)
aispline.write_aispline(gd, out, "buriram")
collision.run(Path("$R/work/chang_v1/Chang International_collision.obj"), Path("$W/collision_tg"), gamedata=gd,
              aispline_xml=out / "buriram_ai_track.aispline.xml", code="buriram")
PY
TRN0="$W/collision_tg/buriram_terrain.trn"     # trackgen's collision: the ground the scenery and walls stand on

# EA's garage set along Fenryr's pit building: garage 1's box at GAR_FIRST m of pit lane, EA's pitch, the car stop
# GAR_LAT m from the lane line (where his pit boxes are).  The same boxes cut his building (terrain) and place the
# garages (f1garages, after the track space).
GAR_FIRST=405; GAR_PITCH=15; GAR_LAT=7.7      # 0.50: 10.2 - the pit line's 2.5 m shift (pit_shift.py): the same place
$PY tools/chang/garage_boxes.py "$GD" $GAR_FIRST $GAR_PITCH $GAR_LAT "$W/garage_boxes.json" > "$W/garage_boxes.log"

# 0.28: + Fenryr's static start-light box, where EA's working start lights hang (tools/chang/functional.py)
$PY tools/chang/functional.py cutbox "$GD" "$W/garage_boxes.json" "$W/terrain_cut_boxes.json" > "$W/terrain_cut.log"
log "terrain (with Fenryr's AC scenery, cut where the garages stand and at the start lights: private build)"
# 0.29b: one ground. Over our apron his ground was kept but sunk 0.2 m, and the apron's 31 m triangles meet his hills
# only at their corners: the two poked through each other in blobs (the ragged pale/brown patchwork).  Now his is drawn
# 0.15 m over ours there: his ground wherever he has one, ours only where he has none.
EA_BARRIERS=1 EA_DRESS=1 ARAGON_HIS_OVER_APRON_SINK_M=0.05 SC_CUT="$W/terrain_cut_boxes.json" SC_OBJ="$R/work/chang_v1_drawn/Chang International_visual.obj" SC_GD="$GD" SC_TRN="$TRN0" \
    sh tools/chang/scenery/build_scenery.sh "$W/terrain" drape > "$W/terrain_stage.log" 2>&1

log "barriers (Fenryr's walls into the collision: private build; fails over 1,000 cells)"
sh tools/chang/scenery/build_walls.sh "$W/collision" "$R/work/chang_v1/Chang International_collision.obj" \
    "$R/work/chang_v1/Chang International_visual.obj" "$GD" "$TRN0" "$W/track/buriram_ai_track.aispline.xml" \
    "$W/terrain/align/drape.npz" > "$W/walls.log" 2>&1
TRN="$W/collision/buriram_terrain.trn"          # assemble_a1.py reads this path

log "lighting (terrain AO from the terrain stage's mesh: EA-strength contact shading; tools/chang/visual/ao_bake.py)"
mkdir -p "$W/lighting"
$PY tools/chang/visual/ao_bake.py "$W/terrain/buriram_terrain.erp" "$W/lighting/ao_terrain.npz" "$W/lighting/ao_terrain.png" \
    > "$W/ao.log" 2>&1
export ARAGON_AO="$W/lighting/ao_terrain.npz"
$PY tools/chang/daylight_lightmap.py "$GD" "$W/lighting/lights_none.json" buriram "$W/lighting" > /dev/null
( cd vendor/kuwait-f1-mod/tools/lighting && $PY world_lightmap.py ddgi --gamedata "$GD" \
    --lights "$W/lighting/lights_none.json" --code buriram --out "$W/lighting" > /dev/null )

log "assemble (test1)"
rm -rf "${W:?}/assembled"
( cd vendor/kuwait-f1-mod && $PY "$R/tools/chang/assemble_a1.py" "$W/assembled" > "$W/assemble.log" 2>&1 )

cd vendor/kuwait-f1-mod/tools/package
O="$R/work/kmt_out"
# the Bahrain controls (A -> G -> G4 -> G5) feed nothing but route6's checks against G5 (per-team AI types and names)
# and hold no Aragon content: built again only when KMT's code, our hooks or the game files change (LESSONS §23)
CKEY=$( (git -C "$R/vendor/kuwait-f1-mod" rev-parse HEAD; cat "$R/tools/chang/kmt_run.py"; ls -lL "$R/vendor/kuwait-f1-mod/game_files" 2>/dev/null) \
        | sha256sum | cut -c1-20)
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
    $K kuwaitpkg.$step > "$W/$m.log" 2>&1
    find "$O" -name "*_PRIVATE.zip" -delete         # read only by the step's own validation: ~0.4 GB each, 13 of them
done
if [ -n "$A" ]; then echo "$CKEY" > "$O/controls.key"; fi

H="$W/h_$TAG"                    # each build its own folder; work/a1/h -> the newest that finished (agents read it)
rm -rf "${H:?}"; mkdir -p "$H"
log "worlds, regate, track space"
$K kuwaitpkg.allworlds --base "$O/test_v12/H12e_kuwait/package" --db "$R/third_party_private/db/gamedatabases.2025.bin" \
    --out "$H/worlds" --tag "$TAG" > "$H/worlds.log" 2>&1
$K kuwaitpkg.regate --base "$H/worlds/package" --out "$H/regate" --tag "$TAG" > "$H/regate.log" 2>&1
$PY "$R/tools/chang/ts_rebuild.py" "$H/regate/package" "$H/ts" > "$H/ts.log"
$K kuwaitpkg.tsreach --base "$H/ts" --out "$H/tsreach" --tag "$TAG" --centerline "$GD/centerline.csv" > "$H/tsreach.log" 2>&1

$PY "$R/tools/chang/pit_wall_csv.py" "$R/work/chang_v1/Chang International_collision.obj" "$GD" "$W/pit_wall_follow.csv" \
    > "$H/pitwall.log"
log "garages (EA's F1 garage set and every garage placement onto Aragón's pit building; KMT f1garages)"
$K kuwaitpkg.f1garages --base "$H/tsreach/package" --gamedata "$GD" --gamedata-out "$H/gamedata_garages" \
    --out "$H/garages" --tag "$TAG" --first-s $GAR_FIRST --pitch $GAR_PITCH --box-lat $GAR_LAT \
    --pit-wall-csv "$W/pit_wall_follow.csv" > "$H/garages.log" 2>&1
cmp -s "$H/garages/garage_boxes.json" "$W/garage_boxes.json" || { echo "garage boxes differ from the terrain's"; exit 1; }
cp "$H/gamedata_garages/pit_boxes.csv" "$GD/pit_boxes.csv"      # later stages read the moved pit boxes

log "cameras and track info"
( cd ../camtrack && for c in cameras trackinfo; do $K camtrack.build $c --out ../../out/${c}_v1 > "$H/camtrack_$c.log" 2>&1; done )
$K kuwaitpkg.full --base "$H/garages/package" --out "$H/full" --no-scenery --cameras --trackinfo --event-graph bahrain \
    > "$H/full.log" 2>&1

log "race scenes, trackside, stock layers, camera and scene fixes"
# 0.35: EA's podium set where Fenryr's podium is (his steps' centre: pit lane 341.0 m, 15.15 m to the garage side;
# measured in the package, docs/LESSONS_ARAGON.md §33); was pit box 1 - 86 m at 12.5 m: inside his building's face
PODIUM_S=$($PY -c "import csv; b=[float(r['s_pit']) for r in csv.DictReader(open('$GD/pit_boxes.csv'))]; print(round(min(b) - 64.9, 1))")
$K kuwaitpkg.racescenes --base "$H/full/package" --gamedata "$GD" --collision "$TRN" --pit-wall-csv "$W/pit_wall_follow.csv" \
    --podium-s "$PODIUM_S" --podium-face 15.15 --out "$H/racescenes" --tag "$TAG" > "$H/racescenes.log" 2>&1
ARAGON_TERRAIN_ERP="$W/terrain/buriram_terrain.erp" ARAGON_AC_WALLS="$W/collision/walls/ac_walls.obj" $K kuwaitpkg.trackside --base "$H/racescenes/package" --gamedata "$GD" --collision "$TRN" \
    --terrain-erp "$W/terrain/buriram_terrain.erp" --config "$R/tracks/buriram/trackside.json" \
    --out "$H/trackside" --tag "$TAG" > "$H/trackside.log" 2>&1
prev="$H/trackside/package"
# keep only the last good stage package (Dubai lesson 39; 0.26 filled the disk with 15 stage packages, ~7 GB):
# the packages before trackside are read by nothing after it, and each later stage's goes once the next one is written
for d in worlds regate tsreach garages full racescenes; do rm -rf "${H:?}/${d:?}/package"; done
next_stage() { old="$prev"; prev="$1"; case "$old" in "$H"/*/package) [ "$old" != "$prev" ] && rm -rf "${old:?}" ;; esac; return 0; }
for m in stocklayers camfix introcams pittriggers introflag wallscenes; do
    log "$m"
    $K kuwaitpkg.$m --base "$prev" --out "$H/$m" --tag "$TAG" > "$H/$m.log" 2>&1
    next_stage "$H/$m/package"
done

log "the stands: EA's crowd in Fenryr's seats (0.30, step 3; tools/chang/crowd_seats.py), then Bahrain's sound and effects layers and race director (KMT ambience)"
$K crowd_seats "$prev" "$GD" "$H/crowd/package" > "$H/crowd.log" 2>&1 || { tail -3 "$H/crowd.log"; exit 1; }
next_stage "$H/crowd/package"
$K kuwaitpkg.ambience --base "$prev" --out "$H/ambience" --tag "$TAG" > "$H/ambience.log" 2>&1
next_stage "$H/ambience/package"

log "myteamslots (2026 career: the 12th team's grid slots, garage, pit box; KMT H83)"
$K kuwaitpkg.myteamslots --base "$prev" \
    --bahrain-myteam "$R/third_party_private/game/2025_asset_groups/environment_package/tracks/bahrain/wep/bahrain_f1_26_myteam.erp" \
    --collision "$TRN" --out "$H/myteamslots" --tag "$TAG" > "$H/myteamslots.log" 2>&1
next_stage "$H/myteamslots/package"

log "AI pace (tools/chang/pace: EA car model, own line, timing-line re-time, EA braking, race build, ERS)"
( cd "$R" && PACE_WORK="$H/pace" PACE_SEED="$R/work/pace" sh tools/chang/pace/run_pace.sh "$prev" > "$H/pace.log" 2>&1 )
grep -E "^\| ai\.|origin|worst" "$H/pace.log" || true
next_stage "$H/pace/race/package"
rm -rf "${H:?}/pace/base" "${H:?}/pace/r0" "${H:?}/pace/build" "${H:?}/pace/relined.erp"
log "T8's second brake line (0.45; tools/chang/brake_insert.py: id 75 after 70, s 2,300, curvature x 0.92)"
$K brake_insert "$prev" "$GD" "$H/brakeins/package" 75:70:2300:0.92 > "$H/brakeins.log" 2>&1 || { tail -3 "$H/brakeins.log"; exit 1; }
next_stage "$H/brakeins/package"

log "the track's sound zones: ambient reverb and background, corner pass-bys, fence whooshes (0.30; KMT soundzones)"
$K kuwaitpkg.soundzones --base "$prev" --gamedata "$GD" --out "$H/sound" --tag "$TAG" > "$H/sound.log" 2>&1
next_stage "$H/sound/package"

log "colours: kerbs red / yellow and the edge band from track.json (Fenryr's render)"
$K kuwaitpkg.colourfix --base "$prev" --out "$H/colourfix" --tag "$TAG" > "$H/colourfix.log" 2>&1
next_stage "$H/colourfix/package"

log "minimap (clean band; straight-mode rulers on the x-mode textures only)"
$K kuwaitpkg.minimapfix --base "$prev" --out "$H/minimap" --tag "$TAG" > "$H/minimap.log" 2>&1
next_stage "$H/minimap/package"

log "menu art (Spain's flags; Fenryr's render: private)"
[ -d "$R/work/data/ui_art" ] || $PY "$R/tools/chang/career/menu_art.py" make "$R/work/data/ui_art" > "$H/menu_art_make.log" 2>&1
$PY "$R/tools/chang/career/menu_art.py" apply "$prev" "$R/work/data/ui_art" "$H/menu_art/package" --tag "$TAG" \
    > "$H/menu_art.log" 2>&1
next_stage "$H/menu_art/package"

log "spectator cameras mirrored across pit box 2 (Aragón's pit set is mirrored from Bahrain's)"
PYTHONPATH="$PYTHONPATH:$R/vendor/kuwait-f1-mod/tools/camtrack" $PY "$R/tools/chang/specfix.py" "$prev" "$H/specfix/package" \
    > "$H/specfix.log" 2>&1
next_stage "$H/specfix/package"

log "HUD markup to EA's convention: suggested gear 150 m before braking, no line-display zone across the line (gate)"
$K markupfix "$prev" "$GD" "$H/markupfix/package" > "$H/markupfix.log" 2>&1 || { tail -3 "$H/markupfix.log"; exit 1; }
next_stage "$H/markupfix/package"
log "the game hands the car back where the pit exit meets the track, as EA's Bahrain (0.41; tools/chang/pit_merge.py)"
$K pit_merge "$prev" "$GD" "$H/pitmerge/package" > "$H/pitmerge.log" 2>&1 || { tail -3 "$H/pitmerge.log"; exit 1; }
next_stage "$H/pitmerge/package"
log "the pit lane's track space and safety car as EA's Bahrain and Kyalami (0.47; tools/chang/pit_space.py)"
$K pit_space "$prev" "$GD" "$H/pitspace/package" > "$H/pitspace.log" 2>&1 || { tail -3 "$H/pitspace.log"; exit 1; }
next_stage "$H/pitspace/package"
log "dead weight out (Bahrain's crowd file, an unused texture; Dubai's prune_dead)"
$K prune_aragon "$prev" "$H/prune/package" > "$H/prune.log" 2>&1
next_stage "$H/prune/package"

log "EA's working start lights, pit-exit light and pit speed-limit signs (0.28; Dubai lesson 69's completeness audit)"
$K functional "$prev" "$GD" "$H/functional/package" > "$H/functional.log" 2>&1 || { tail -3 "$H/functional.log"; exit 1; }
next_stage "$H/functional/package"

log "EA's barriers on every collision wall: impact, debris fence, tyre stacks, pit wall (0.31, step 4a; tools/chang/eabarriers.py)"
$K eabarriers "$prev" "$GD" "$TRN" "$W/collision/walls/hybrid_collision.obj" "$R/third_party_private/chang" \
    "$H/barriers/package" > "$H/barriers.log" 2>&1 || { tail -3 "$H/barriers.log"; exit 1; }
next_stage "$H/barriers/package"

log "EA's dressing: pit kit, recovery vehicles by the marshal posts (KMT dressing, its own trees off), EA trees at Fenryr's (0.32, step 4b)"
$K kuwaitpkg.dressing --base "$prev" --gamedata "$GD" --collision "$TRN" --terrain-erp "$W/terrain/buriram_terrain.erp" \
    --out "$H/dress" --tag "$TAG" > "$H/dress.log" 2>&1 || { tail -3 "$H/dress.log"; exit 1; }
next_stage "$H/dress/package"
$K ea_trees "$prev" "$GD" "$R/third_party_private/chang" "$H/trees/package" > "$H/trees.log" 2>&1 || { tail -3 "$H/trees.log"; exit 1; }
next_stage "$H/trees/package"
log "EA's knock-over brake boards, 150 / 100 / 50 m before the heavy-braking corners (KMT brakeboards)"
$K kuwaitpkg.brakeboards --base "$prev" --gamedata "$GD" --collision "$TRN" --out "$H/boards" --tag "$TAG" \
    --corners T1:pzero,T5:dhl,T9:louis_vuitton,T13:gulf_air > "$H/boards.log" 2>&1 || { tail -3 "$H/boards.log"; exit 1; }
next_stage "$H/boards/package"
# trees on his slopes: a footprint corner stood up to 6 m over the falling ground (0.32: lint scene.seating 82 / 12);
# Dubai's seat_fix (never edited) moves each tree by lint's own gap, nothing else (Dubai lesson 71)
PYTHONPATH="$PYTHONPATH:$R/../Dubai-Autodrome/tools/dubai" $K seat_fix "$prev" "$GD" "$H/seat/package" speedtrees \
    > "$H/seat.log" 2>&1 || { tail -3 "$H/seat.log"; exit 1; }
next_stage "$H/seat/package"

log "manifest: Aragón's values (route3 wrote KMT's); then the database-checked values win where both set one"
$PY "$R/tools/chang/manifest_aragon.py" "$prev" "$GD" > "$H/manifest.log"
$PY "$R/tools/chang/career/apply_manifest.py" "$prev" "$R/tracks/buriram/manifest_aragon.json" \
    --db "$R/third_party_private/db/gamedatabases.2025.bin" >> "$H/manifest.log" 2>&1
$PY "$R/tools/chang/pace/ar_manifest.py" "$prev" "$H/pace" >> "$H/manifest.log"   # ERS block + difficulty slider
# 0.28: the crowd in EA's Spanish colours (catalunya's row: yellow, red; bias 0.8), Dubai's tool, never edited (lesson 69);
# was Paul Ricard's (blue, red, black)
$PY "$R/../Dubai-Autodrome/tools/dubai/crowd_colours.py" "$prev" "$R/work/pace/stockdb.json" catalunya >> "$H/manifest.log"

log "lint"
$K kuwaitpkg.lint --pkg "$prev" --gamedata "$GD" --out "$H/lint" > "$H/lint.log" 2>&1 || true
$PY "$R/tools/chang/ts_territory.py" "$prev" "$GD" > "$H/territory.log" 2>&1 || true
sed -n 3p "$H/lint/LINT.md"
grep -E "^\| [a-z]" "$H/lint/LINT.md" | grep -v "| PASS |" | cut -c1-200
cat "$H/territory.log"

log "gates (docs/CONSTITUTION.md section 10): a failed gate means no zip"
B="$R/third_party_private/game/2025_asset_groups/environment_package/tracks/bahrain"
G_FAIL=""
grep -E "^\| [a-z.]+ \| \*\*FAIL" "$H/lint/LINT.md" | grep -v "^| trackspace.overlap " > "$H/gate_lint.log" && G_FAIL="$G_FAIL lint"
$K pace_gate "$prev/buriram.erp" "$R/tracks/buriram/ai_pace_reference.json" > "$H/gate_pace.log" 2>&1 || G_FAIL="$G_FAIL pace"
$K fom_gate "$prev/buriram.erp" > "$H/gate_fom.log" 2>&1 || G_FAIL="$G_FAIL fom"   # 0.55, lesson 48: the generic car against McLaren
$K pkg_audit "$prev" --bahrain "$B/bahrain_common.erp" --b2 "$R/vendor/kuwait-f1-mod/game_files/decoded/b2pkg" \
    --json "$H/pkg_audit.json" > "$H/gate_pkg.log" 2>&1 || G_FAIL="$G_FAIL pkg_audit"
$K origin_test "aragon=$prev/buriram.erp" > "$H/gate_origin.log" 2>&1
$PY -c "import re,sys; m=re.search(r'a line\+route: median +([-+0-9]+)', open('$H/gate_origin.log').read()); sys.exit(0 if m and abs(int(m.group(1))) <= 10 else 1)" \
    || G_FAIL="$G_FAIL origin"
cat "$H/gate_pace.log" "$H/gate_fom.log"; tail -1 "$H/gate_pkg.log"; tail -1 "$H/gate_origin.log"
if [ -n "$G_FAIL" ]; then log "GATES FAILED:$G_FAIL (no zip)"; exit 1; fi
log "gates PASS (markup gate ran at its step)"
KEEP="$(dirname "$prev")/"                       # the final stage's folder (prev is <stage>/package)
for d in "$H"/*/; do                              # keep the final package and lint; stage copies are ~300 MB each
    case "$d" in "$KEEP"|"$H/lint/") ;; *) [ -d "$d/package" ] && rm -rf "${d:?}" ;; esac
done
[ -f "$prev/buriram.erp" ] || { echo "cleanup removed the final package: $prev"; exit 1; }
ln -sfn "$H" "$W/h.new" && mv -T "$W/h.new" "$W/h"   # repoint atomically, only after a finished build
log "done: $prev"
