"""The race AI slowed by its records' shape (the user, 9 Dec, 1.3.4: "The AI is still too op for 60 ... Bahrain set up
50-32 ... started P5 and only won by 5 seconds"; lesson 44).

What has moved the race AI (Dubai 121-127, KMT AI_BENCH): not the slider, lb_min_time, difficulty_ratio or the time
column; slowing the records only in corners barely did (Dubai 0.25.15: median +3.0%, race AI best +0.4%); records
reshaped as Kyalami's (Dubai 0.25.18: median +3.8%, race AI best +2.3%, a 12.7 s win at 60) did. Kyalami's records are
one trace x a constant; fitted as a car (Dubai's kyalami_method.fit_car, data/kyalami/implied_car.json), that trace is
EA's 2026 McLaren with 0.68-1.13 of its cornering grip, 0.34-0.60 of its acceleration and 0.60-0.95 of its braking:
near the limit at slow apexes, lazy on exits, soft on the brakes.

Here (Kyalami's files are not on this machine, so only the car carries over, not its brake-line tables or slider):
  1. that implied car is driven round Chang's own AI line (Dubai's qs, EA's tables from this package);
  2. it is placed on the records' grid at the offset that best matches the current top record (the records' origin, the
     timing line, stays: origin_test);
  3. every pace record of every team and package, the safety car's too (fom_gate: its braking onsets within 15 m of the
     McLaren's; left as they were, they came 20 m earlier), not the pit block: that trace is scaled to the
     record's own lap, and at each sample the record takes the SLOWER of it and its own speed (the min envelope), then is
     scaled so its lap is its old lap x (1 + GAIN). Kept: Chang's spread across conditions and difficulties, and Chang's
     own braking and apex speeds wherever they are the slower (the red braking cue is drawn from where the records put
     each corner's slowest point, Dubai lessons 46 and 63: the Kyalami trace alone carries slow apexes ~6 km/h faster and
     moved the red 10-27 m later at all six braking corners). Taken from Kyalami: its lazy exits and soft acceleration.

    python ai_shape.py <erp in> <erp out> <gain %> <report json>"""
import json
import sys
from pathlib import Path

import numpy as np

# kept as they were (route metres, the timing line's frame: cue_check's), with BLEND_M ramps: the hairpin's approach from
# its braking peak (route 1193, 296 km/h) to past its apex (1493): there the min envelope moved the red to 46 m after
# the human braking point (EA -38..-22, Chang before -30). The rest of the lap is slowed a little more to make up for it.
KEEP_ROUTE_M = [(1163.0, 1523.0)]
BLEND_M = 30.0
DUBAI = Path(__file__).resolve().parents[4] / "Dubai-Autodrome"
sys.path.insert(0, str(DUBAI / "tools" / "dubai"))
import kyalami_method as KM  # noqa: E402
import stock_cue as SC  # noqa: E402


def physical(T, ds, Tref):
    """Each record (rows of T, sample times) braking no harder than its own hardest and accelerating no harder than it
    itself does at that speed (Dubai's ai_corner_slow passes, vectorised over records): smooths the kept stretch's ramps
    (lint ai.pace: a +51 m/s2 step at the hairpin's ramp before this)."""
    vr = ds / np.maximum(np.diff(Tref, axis=1), 1e-6); er = vr * vr         # the limits: the old record's own
    brake = np.maximum(np.max((er[:, :-1] - er[:, 1:]) / ds, axis=1), 1e-6)
    v = ds / np.maximum(np.diff(T, axis=1), 1e-6); e = v * v
    nb = 41; top = np.maximum(v.max(axis=1), vr.max(axis=1)) + 1
    de = (er[:, 1:] - er[:, :-1]) / ds
    bi = np.clip((vr[:, :-1] / top[:, None] * (nb - 1)).astype(int), 0, nb - 1)
    acc = np.zeros((len(v), nb)); np.maximum.at(acc, (np.repeat(np.arange(len(v)), bi.shape[1]), bi.ravel()), de.ravel())
    acc = np.maximum.accumulate(acc[:, ::-1], axis=1)[:, ::-1]
    e2 = e.copy()
    for i in range(e2.shape[1] - 2, -1, -1):
        e2[:, i] = np.minimum(e2[:, i], e2[:, i + 1] + brake * ds)
    rows = np.arange(len(v))
    for i in range(e2.shape[1] - 1):
        j = np.clip((np.sqrt(e2[:, i]) / top * (nb - 1)).astype(int), 0, nb - 1)
        e2[:, i + 1] = np.minimum(e2[:, i + 1], e2[:, i] + np.maximum(acc[rows, j], 0.0) * ds)
    return T[:, :1] + np.c_[np.zeros(len(v)), np.cumsum(ds / np.sqrt(e2), axis=1)]


