# Source: Mitja Bonca's Chang International Circuit for Assetto Corsa

| | |
|---|---|
| File | `asw-chang-international-circuit-1.zip` (the user's Google Drive link, downloaded 4 Dec 2026) |
| Size, sha256 | 141,876,912 bytes; `fa6fe71e9bf8f6268447c118421ead659a4bf002732e292b0ce2bb349dcde26a` (`data/source.json`) |
| Track | `chang` v0.82 (12 May 2018, "WIP"), Mitja Bonca; one layout, `circuit_gp` |
| ui_track.json | 4,554 m, 8–14 m wide, 40 pit boxes, clockwise |

## Licence: read before anything is built

The readme says: *"IS NOT ALLOWED TO CHANGE THE CONTENT OF THE TRACK IN ANY KIND OF WAYS AND REPRODUCING IT FOR
OTHER PURPOSES AND GAMES PRIOR MY APPROVAL"* and *"DO NOT UPLOAD TO ANY WEBSITE"*. Aragón (Fenryr) and KMT
(Nukedrop) were built with the author's approval for the user's personal use. Chang has none recorded yet.

- The files, and everything made from them, stay out of git (`third_party_private/`, git-ignored).
- Only measurements, scripts and docs are committed (as Dubai, Delhi, Aragón).
- Builds containing his art are private (`*_PRIVATE.zip`), for the user's own use, never published.
- **The user's decision (4 Dec 2026): private use only, as Dubai.** No approval from Mitja Bonca is recorded;
  nothing made from his files is ever shared or published. Record his approval here if the user gets it.

## What is in it (`data/kn5survey.json`)

| kn5 | what | triangles |
|---|---|---|
| `chang.kn5` | visual track: road (13 `ROAD`), 12 `CURB`, `CONCRETEON/OFF`, `DRAIN`, `CARPET`, 1 `WALL` | 569,275 |
| `physical.kn5` | physics: 18 `ROAD`, 6 `RUNOFF`, 2 `PITLANE`, `CONCRETEON/OFF`, 5 `WALL` (1 material) | 440,113 |
| `layout_gp.kn5` | lines, signs; `AC_START_0..40`, `AC_PIT_0..40`, `AC_TIME_*`, `AC_HOTLAP_*` | 25,931 |
| `buildings.kn5` | pit building, stands, towers | 130,196 |
| `land.kn5` | terrain, physics `SAND`, `GRASS` | 111,574 |
| `crowds.kn5` | 3 crowd meshes | 9,227 |

Surfaces (`circuit_gp/data/surfaces.ini`): ROAD 0.99, PITLANE 0.97, CURB 0.92, RUNOFF 0.86 (invalid),
CONCRETEON 0.78 (valid), CONCRETEOFF 0.78, SAND 0.8, GRAVEL 0.76 (key defined, no mesh), DRAIN 0.7, CARPET 0.6.

The author's own list of what is missing (readme): "3d grass, drs zones, sections, grooves", and "there are no walls
from outside yet". `circuit_gp/data/side_*.csv` exist only as `old_side_*.csv` (checked: they lie on the physics road,
edge to nearest `ROAD` vertex p95 1.2 m, max 1.8 m; `data/traced/circuit_gp_layout.png`).
