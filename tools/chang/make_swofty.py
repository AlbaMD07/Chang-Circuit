"""MotorLand Aragón as Swofty Launcher addons, from the same package as the EGO zip.

    python tools/chang/make_swofty.py <package dir (manifest.json, <code>.erp, ui/)> <out dir> <version> [--round <venue>]

Generalised from KMT's addons/kmt-swofty/make_addon.py (Swofty's "A track with its own name" layout):
  "MotorLand Aragon - <v>.swoftyaddon"   track.add (the package, activated as the EGO zip is), lang.set for the
                                         track's own names and stats (Swofty can add text; EGO can't), db.set for
                                         the career values in tracks/<code>/career.json when it exists
  "MotorLand Aragon Career Round - <v>.swoftyaddon"   only with --round <venue>: that career weekend races here

Names, stats and code come from track.json ($TRACK_JSON).  Don't enable the EGO zip and the Swofty addon at
the same time: the same track twice fails the build.
"""
from __future__ import annotations

import json
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TJ = Path(os.environ.get("TRACK_JSON") or ROOT / "tracks/buriram/track.json")
CFG = json.loads(TJ.read_text())
CODE = CFG["code"]
KEY = "lng_track_aragon_"
S, ST = CFG["menu"]["strings"], CFG["menu"]["stats"]
km = float(ST["circuit_length"].split()[0])
TEXT = {
    "title": S["title"], "country": S["country_name"], "circuit": S["circuit"], "city": S["city_name"],
    "gp": S["gp_long_name"], "gp_short": S["gp_short_name"], "tla": S["acronym_name"],
    "stat_difficulty": CFG["menu"].get("difficulty", "Medium"), "stat_laps": ST["num_laps"],
    "stat_corners": ST["corners"], "stat_length": f"{km:.3f} km / {km / 1.609344:.3f} miles",
    "stat_record": ST["lap_record"], "stat_record_holder": ST["lap_record_holder"],
    "aero_bias": CFG["menu"].get("aero_bias", "Medium"),
}
NAME_FIELDS = {"title": "title", "country_name": "country", "circuit": "circuit", "city_name": "city",
               "city_name_short": "city", "gp_long_name": "gp", "gp_long_name_multiline": "gp",
               "gp_long_name_multiline_previous": "gp", "gp_short_name": "gp_short", "acronym_name": "tla"}
STATS = {"TrackStats_0.SingleTrackStat_0.value": "stat_difficulty", "TrackStats_0.SingleTrackStat_1.value": "stat_laps",
         "TrackStats_0.SingleTrackStat_2.value": "stat_corners", "TrackStats_0.SingleTrackStat_3.value": "stat_length",
         "TrackStats_0.SingleTrackStat_4.value": "stat_record",
         "TrackStats_0.SingleTrackStat_5.value": "stat_record_holder", "aero_bias": "aero_bias"}


def career_ops() -> list[dict]:
    """tracks/<code>/career.json: {"<table path hash>": {"field": "value", ...}, ...} (filled once measured)."""
    p = TJ.parent / "career.json"
    if not p.exists():
        return []
    ops = []
    for h, fields in json.loads(p.read_text()).items():
        if h.startswith("_"):
            continue
        ops += [{"op": "db.set", "select": f"{{{h}}}[_metadata_={CODE}]", "field": f, "value": str(v)}
                for f, v in fields.items()]
    return ops


# Aragón's trivia (0.26.2): the user's database keeps EA's row for paul_ricard (TrackTriviaTrack_7: France's three
# track and four country lines), so the loading screen showed French trivia.  The rows exist, so they are set the way
# Kyalami's are (track_trivia...TrackTriviaTrivia[_metadata_=...].trivia); opcheck resolves each before shipping.
TRIVIA = [   # 3 about the circuit, 4 about the country, as every stock track's row
    ("TrackTrivia_8_1", "MotorLand Aragón opened in 2009 near Alcañiz, in the province of Teruel; its Grand Prix layout is 5.345 km long."),
    ("TrackTrivia_8_2", "Hermann Tilke designed the circuit, and Foster + Partners its buildings."),
    ("TrackTrivia_8_3", "MotorLand has hosted MotoGP's Aragón Grand Prix since 2010, as well as World Superbike rounds."),
    ("CountryTrivia_8_1", "Alcañiz raced on the streets of its Guadalope circuit for decades before MotorLand was built."),
    ("CountryTrivia_8_2", "Spain has held its Formula 1 Grand Prix at the Circuit de Barcelona-Catalunya since 1991."),
    ("CountryTrivia_8_3", "Fernando Alonso became Spain's first Formula 1 world champion in 2005, and won again in 2006."),
    ("CountryTrivia_8_4", "Zaragoza is the capital of Aragón; Madrid is Spain's capital and its largest city."),
]


def trivia_ops() -> list[dict]:
    ops = []
    for j, (row, line) in enumerate(TRIVIA, 1):
        key = f"{KEY}trivia_{j}"
        ops.append({"op": "lang.set", "language": "*", "key": key, "value": line})
        ops.append({"op": "db.set", "select": f"track_trivia.TrackTriviaTrack[_metadata_={CODE}].TrackTriviaTrivia[_metadata_={row}]",
                    "field": "trivia", "value": key})
    return ops


# Dubai lesson 75 (0.28): the same AI records ran 0.5-0.8 s a lap faster under Swofty than under EGO: the values a track
# sets in the database ride in the manifest's track_overrides, which Swofty may not apply as EGO does (leaving
# paul_ricard's own: Paul Ricard's difficulty table, lb_min_time, ERS, crowd colours...).  Rule: every value goes in both
# editions' own mechanism.  So each track override whose field paul_ricard's row already has is also a db.set (the row
# exists before activation; opcheck resolves every one).  Names and stats keep their own path above.
STOCKDB = ROOT / "work/pace/stockdb.json"


