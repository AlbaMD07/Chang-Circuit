"""The pit-lane speed limit where EA puts it (lesson 32: the user, B1: "the pitlane ... takes too long").

    python pit_limiter_ea.py <package dir> <out package dir>

B1's pit stop cost 31.3 s against the main road between the branch and the rejoin (pitloss.py), above every EA track
(12.4-28.4 s, median 16.9; the pit lane alone 58.8 s against EA's longest 50.9). Chang's pit lane is long (1,573 m:
from before T12 round to the back straight after T1, as the real circuit), and KMT's markup put the 80 km/h limit
over 1,073 m of it: from 433 m before the first box to 505 m after the last. Bahrain's (EA's, the same pit set):
463 m, from 207 m before the first box to 98 m after the last.

Here the pit_1 zones that hang on the limit are laid out in metres from Chang's boxes with Bahrain's own distances:
the limit (pit_limiter_on), the entry zone and its on-screen prompt before it, the safety-car exemption at its start,
the player's pit trigger, the exit zone after it, and the pit-stop visibility (these three end no earlier than B1's:
the user said going in and out works). Nothing else in the markup moves (the
audio zones, the main-track safety-car and pit-yield zones). Then the AI's pit-lane pace records are driven again
along the pit route through the new limit, exactly as the pace chain does (ar_race step 4: KMT's pitpace, the kink
rule, the records read from the timing line), and the 910 line (the AI's 80 km/h line) moves with the limit's start."""
import json
import shutil
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ar_race  # noqa: E402  (ar_common's paths and hooks, race_build, pitpace)
from ar_race import A, PP, R6, RB, bxml  # noqa: E402
from egoformats.erp import Erp  # noqa: E402
from egoformats.track import CODE  # noqa: E402
from kuwaitpkg.pkgfmt import Pkg, get_path  # noqa: E402

# Bahrain's pit_1 markup (2025 files, bahrain_common.erp), metres from its first box (465 m) / last box (623 m)
BEFORE_FIRST = {"pit_limiter_on": 206.5, "pitlane_entry_zone": 304.1, "pitlane_entry_osd": 304.1,
                "pit_safety_car_exemption": 221.3, "pit_trigger_player": 211.1, "pitlane_visibility": 350.1}
AFTER_LAST = {"pit_limiter_on": 98.5, "pitlane_exit_zone": 368.3, "pit_trigger_player": 368.3,
              "pitlane_visibility": 319.4}


# the user, B1: "the pitlane works fine going in and out": these end where B1's did if that is later than Bahrain's
KEEP_END = ("pit_trigger_player", "pitlane_exit_zone", "pitlane_visibility")
# lesson 43 (the user, 1.3.3: out of the pits "I couldn't turn right ... all cars crashed headed straight into the wall"):
# Chang's exit road turns ~90 deg behind T1 (pit_1 s ~900-1000). With the limit ending 98 m after the last box (s 758),
# the AI and the game's auto-drive of the player floor it to ~220 km/h before the bend and go straight on (the AI brakes
# for brake lines, not for its pit block's speeds: KMT H38). B1's limit ran past the bend and the exit worked. So the
# limit ends no earlier than EXIT_MARGIN_M past the end of any bend between the last box and the player's hand-over.
from exit_bend import EXIT_MARGIN_M, exit_bend_end  # noqa: E402


def boxes_m(res, pk, Lp):
    from kuwaitpkg import layers as LY
    from kuwaitpkg.config import Schema
    Lr = Schema.load().section("layer") if hasattr(Schema, "load") else Schema().section("layer")
    K = Lr["kinds"]
    fr = []
    for r in res:
        if not r.name.endswith("vehicles.layer"):
            continue
        for it in get_path(Pkg.parse(r.fragments[0].data()).root, Lr["instances_key"]).items:
            k = LY._kind_of(get_path(it, "name").value, list(K.values()))
            if k and k[0] == K["pit_box"]:
                M = get_path(it, f"overrides.{Lr['world_object']}.{Lr['transform_key']}").value
                M = struct.unpack("<16f", M) if isinstance(M, (bytes, bytearray)) else M
                fr.append(A.spline_fraction(pk, np.array([M[12], M[13], M[14]])) * Lp)
    return min(fr), max(fr)


