"""Corner zones that end before their corner (lesson 34: the user, B2: "AI cars going off ... taking turn 4 with too much
speed, worse if two cars are racing").

    python zone_end_fix.py <package dir> <out package dir>      fix
    python zone_end_fix.py <package dir> --check                gate: exit 1 if a zone still ends before its corner

The AI's corner zones (aispline corner_start_line .. corner_end_line) are where it drives a corner rather than a
straight. On EA's 28 tracks a zone ends 82 m after its last brake line (p10..p90 47..153: KMT corneratlas), past the
corner. Chang's zone 2 (route9's, kept by ar_build.keep_zones) ended ON brake line 20, 50 m before T4's slowest point,
so T4 (2,338-2,445 m) was in no zone: in the B2 race the AI arrived 20-45 km/h above its records and 4 of 53 laps left
the track on the outside 96 m past the apex (none at any other corner). KMT met the same at its T3 (test H56: a zone
ending on its brake line, "the AI was out of T3 at its apex and on the power").

Each zone whose end falls before the slowest point of the records after its last brake line (within SLOW_WINDOW_M,
and before the next zone's start: a corner there is that zone's)
gets the end KMT's aizones plans for that line (where the line opens past R_EXIT_M, 45-150 m after it), clamped short
of the next zone. Every other zone, the brake lines, records and per-team settings are untouched."""
import copy
import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brakeline_fix as BF  # noqa: E402  (kmt_run hook; survey: records on the gates' s)
from egoformats import bxml  # noqa: E402
from egoformats.erp import Erp  # noqa: E402
from egoformats.track import CODE  # noqa: E402
from kuwaitpkg import aigen as A, aizones as Z  # noqa: E402

SLOW_WINDOW_M = 200.0
BRAKING_KMH = BF.BRAKING_KMH


def plan(doc, V):
    sp = A.load_spline(doc)
    main, s, L = sp.main.gates, sp.main.s, sp.main.L
    gi = {g: i for i, g in enumerate(main)}
    n = len(main)
    R = Z.radii(np.array([sp.pos[g] for g in main])[:, [0, 2]])
    ends = {int(e.get("id")): e for e in doc.root.find("corner_end_lines").elements()}
    zs = sorted([[gi[int(c.get("gate_id"))], gi[int(ends[int(c.get("id"))].get("gate_id"))], int(c.get("id"))]
                 for c in doc.root.find("corner_start_lines").elements() if int(c.get("gate_id")) in gi])
    bl = sorted((gi[g], b) for b, g in sp.brake if b < 900 and g in gi)
    out = []
    for k, (a, b, cid) in enumerate(zs):
        mine = [(j, bid) for j, bid in bl if (j - a) % n <= (b - a) % n]
        if not mine:
            continue
        j, bid = mine[-1]
        nz = zs[(k + 1) % len(zs)][0]                  # the corner after the next zone's start is that zone's
        win = np.arange(0, min(SLOW_WINDOW_M, (s[nz] - s[j]) % L), 2.0)
        vw = [V(s[j] + w) for w in win]
        slow = float(win[int(np.argmin(vw))])
        if min(vw) > vw[-1] - BRAKING_KMH:              # still falling at the next zone: its corner, not this one's
            slow = 0.0
        end_m = (s[b] - s[j]) % L
        rec = {"zone": cid, "brake_line": bid, "end_after_line_m": round(end_m), "slowest_after_line_m": round(slow)}
        if end_m < slow:
            new = Z.plan_zones(s, R, [j], L)[0][1]
            if (nz - j) % n <= (new - j) % n:
                new = (nz - 1) % n
            rec["new_end_after_line_m"] = round((s[new] - s[j]) % L)
            rec["gate"] = [main[b], main[new]]
        out.append(rec)
    return out


def main(pkg, out):
    pkg = Path(pkg)
    e = Erp.read(pkg / f"{CODE}.erp")
    res = e.resources
    doc, sp, kind, off = BF.survey(res)
    # the records' speed on the gates' s (survey's V, rebuilt here: survey returns its classifier only)
    V = _speed(res, sp, off)
    rep = plan(doc, V)
    bad = [r for r in rep if "gate" in r]
    if out == "--check":
        print(json.dumps({"fail" if bad else "pass": [r["zone"] for r in bad], "zones": rep}))
        sys.exit(1 if bad else 0)
    doc = copy.deepcopy(doc)
    ce = {int(x.get("id")): x for x in doc.root.find("corner_end_lines").elements()}
    for r in bad:
        ce[r["zone"]].set("gate_id", str(r["gate"][1]))
    i = next(i for i, r in enumerate(res) if r.type == "AISplineData")
    res[i] = A.replace_data(res[i], [bxml.encode_stream(doc), bxml.string_stats(doc)])
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(pkg, out, ignore=shutil.ignore_patterns("*.erp"))
    e.write(out / f"{CODE}.erp")
    (out.parent / "zone_end_fix.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({"moved": bad}))


def _speed(res, sp, off):
    L = sp.main.L
    r = next(r for r in res if r.type == "VPTimes" and "f1_2026_vehicle_package/mclaren/" in r.name)
    recs = A.vpt_parse(r.fragments[0].data())[0]["recs"]
    top = [q for q in recs if abs(q["head"][6] - 1) < 1e-3 and q["head"][3] == 0 and q["head"][4] == 1] or recs
    t = np.array(min(top, key=lambda q: q["t"][-1])["t"])
    d = L / (len(t) - 1)
    v = d / np.diff(t) * 3.6
    xr = (np.arange(len(v)) + 0.5) * d
    return lambda q: float(np.interp((q - off) % L, xr, v, period=L))


if __name__ == "__main__":
    main(*sys.argv[1:])
