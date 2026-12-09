# B4.1 (9 Dec 2026, B4 + the pit lane's track space)

B4.1 is B4's package with `pit_space.py` run again after B4's `tsreach` + `ts_span` (lesson 37). Only the track space
changes: the main list's volumes (164 -> 363, the ones beside the separated pit lane split into 5 m pieces) and the pit
list (157 volumes, garage side 30 m along the whole separated lane). Everything else is B4's, byte for byte.

## Gates (no zip unless all pass): `tools/chang/b41_patch.sh` -> `tools/chang/gates.sh`

| Gate | Result |
|---|---|
| lint | 19 pass, 1 warn (`visual.line_jogs`, as B4), 0 fail |
| barriers | 4,590 EA barrier pieces |
| `pace_gate` | PASS: -0.18% / +0.03% |
| spike, `fom_gate`, `pkg_audit` | PASS |
| `origin_test` | median -2 m |
| brake lines, corner zones | PASS |
| pit loss | 14.9 s |
| `pit_system` | 25 paths, 0 blocked |
| `lane_gate` (new) | main over the lane 0; lane asphalt in no list 0; every pit object pit-only |

## The pit-lane checklist (Aragón `PITLANE_CHECKLIST.md`, Brno 40-41, Dubai 115-130, KMT `PIT_SYSTEM.md`)

| Check | B3 (driven) | B4 | B4.1 |
|---|---|---|---|
| §1 main volumes over the lane, inside the walled stretch (`lane_gate`, both sides) | 10 samples, 0.6-0.9 m (s 1122-1142) | 665 samples: 0.5-1 m from `pit_1` along the boxes, over entry and exit | 0 (main absent from pit s 100-1160) |
| §1 lane asphalt in neither list (`lanecheck`, whole lane) | 13 samples (the pit wall's ends) | 11 | 0 |
| §1 every box, garage car, safety car in the pit list only (`pitvol`) | PASS | PASS | PASS |
| §1 run-off in no volume (lint `trackspace.reach`) | 160 m2 | 7 m2 | 6 m2 |
| §2 safety car | box row, 52 m past the last box, inside the limiter | same | same |
| §3 F1Garage facing (Bahrain +11.5°) | +11.4 to +11.7° | same | same |
| §3b garage mouths, every path (`pit_system`) | 25 clear | 25 clear | 25 clear |
| §4 / §4b entry: race road in a pit volume inside the entry zone (`entryroad`) | 0 m2 | 0 m2 | 0 m2 |
| §5 AI pit route | on `pit_1` (lateral 0.0) | same | same |
| §6 stands per mode, engineer on every stand (`pitwall_crew_check.py`) | | 10-12 stands per mode, every stand seated, every mode | same |
| §6 stand fronts from `pit_1` (Brno: >= 1.5 m), backs from the wall | | 1.59-1.91 m; Cadillac 1.42, Haas 1.46 (proposed); backs clear | same |
| §7 width (`pitmeasure`) | entry 7.9, boxes 27.8, exit 12.3 m; narrowest 5.1 m at the merge (Kyalami 7.5) | same | same |
