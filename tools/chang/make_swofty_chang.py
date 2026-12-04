"""Chang International Circuit as a Swofty Launcher addon, under Chang's own code `buriram` (the user, 4 Dec 2026).

    python tools/chang/make_swofty_chang.py <package dir (manifest.json, buriram.erp, ui/...)> <out dir> <x.y.z> <README>
                                            [--db-sets]

Delhi's make_swofty_delhi.py (a new code too, D2/D3 raced at EA's level in the user's game), with Chang's names:
- the shape Dubai lesson 70 found loads (Kyalami's): x.y.z version, id `track.<name>`, minimal swofty.json, ops in
  assets/track.json, the package under track/;
- `track.add` (the package, activated from its manifest as EGO does);
- `lang.set` for Chang's own names and stats; the manifest's name overrides point at those keys.
Every value is a string (Dubai lesson 114).

`--db-sets` adds every Track-row value as a `db.set` on `tracks.Track[_metadata_=buriram]` (Dubai lesson 104). A new
code's row exists only after activation, and a db.set that matches no row fails Swofty's build, so it stays off until
`tools/chang/audit/opcheck.py` resolves each on the user's database (Delhi shipped without it). Trivia is left out: a
new code has no trivia row (Dubai lesson 70).
"""
import json
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TJ = Path(os.environ.get("TRACK_JSON") or ROOT / "tracks/buriram/track.json")
CFG = json.loads(TJ.read_text())
CODE = "buriram"
KEY = "lng_track_buriram_"
S, ST = CFG["menu"]["strings"], CFG["menu"]["stats"]
KM = float(ST["circuit_length"].split()[0])
TEXT = {"title": S["title"], "country": S["country_name"], "circuit": S["circuit"], "city": S["city_name"],
        "gp": S["gp_long_name"], "gp_short": S["gp_short_name"], "tla": S["acronym_name"],
        "stat_difficulty": CFG["menu"].get("difficulty", "Medium"), "aero_bias": CFG["menu"].get("aero_bias", "Medium"),
        "stat_laps": str(ST["num_laps"]), "stat_corners": str(ST["corners"]),
        "stat_length": f"{KM:.3f} km / {KM / 1.609344:.3f} miles",
        "stat_record": ST["lap_record"], "stat_record_holder": ST["lap_record_holder"]}
NAME_FIELDS = {"title": "title", "country_name": "country", "circuit": "circuit", "city_name": "city",
               "city_name_short": "city", "gp_long_name": "gp", "gp_long_name_multiline": "gp",
               "gp_long_name_multiline_previous": "gp", "gp_short_name": "gp_short", "acronym_name": "tla"}
STATS = {"TrackStats_0.SingleTrackStat_0.value": "stat_difficulty", "aero_bias": "aero_bias",
         "TrackStats_0.SingleTrackStat_1.value": "stat_laps", "TrackStats_0.SingleTrackStat_2.value": "stat_corners",
         "TrackStats_0.SingleTrackStat_3.value": "stat_length", "TrackStats_0.SingleTrackStat_4.value": "stat_record",
         "TrackStats_0.SingleTrackStat_5.value": "stat_record_holder"}
NAME = "Chang International Circuit"


def manifest(src, version):
    m = json.loads(json.dumps(src))
    m["version"] = version
    m["track_name"] = NAME
    act = m["activation"]
    for o in act.get("track_overrides", []):
        if o["path"] in NAME_FIELDS:
            o["value"] = KEY + NAME_FIELDS[o["path"]]
        elif o["path"] in STATS:
            o["value"] = KEY + STATS[o["path"]]
    for o in act.get("overrides", []):
        f = o["path"].removeprefix("TrackNameData_0.")
        if o["path"].startswith("TrackNameData_0.") and f in NAME_FIELDS:
            o["value"] = KEY + NAME_FIELDS[f]
    bad = [o for lst in ("overrides", "track_overrides") for o in act.get(lst, []) if not isinstance(o["value"], str)]
    if bad:
        raise SystemExit(f"non-string values (Swofty refuses them, Dubai lesson 114): {bad[:3]}")
    return m


def ops_for(m, db_sets):
    ops = [{"op": "track.add", "source": "track"}]
    ops += [{"op": "lang.set", "language": "*", "key": KEY + k, "value": v} for k, v in TEXT.items()]
    if db_sets:
        for o in m["activation"]["track_overrides"]:
            ops.append({"op": "db.set", "select": f"tracks.Track[_metadata_={CODE}]", "field": o["path"],
                        "value": o["value"]})
    return ops


def main(pkg, out, version, readme, *flags):
    pkg, out = Path(pkg), Path(out)
    src = json.loads((pkg / "manifest.json").read_text())
    if src["track_code"] != CODE:
        raise SystemExit(f"the package is {src['track_code']}: Chang ships under its own code, {CODE}")
    if not (version.count(".") == 2 and all(p.isdigit() for p in version.split("."))):
        raise SystemExit(f"version {version!r} is not x.y.z (Dubai lesson 70)")
    m = manifest(src, version)
    ops = ops_for(m, "--db-sets" in flags)
    sw = {"schema_version": 1, "id": "track.chang_international", "name": f"{NAME} (Buriram)", "version": version,
          "author": "Mitja Bonca (AC); EA-standard edition (private)", "compat": {"game": "f1_25"},
          "operations": {"assets": ["assets/track.json"]}}
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{NAME} - {version}_PRIVATE.swoftyaddon"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        z.writestr("swofty.json", json.dumps(sw, indent=2) + "\n")
        z.writestr("assets/track.json", json.dumps({"schema_version": 1, "ops": ops}, indent=2, ensure_ascii=False) + "\n")
        z.write(readme, "Chang_International_Circuit_README.txt")
        z.writestr("track/manifest.json", json.dumps(m, indent=1, ensure_ascii=False) + "\n")
        for f in sorted(pkg.rglob("*")):
            if f.is_file() and f.name != "manifest.json":
                z.write(f, "track/" + f.relative_to(pkg).as_posix())
    with zipfile.ZipFile(path) as t:
        if t.testzip() is not None:
            raise SystemExit("the addon fails its zip test")
    print(f"{path.name}: {path.stat().st_size:,} bytes, {len(ops)} ops")
    return path


if __name__ == "__main__":
    main(*sys.argv[1:])
