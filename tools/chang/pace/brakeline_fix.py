"""Brake lines off the braking zones where no curve limits the speed (lesson 31: the AI off at T5).

    python brakeline_fix.py <package dir> <out package dir>      fix: move each such line back onto the straight
    python brakeline_fix.py <package dir> --check                gate: exit 1 if any line is still in one

The user's B1 race: every AI car went into T5 too fast and off to the right (the outside). On EA's 28 tracks, 345 of
382 track brake lines stand where a curve limits the speed (the AI cornering table's speed for the line's radius there
is within 1.10x of the pace record's), 24 on straights, 12 on exits, and 1 where the records brake and no curve limits.
Every one of the 20 EA lines that stands in a braking zone with a 40 km/h drop still to come is curve-limited
(0.87-1.07). Chang's seat_brakes (ar_build) had put the lines with no apex of their own on the tightest gate within 3
of Bahrain's place: lines 30 (80 m before T5's apex, records 253 km/h, the curve allows 331: 1.31) and 60 (68 m before
T8's, 283 / 360: 1.27), the only two such lines. T5's is the worse (the larger drop after it), and T5 is where the
user saw the AI go off.

Each such line goes back gate by gate to the first gate where the records are not braking (EA's 'straight' kind), at
least MIN_GAP_GATES after the line before it; the corner zones are kept and stretched to take it (ar_build.keep_zones).
Its id, and so its per-team settings, stay; the gates, routes and records are untouched.

The records' x (route m from the timing line) is put on the gates' route s by cross-correlating the McLaren top-step
record's speed with the AI line's radius (Chang B1: 14 m against vp_origin's 17 m)."""
import copy
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("PACE_WORK", str(Path(__file__).resolve().parents[3] / "work/pace_brakeline"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ar_build  # noqa: E402  (kmt_run's import hook, keep_zones)
from egoformats import bxml  # noqa: E402
from egoformats.erp import Erp  # noqa: E402
from egoformats.track import CODE  # noqa: E402
from kuwaitpkg import aigen as A, corneratlas as CA, reline as RL  # noqa: E402

CURVE_LIMITED = 1.10          # curve speed / record speed: EA's in-braking lines 0.87-1.07
BRAKING_KMH = 3.0             # the records lose more than this over +-6 m: braking
MIN_GAP_GATES = RL.MIN_GAP_GATES


def survey(res):
    doc = bxml.parse(next(r for r in res if r.type == "AISplineData").fragments[0].data())
    sp = A.load_spline(doc)
    L, mg = sp.main.L, sp.main.gates
    gs = dict(zip(mg, sp.main.s))
    ln = CA.line_of(sp)
    s, R = ln["s"], ln["R"]
    _, car = RL.car_envelope([r for r in res if RL.REF_TEAM in r.name])
    r = next(r for r in res if r.type == "VPTimes" and "f1_2026_vehicle_package/mclaren/" in r.name)
    recs = A.vpt_parse(r.fragments[0].data())[0]["recs"]
    top = [q for q in recs if abs(q["head"][6] - 1) < 1e-3 and q["head"][3] == 0 and q["head"][4] == 1] or recs
    t = np.array(min(top, key=lambda q: q["t"][-1])["t"])
    d = L / (len(t) - 1)
    v = d / np.diff(t) * 3.6
    xr = (np.arange(len(v)) + 0.5) * d
    grid = np.arange(0, L, 2.0)
    vg = np.interp(grid, xr, v, period=L)
    rg = np.sqrt(np.minimum(np.interp(grid, s, R, period=L), 2000))
    a, b = (vg - vg.mean()) / vg.std(), (rg - rg.mean()) / rg.std()
    off = float(grid[int(np.argmax(np.fft.irfft(np.fft.rfft(b) * np.conj(np.fft.rfft(a)), n=len(a))))])
    V = lambda q: float(np.interp((q - off) % L, xr, v, period=L))                       # noqa: E731

    def vcurv(rad):
        vv = np.linspace(10, 100, 400)
        ok = vv ** 2 <= np.interp(vv, car.v, car.lat) * rad
        return float(vv[ok].max() * 3.6) if ok.any() else 36.0

    def kind(g):
        sa = gs[g]
        va, dec = V(sa), V(sa - 6) - V(sa + 6)
        rmin = min(float(np.interp((sa + q) % L, s, R, period=L)) for q in np.arange(-10, 12, 2))
        ratio = vcurv(rmin) / va
        k = "curve" if ratio <= CURVE_LIMITED else "braking" if dec > BRAKING_KMH else "exit" if dec < -BRAKING_KMH \
            else "straight"
        return k, round(va), round(ratio, 2), dec
    return doc, sp, kind, off


def main(pkg, out):
    pkg = Path(pkg)
    e = Erp.read(pkg / f"{CODE}.erp")
    res = e.resources
    doc, sp, kind, off = survey(res)
    mg = sp.main.gates
    N = len(mg)
    track = sorted((mg.index(g), b) for b, g in sp.brake if b < 900 and g in mg)
    bad = [(j, b) for j, b in track if kind(mg[j])[0] == "braking"]
    rep = {"records_offset_m": round(off), "lines": {b: kind(mg[j])[:3] for j, b in track}, "moved": []}
    if out == "--check":
        print(json.dumps({"fail" if bad else "pass": [b for _, b in bad], **rep}, default=str))
        sys.exit(1 if bad else 0)
    pos = {b: j for j, b in track}
    order = [b for _, b in track]
    for j, b in bad:
        prev = pos[order[order.index(b) - 1]]
        k = j
        while kind(mg[k % N])[0] == "braking":
            k -= 1
            if (k - prev) % N < MIN_GAP_GATES:
                raise SystemExit(f"line {b}: no gate before its braking zone clear of line {order[order.index(b) - 1]}")
        pos[b] = k % N
        rep["moved"].append({"line": b, "from_gate": mg[j], "to_gate": mg[k % N], "gates_back": j - k,
                             "was": kind(mg[j])[:3], "now": kind(mg[k % N])[:3]})
    for el in doc.root.find("brake_lines").elements("brake_line"):
        b = int(el.get("id"))
        if b in pos:
            el.set("gate_id", str(mg[pos[b]]))
    doc, rep["zones"] = ar_build.keep_zones(doc)
    i = next(i for i, r in enumerate(res) if r.type == "AISplineData")
    res[i] = A.replace_data(res[i], [bxml.encode_stream(doc), bxml.string_stats(doc)])
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(pkg, out, ignore=shutil.ignore_patterns("*.erp"))
    e.write(out / f"{CODE}.erp")
    rep["after"] = {b: k for b, k in ((b, survey(Erp.read(out / f"{CODE}.erp").resources)[2](mg[pos[b]])[:3])
                                      for b in order)}
    (out.parent / "brakeline_fix.json").write_text(json.dumps(rep, indent=1, default=str))
    print(json.dumps({"moved": rep["moved"], "zones_stretched": rep["zones"]["zones_stretched"]}, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:])
