# Plan: Chang International Circuit (Buriram) in F1 25 with the 2026 season content

The base is Mitja Bonca's Assetto Corsa `chang` v0.82 (`source/SOURCE.md`). The method is Dubai's
(`docs/CONSTITUTION.md`, `docs/DUBAI_REPORT_LESSONS.md`), the closest sibling: an AC track to a Swofty addon.
Delhi's (`../Buddh-F1`) is the newest application of it and its `LESSONS_CHECKLIST.md` is worked down before every build.

## 0. Blocked: what the user provides

Decided 4 Dec: private use only, as Dubai; ship code `buriram`.

| item | how | why |
|---|---|---|
| Bahrain's track files, `gamedatabases.2025.bin`, EA's AI library | double-click `..\Dubai-Autodrome\tools\collect\COLLECT_FOR_DUBAI.bat` on the PC with F1 25 (same contents for Chang), upload the zip to Google Drive with "anyone with the link", send the link. An earlier `Dubai_game_files.zip` link works if the game hasn't been updated since | the clone base, every "same as stock" measurement, the AI car model and pace references, the code check |

## 1. Decisions (with recommendations)

| decision | recommendation | why |
|---|---|---|
| Layout | `circuit_gp` (4,561 m measured; real 4,554 m) | the only layout in the source |
| Code | **decided: `buriram`** (the user, 4 Dec: its own code, as Delhi); confirm free in the database | risk of KMT lesson 1 accepted; stock codes taken: `miami24` Dubai, `paul_ricard` Aragón, `imola24` Kuwait, `melbourne24` Mugello, `imola_prototype` Istanbul, `suzuka24` Autopolis, `delhi` Delhi |
| Donor | Bahrain | flat, clockwise, pits on the driver's right of the main straight like Chang; every KMT tool is built on it |
| Road | KMT's trackgen from the AC edges and heights | as Dubai |
| Flag | Thailand: five horizontal stripes red, white, blue (double height), white, red | flags the right way round |
| Kerbs, run-off paint | the AC textures as they are, or brighter | never desaturate |

## 2. Done offline (4 Dec)

`tools/chang/ac_to_traced_chang.py` (Dubai's, adapted to Chang's file names) → `data/traced/`:
4,560.7 m, clockwise, width p50 12.8 m, z 0.3–8.5 m, timing line 0.06 m from a centre point, 41 grid slots,
41 pit boxes, AI line 4,519 m, 11 corner complexes detected (`circuit_gp_meta.json`), layout plot
`circuit_gp_layout.png`. Source survey: `data/kn5survey.json`.

## 3. Then, Dubai's phases (CONSTITUTION Part II), each to its pass mark

1. Control build (Bahrain clone under the code), trackgen road with `SHRINK_M = 1.5`, collision from AC physics
   (no gravel physics in the source and no outer walls: both are audit items), AI spline, per-team AI tables
   (EA's car model, all seven tables, byte for byte). `kuwaitpkg.lint` clean.
2. Race like stock: `vporigin` (origin_test ±10 m), `pace_gate.py`, `cue_auto.py`, DRS zones (the source's two,
   checked against the real three), ERS (race cap 1.42 MJ/km = 6.48 MJ at 4.561 km), tyre wear, gear zones,
   track markup rebuilt on Chang's corners.
3. Look like the circuit: AC scenery, garages, crowd, cameras, Thai flag intro, minimap.
4. Every inherited database value set from Chang's own data (weather, date, crowd colours, pit loss, trivia).
5. Swofty addon only, `*_PRIVATE.zip`, split at 400 MiB with the manifest at the root, sha256 recorded,
   `copy /b` and `certutil` commands.

## 4. The build chain (4 Dec)

Aragón's chain (`../MotorLand-Aragon` at `3d2a3b6`: `tools/aragon`, `tracks/paul_ricard`) is staged unedited in
`work/aragon_chain/` (git-ignored). Each script comes into `tools/chang/` (and its data into `tracks/buriram/`) only
once it is adapted to Chang and checked, so nothing committed carries Aragón's values as Chang's. Done:
`prepare_inputs.py`, `ac_markers.py`, `tracks/buriram/trackgen/chang.yaml`. KMT's toolchain: `vendor/kuwait-f1-mod`
= KMT `d5e2433` (Aragón's pin), from `git archive` of the local KMT checkout.
