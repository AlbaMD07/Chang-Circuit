#!/bin/sh
# Aragón, the donor-independent stages: geometry -> trackgen -> track logic -> collision.
# Run from the repo root.  Reads third_party_private/chang (Fenryr, personal use); writes work/ (private).
set -e
. tools/chang/env.sh
$PY tools/chang/prepare_inputs.py third_party_private/chang work/inputs_v1
cp tracks/buriram/trackgen/aragon.yaml work/inputs_v1/
rm -rf work/chang_v1
$PY -m trackgen.cli build --centerline work/inputs_v1/centerline.csv --config work/inputs_v1/aragon.yaml --out work/chang_v1
$PY - <<'PY'
from pathlib import Path
from kuwaitpkg import aispline, collision, stockfiles
gd, out = Path("work/chang_v1/gamedata"), Path("work/a1/track")
out.mkdir(parents=True, exist_ok=True)
docs, rep = stockfiles.build(gd)                        # AI spline, track space, quadtree, markup
aispline.write_aispline(gd, out, "paul_ricard")
aispline.write_trackspacespline(gd, out, "paul_ricard")
collision.run(Path("work/chang_v1/Chang International_collision.obj"), Path("work/a1/collision"), gamedata=gd,
              aispline_xml=out / "paul_ricard_ai_track.aispline.xml", code="paul_ricard")
PY
