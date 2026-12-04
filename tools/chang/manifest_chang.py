"""Chang's own manifest (Aragón's manifest_aragon.py, adapted; the value notes below are Aragón's, the code Chang's): the KMT chain's route3 writes KMT's (name, length, corners, coordinates, fuel, laps,
daylight, weather, ERS points; review finding 2).  This rewrites every track-specific value for Aragón.

    python tools/chang/manifest_aragon.py <pkg dir> [gamedata]

Values and their sources:
  name, author, length 5,345 m, 18 corners (the user: car-layout numbering), 41.0783 N 0.2075 W     track.json, package.json (Fenryr's geotags)
  pitMirrored True        the user's database: True exactly where the pit lane is on the driver's left (Jeddah,
                          Montreal, Baku, Singapore, Austin, Interlagos, Las Vegas, Monaco), False on the right
                          (Bahrain, Abu Dhabi, Mexico); Aragón's is on the left
  laps                    F1 race: fewest laps over 305 km (58); F1 sprint ~100 km (19); F2 feature ~170 km (32),
                          sprint ~120 km (23): the distances KMT's own counts follow (55 / 18 / 31 / 22 at 5,609 m)
  fuel per lap            KMT's per-dataset values x 5,345 / 5,609 (fuel per km kept); provisional until the
                          career-data review
  overtake (ERS)          EA's rule (LESSONS_COMMUNITY_TRACKS §2): detection 3 m before the apex of the slow corner
                          onto the longest straight (T12 -> the back straight, ~1.2 km), activation 107 m after;
                          fractions of the geometry lap (the game measures our spline)
  daylight, weather       Alcañiz (semi-arid Ebro valley, races spring to autumn): provisional, documented here
  names                   EGO: the stock key lng_nationality_spanish on the Track row and TrackNameData_0 (the
                          Swofty addon repoints both at its own strings); acronym empty, as KMT's
  downforce / wear / type medium / Medium / Balanced: provisional (Aragón: long back straight and a twisty middle
                          sector), until the career-data review
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAME_KEY = "lng_nationality_thai"
NAME_FIELDS = ["title", "circuit", "country_name", "city_name", "city_name_short", "gp_long_name",
               "gp_long_name_multiline", "gp_long_name_multiline_previous", "gp_short_name", "acronym_name"]
OFFICIAL_M = 4554.0
KMT_M = 5609.0


def laps(km: float) -> int:
    return math.floor(km * 1000 / OFFICIAL_M) + 1


def main(argv) -> int:
    pk = Path(argv[1])
    gd = Path(argv[2]) if len(argv) > 2 else ROOT / "work/chang_v1/gamedata"
    tj = json.loads((ROOT / "tracks/buriram/track.json").read_text())
    m = json.loads((pk / "manifest.json").read_text())
    a = m["activation"]
    m["track_name"] = tj["name"]
    m["author_name"] = "Chang International Circuit F1 mod (private; from Mitja Bonca's AC track, personal use)"
    T = {
        "length_metres": "4554", "numberOfCorners": "12", "latitude": "14.96360", "longitude": "103.08470",
        "allow_night_start": "False", "has_radiance_bake": "False", "pitMirrored": "True",   # pit lane on the left
        "barometricReferencePressure": "1", "downForceLevel": "medium", "performance_type": "Balanced",
        "tyre_wear": "Medium",
        "Daylight_0.start": "06,10", "Daylight_0.end": "18,30",
        "Weather_0.clear": "0.55", "Weather_0.cloudy": "0.25", "Weather_0.overcast": "0.10",
        "Weather_0.light_rain": "0.07", "Weather_0.heavy_rain": "0.03",
        "Weather_0.temperature_min": "24", "Weather_0.temperature_max": "36",
    }
    k = OFFICIAL_M / KMT_M
    seen = set()
    for o in a["track_overrides"]:
        if o["path"] in T:
            o["value"] = T[o["path"]]
            seen.add(o["path"])
        elif o["path"] == "fuel_burn_per_lap":
            o["value"] = f"{float(o['value']) * k:.2f}"
        elif o["path"] in NAME_FIELDS:
            o["value"] = "" if o["path"] == "acronym_name" else NAME_KEY
            seen.add(o["path"])
    a["track_overrides"] += [{"path": p, "value": v} for p, v in T.items() if p not in seen]
    a["track_overrides"] += [{"path": f, "value": "" if f == "acronym_name" else NAME_KEY}
                             for f in NAME_FIELDS if f not in seen]
    f1, f1s, f2f, f2s = laps(305), laps(100), laps(170), laps(120)
    have_names = set()
    for o in a.get("overrides", []):
        p, ds = o["path"], o.get("datasets") or []
        if p.endswith("number_of_laps"):
            if any(d.startswith("f2") for d in ds):
                o["value"] = f"{f2f}, {f2s}, {f2s}" if ds == ["f2"] else f"{f2s}, {f2f}, 0"
            elif any(d.startswith("sprint") for d in ds):
                o["value"] = f"{f1s}, {f1}, {f1}"
            else:
                o["value"] = f"{f1}, {f1}, {f1}"
        elif p.endswith("fuel_burn_per_lap"):
            o["value"] = f"{float(o['value']) * k:.2f}"
        elif p.startswith("TrackNameData_0."):
            have_names.add(p)
    for f in NAME_FIELDS:
        p = f"TrackNameData_0.{f}"
        if p not in have_names:
            a.setdefault("overrides", []).append({"path": p, "value": "" if f == "acronym_name" else NAME_KEY})
    # overtake points by EA's rule
    rows = list(csv.DictReader(open(gd / "centerline.csv", newline="")))
    L = float(json.loads((gd / "track_data.json").read_text())["length_m"])
    corners = list(csv.DictReader(open(gd / "corners.csv", newline="")))
    ap = [float(c["apex_s"]) for c in corners]
    gaps = [((ap[(i + 1) % len(ap)] - ap[i]) % L, i) for i in range(len(ap))]
    _, i = max(gaps)                                   # the corner onto the longest straight
    det = (ap[i] - 3.0) % L
    act = (det + 107.0) % L
    m["ers"] = {"OverrideDetectionLapProgress": round(det / L, 4), "OverrideActivationLapProgress": round(act / L, 4)}
    (pk / "manifest.json").write_text(json.dumps(m, indent=1) + "\n")
    print(json.dumps({"track_name": m["track_name"], "laps": {"f1": f1, "f1_sprint": f1s, "f2_feature": f2f,
                      "f2_sprint": f2s}, "overtake_corner": corners[i]["label"], "detection_s": round(det, 1),
                      "activation_s": round(act, 1), "ers": m["ers"], "fuel_scale": round(k, 4)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