def main(src, dst, gain_pct, rep_f):
    from egoformats.erp import Erp
    from kuwaitpkg import aigen as A
    gain = float(gain_pct) / 100
    car = json.loads((DUBAI / "data" / "kyalami" / "implied_car.json").read_text())["implied_car"]
    assert np.allclose(np.array(car["knots_kmh"]) / 3.6, KM.KN, atol=0.1)
    E = Erp.read(src); res = list(E.resources)
    g = SC.envelope(res, KM.TEAM)
    p = np.r_[np.log(car["lat_x"]), np.log(car["acc_x"]), np.log(car["brk_x"]), np.log(car["top_kmh"] / 3.6 / g.v_max)]
    doc, sp, s, k = KM.track(res)
    L = sp.main.L
    V = KM.vpts(res)
    mc = A.vpt_parse(V[KM.TEAM.split("/")[0] + "/mclaren/mclaren.vp_times"][1].fragments[0].data())[0]["recs"]
    top = KM.top_index(mc)
    v_old = KM.rec_speed(mc[top]["t"], L)
    vline = KM.qs(g, k, float(s[1] - s[0]), *KM.tables(g, p))[0]
    off, corr = KM.align(v_old, L, s, vline)
    n = len(mc[top]["t"]); f = (np.arange(n - 1) + 0.5) / (n - 1)
    vref = np.interp((f * L + off) % L, s, vline)
    unit = np.r_[0.0, np.cumsum((L / (n - 1)) / vref)]; ref_lap = float(unit[-1]); unit /= ref_lap
    import vporigin
    O = vporigin.origin(res)
    route = ((np.arange(n - 1) + 0.5) * L / (n - 1) + O) % L
    w = np.zeros(n - 1)
    for a, b in KEEP_ROUTE_M:
        w = np.maximum(w, np.clip(np.minimum(route - (a - BLEND_M), (b + BLEND_M) - route) / BLEND_M, 0, 1))
    old_laps, new_laps, nrec = [], [], 0
    ds = L / (n - 1)
    for name, (i, r) in V.items():
        B = A.vpt_parse(r.fragments[0].data())
        T0 = np.stack([np.asarray(rec["t"], float) for rec in B[0]["recs"]])
        assert T0.shape[1] == n, name
        lap = T0[:, -1] - T0[:, 0]; target = lap * (1 + gain)
        d_old = np.diff(T0, axis=1)
        dt = np.maximum(d_old, np.diff(unit)[None, :] * lap[:, None])     # the slower of the two at every sample
        for _ in range(3):                                   # scale the rest to the lap, smooth, again
            c = (target - (w * d_old).sum(1)) / ((1 - w) * dt).sum(1)
            dt = w * d_old + (1 - w) * dt * c[:, None]       # the kept stretch as it was, the rest scaled to the lap
            T = physical(T0[:, :1] + np.c_[np.zeros(len(T0)), np.cumsum(dt, axis=1)], ds, T0)
            dt = np.diff(T, axis=1)
        for rec, t in zip(B[0]["recs"], T):
            rec["t"] = t
        if name == KM.TEAM.split("/")[0] + "/mclaren/mclaren.vp_times":
            v_new = KM.rec_speed(T[top], L)
        old_laps += lap.tolist(); new_laps += (T[:, -1] - T[:, 0]).tolist(); nrec += len(T)
        res[i] = A.replace_data(r, [A.vpt_build(B)] + [x.data() for x in r.fragments[1:]])
    o = Erp(E.version); o.resources = res; o.write(dst)
    rep = {"gain_pct": gain * 100, "records": nrec, "align_m": off, "align_corr": round(corr, 4),
           "implied_car_lap_on_chang_s": round(ref_lap, 3), "old_top_lap_s": round(float(mc[top]["t"][-1]), 3),
           "lap_gain_pct_range": [round(float(np.min(np.array(new_laps) / np.array(old_laps)) * 100 - 100), 2), round(float(np.max(np.array(new_laps) / np.array(old_laps)) * 100 - 100), 2)],
           "median_lap_s": [round(float(np.median(old_laps)), 3), round(float(np.median(new_laps)), 3)],
           "top_kmh_old_new": [round(float(v_old.max() * 3.6)), round(float(v_new.max() * 3.6))],
           "min_kmh_old_new": [round(float(v_old.min() * 3.6)), round(float(v_new.min() * 3.6))],
           "keep_route_m": KEEP_ROUTE_M, "shape": "min envelope of Chang's records and the implied car's trace", "speed_rms_kmh_vs_old_scaled": round(float(np.sqrt(np.mean((v_new - v_old / (1 + gain)) ** 2)) * 3.6), 1)}
    Path(rep_f).write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


if __name__ == "__main__":
    main(*sys.argv[1:])