def main(pkg, out):
    pkg, out = Path(pkg), Path(out)
    e = Erp.read(pkg / f"{CODE}.erp")
    res = list(e.resources)
    import vporigin
    vporigin.install(res)
    pk = A.ts_knots(bxml.parse(next(r for r in res if r.name == R6.N_TS).fragments[0].data()))["pit"]
    Lp = sum(float(np.linalg.norm(np.subtract(a, b))) for a, b in zip(pk, pk[1:]))
    b0, b1 = boxes_m(res, pk, Lp)
    i_tm = next(i for i, r in enumerate(res) if r.name == R6.N_TM)
    tm = bxml.parse(res[i_tm].fragments[0].data())
    by = {m.get("Name"): m for m in tm.root.find("MarkupList").elements()}
    lim0, lim1 = b0 - BEFORE_FIRST["pit_limiter_on"], b1 + AFTER_LAST["pit_limiter_on"]
    s_hand = max(float(by["pit_trigger_player"].get("End")) * Lp, b1 + AFTER_LAST["pit_trigger_player"])
    bend_end, bend_deg = exit_bend_end(pk, b1, s_hand)
    exit_bend = {"bahrain_end_m": round(lim1, 1), "bend_end_m": bend_end and round(bend_end, 1), "bend_deg": round(bend_deg, 1)}
    if bend_end is not None:
        lim1 = max(lim1, bend_end + EXIT_MARGIN_M)
    exit_bend["limit_end_m"] = round(lim1, 1)
    want = {"pit_limiter_on": (lim0, lim1),
            "pitlane_entry_zone": (b0 - BEFORE_FIRST["pitlane_entry_zone"], lim0),
            "pitlane_entry_osd": (b0 - BEFORE_FIRST["pitlane_entry_osd"], lim0),
            "pit_safety_car_exemption": (b0 - BEFORE_FIRST["pit_safety_car_exemption"], lim0),
            "pit_trigger_player": (b0 - BEFORE_FIRST["pit_trigger_player"], b1 + AFTER_LAST["pit_trigger_player"]),
            "pitlane_exit_zone": (lim1, b1 + AFTER_LAST["pitlane_exit_zone"]),
            "pitlane_visibility": (b0 - BEFORE_FIRST["pitlane_visibility"], b1 + AFTER_LAST["pitlane_visibility"])}
    rep = {"pit_lane_m": round(Lp, 1), "boxes_m": [round(b0, 1), round(b1, 1)], "exit_bend": exit_bend, "zones_m_old_new": {}}
    for nm, (a, b) in want.items():
        m = by[nm]
        if m.get("SplineName") != "pit_1" or not 0 < a < b < Lp:
            raise SystemExit(f"{nm}: {a:.0f}-{b:.0f} m does not fit the {Lp:.0f} m pit lane")
        old = [round(float(m.get("Start")) * Lp, 1), round(float(m.get("End")) * Lp, 1)]
        if nm in KEEP_END:                     # never shorter than B1's: going in and out worked (the user)
            b = max(b, float(m.get("End")) * Lp)
        m.set("Start", f"{a / Lp:.5f}"); m.set("End", f"{b / Lp:.5f}")
        rep["zones_m_old_new"][nm] = [old, [round(a, 1), round(b, 1)]]
    res[i_tm] = A.replace_data(res[i_tm], [bxml.encode_stream(tm)] + [x.data() for x in res[i_tm].fragments[1:]])
    # the AI's pit pace, as ar_race step 4
    _sc = A.sample_counts
    n_pit = len(A.vpt_parse(next(r for r in res if r.type == "VPTimes" and r.name.startswith(R6.AI_PREF))
                            .fragments[0].data())[1]["recs"][0]["t"])
    A.sample_counts = lambda sp_, kn: (_sc(sp_, kn)[0], n_pit)
    base = list(res)
    res, prep = PP.rebuild(base)
    if not prep["910"]["kinks_deg"]:
        _drive = PP.drive
        PP.drive = lambda k, ds, car, cap, v0, v1, entry: _drive(k, ds, car, cap, v0, v1, 0)
        res, prep = PP.rebuild(base)
        PP.drive = _drive
        prep["kink_rule"] = "no kink: no speed-up limit"
    else:
        prep["kink_rule"] = f"kink {prep['910']['kinks_deg']}: no speeding up before the 910 line"
    A.sample_counts = _sc
    t = prep.pop("teams")
    prep["pit_s_old_new_median"] = [float(np.median([v["pit_s_old_new"][k] for v in t.values()])) for k in (0, 1)]
    prep["limiter_zone_kph"] = [min(v["limiter_zone_kph"][0] for v in t.values()),
                                max(v["limiter_zone_kph"][1] for v in t.values())]
    rep["pitpace"] = prep
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(pkg, out, ignore=shutil.ignore_patterns("*.erp"))
    o = Erp(e.version)
    o.resources = res
    o.write(out / f"{CODE}.erp")
    (out.parent / "pit_limiter_ea.json").write_text(json.dumps(rep, indent=1, default=float))
    print(json.dumps({k: rep[k] for k in ("pit_lane_m", "boxes_m", "exit_bend", "zones_m_old_new")}, default=float))
    print(json.dumps({k: prep[k] for k in ("910", "pit_s_old_new_median", "limiter_zone_kph", "kink_rule")}, default=float))


if __name__ == "__main__":
    main(*sys.argv[1:])
