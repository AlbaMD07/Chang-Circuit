# B3 (4 Dec base B2 + two fixes, 5 Dec 2026)

B3 is B2's package with the corner-zone fix (lesson 34) and the terrain's layered faces separated (lesson 35). Every
B2 check that B3 does not touch stands as in `CHANG_B2_CHECKLIST.md`.

## Gates (no zip unless all pass): `tools/chang/b3_patch.sh`

| Gate | Result |
|---|---|
| lint | 17 pass, 2 warn (`trackspace.reach` 289 m2, `visual.line_jogs` 2 m), 1 fail excluded as B1/B2 (`trackspace.overlap`, 1 point) |
| barriers | 4,590 EA barrier pieces |
| `pace_gate` | PASS: -0.18% / +0.03% (records untouched) |
| spike, `fom_gate`, `pkg_audit` | PASS |
| `origin_test` | median -2 m |
| brake lines (lesson 31) | PASS |
| corner zones (new, lesson 34) | PASS: no zone ends before its corner (zone 2: 0 -> 142 m after line 20) |
| pit loss | 14.9 s |
| `pit_system` | 25 paths, 0 blocked |

## The two fixes, measured

| Check | B2 | B3 |
|---|---|---|
| AI off at turn 4 (user's race) | 4 of 53 laps | a race confirms |
| Layered faces, same facing (`layered_faces.py`) | 795 m2 (main building 741) | 201 m2 (137) |
| Layered faces, back to back | 3,503 m2 | 116 m2 |
| Pieces moved | - | median 4-5 cm; < 0.3 m everywhere but faces re-cut at the garage boxes |
| Crowd | 13,353 | 13,484 (the tiers moved: seated again) |
| `scene.seating` | 0 float, 0 sink | 0 float, 0 sink |
| AI difficulty, top / bottom step (`ai_difficulty.py`) | 1.117 / 1.381 | unchanged (EA p50 1.115 / 1.380) |
| ERS | Chang's own (net-zero rule) | unchanged |
