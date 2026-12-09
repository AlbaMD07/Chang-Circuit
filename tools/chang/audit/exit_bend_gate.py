"""Gate (lesson 43): the pit limit (pit_lim_on) ends no earlier than EXIT_MARGIN_M past the last bend between the last
box and the player's hand-over (plr_pit_trgr's end); otherwise the AI and the auto-driven player reach a bend flat out.
    python exit_bend_gate.py <erp>"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from egoformats import bxml
from egoformats.erp import Erp
from kuwaitpkg.aigen import spline_fraction, ts_knots
from kuwaitpkg.pkgfmt import Pkg, get_path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pace"))
from exit_bend import EXIT_MARGIN_M, exit_bend_end  # noqa: E402

res = Erp.read(sys.argv[1]).resources
pk = ts_knots(bxml.parse(next(r for r in res if r.name.endswith("_ai_track.trackspacespline")).fragments[0].data()))["pit_1"]
Lp = sum(float(np.linalg.norm(np.subtract(a, b))) for a, b in zip(pk, pk[1:]))
tm = bxml.parse(next(r for r in res if r.name.endswith(".trackmarkup") or r.type == "TrackMarkup").fragments[0].data())
by = {m.get("Name"): m for m in tm.root.find("MarkupList").elements()}
boxes = []
for r in res:
    if r.name.endswith("vehicles.layer"):
        for it in get_path(Pkg.parse(r.fragments[0].data()).root, "instances").items:
            if "pitbox" in str(get_path(it, "name").value).lower():
                M = get_path(it, "overrides.WorldObject.transform").as_floats()
                boxes.append(spline_fraction(pk, np.array(M[12:15])) * Lp)
lim_end = float(by["pit_limiter_on"].get("End")) * Lp
hand = float(by["pit_trigger_player"].get("End")) * Lp
bend, deg = exit_bend_end(pk, max(boxes), hand)
ok = bend is None or lim_end >= bend + EXIT_MARGIN_M - 0.5
print(json.dumps({"last_box_m": round(max(boxes), 1), "limit_end_m": round(lim_end, 1), "bend_end_m": bend and round(bend, 1),
                  "bend_deg": round(deg, 1), "hand_over_m": round(hand, 1), "pass": ok}))
sys.exit(0 if ok else 1)