def mirror_ops(src: dict) -> list[dict]:
    row = json.loads(STOCKDB.read_text())[CODE]["track"]
    skip = set(NAME_FIELDS) | set(STATS)
    return [{"op": "db.set", "select": f"tracks.Track[_metadata_={CODE}]", "field": o["path"], "value": str(o["value"])}
            for o in src["activation"].get("track_overrides", []) if o["path"] in row and o["path"] not in skip]


def track_ops(src: dict | None = None) -> list[dict]:
    ops = [{"op": "track.add", "source": "track"}]
    ops += [{"op": "lang.set", "language": "*", "key": KEY + k, "value": v} for k, v in TEXT.items()]
    return ops + trivia_ops() + career_ops() + (mirror_ops(src) if src else [])


def manifest(src: dict, version: str) -> dict:
    m = json.loads(json.dumps(src))
    m["version"] = swofty_version(version)
    act = m["activation"]
    act.setdefault("track_overrides", [])
    for o in act["track_overrides"]:
        if o["path"] in NAME_FIELDS:
            o["value"] = KEY + NAME_FIELDS[o["path"]]
    have = {o["path"] for o in act["track_overrides"]}
    act["track_overrides"] += [{"path": p, "value": KEY + k} for p, k in STATS.items() if p not in have]
    for o in act.get("overrides", []):
        f = o["path"].removeprefix("TrackNameData_0.")
        if o["path"].startswith("TrackNameData_0.") and f in NAME_FIELDS:
            o["value"] = KEY + NAME_FIELDS[f]
    return m


def swofty_version(v: str) -> str:
    """'0.26' -> '0.26.0': three numbers, as Kyalami's 0.55.0 (anything else is refused)."""
    parts = v.split(".")
    if not all(p.isdigit() for p in parts) or not 1 <= len(parts) <= 3:
        raise SystemExit(f"version {v!r}: Swofty needs numbers only (x.y.z)")
    return ".".join(parts + ["0"] * (3 - len(parts)))


def readme() -> str:
    """tracks/<code>/README_addon.md + a changelog: each build's question (builds/<v>/NOTES.md, its first paragraph)."""
    text = (TJ.parent / "README_addon.md").read_text()
    rows = []
    for d in sorted((ROOT / "builds").glob("0.*"), key=lambda p: [int(x) for x in p.name.split(".")]):
        n = d / "NOTES.md"
        if n.exists():
            para = n.read_text().split("\n\n")[1].replace("\n", " ").strip() if "\n\n" in n.read_text() else ""
            rows.append(f"- **{d.name}:** {para}")
    return text + "\n## Changelog\n\n" + "\n".join(reversed(rows)) + "\n"


def write_addon(path: Path, sw: dict, ops: list[dict], pkg: Path | None = None, man: dict | None = None) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        z.writestr("swofty.json", json.dumps(sw, indent=2) + "\n")
        z.writestr("assets/track.json", json.dumps({"schema_version": 1, "ops": ops}, indent=2) + "\n")
        if pkg is not None:                        # 0.26: a README travels inside (Dubai lesson 67; the audit, check 1)
            z.writestr("README.md", readme())
        if pkg is not None:
            z.writestr("track/manifest.json", json.dumps(man, indent=1) + "\n")
            for f in sorted(pkg.rglob("*")):
                if f.is_file() and f.name != "manifest.json":
                    z.write(f, "track/" + f.relative_to(pkg).as_posix())
    with zipfile.ZipFile(path) as t:
        bad = t.testzip()
    if bad:
        raise SystemExit(f"{path.name} fails its test at {bad}")


def main(argv) -> int:
    args = [a for a in argv if not a.startswith("--")]
    rnd = argv[argv.index("--round") + 1] if "--round" in argv else None
    if rnd in args:
        args.remove(rnd)
    pkg, out, version = Path(args[0]), Path(args[1]), args[2]
    src = json.loads((pkg / "manifest.json").read_text())
    if src["track_code"] != CODE:
        raise SystemExit(f"the package is {src['track_code']}, expected {CODE}")
    out.mkdir(parents=True, exist_ok=True)
    # Kyalami 0.55's shape (Dubai's G18 finding, 15 Nov: Dubai's G15-G17 addons errored in Swofty, Kyalami's works;
    # file by file the layout was the same, swofty.json and the steps were not): a numeric x.y.z version (launchers
    # read it strictly as numbers: "0.g17" and "0.26" are not), an id of the form track.<name>, the basic fields
    # only, every step on a row that exists (opcheck).  The private notice lives in the README.
    sv = swofty_version(version)
    common = {"schema_version": 1, "version": sv, "author": "MotorLand Aragon F1 mod (private)", "compat": {"game": "f1_25"}}
    sw = dict(common, id="track.motorland_aragon", name="MotorLand Aragon", operations={"assets": ["assets/track.json"]})
    made = [out / f"MotorLand Aragon - {version}.swoftyaddon"]
    write_addon(made[0], sw, track_ops(src), pkg, manifest(src, version))
    if rnd:
        sw2 = dict(common, id="track.motorland_aragon_career_round", name="MotorLand Aragon Career Round",
                   requires=[{"id": "track.motorland_aragon", "version": "*"}], load_after=["track.motorland_aragon"],
                   operations={"assets": ["assets/track.json"]})
        made.append(out / f"MotorLand Aragon Career Round - {version}.swoftyaddon")
        write_addon(made[1], sw2, [{"op": "db.set", "field": "track", "value": CODE,
                                    "select": f"schedule.activities.activity_race_weekend[_metadata_={rnd}]"}])
    for p in made:
        print(f"{p.name}: {p.stat().st_size / 2**20:.1f} MiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
