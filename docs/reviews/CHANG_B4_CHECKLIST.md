# B4 (5 Dec 2026, B3 + the release audit)

B4 is B3's package with:
- the track-space reaching the barriers between sections;
- the terrain's layered faces cleared to 6 cm whatever their facing (lesson 36).

Every B3 check that B4 does not touch stands as in `CHANG_B3_CHECKLIST.md`.

## Gates (no zip unless all pass): `tools/chang/b4_patch.sh`

| Gate | Result |
|---|---|
| lint | 19 pass, 1 warn (`visual.line_jogs`: a sampling artefact, the line is straight at 5.88 m), 0 fail; `trackspace.overlap` no longer excused |
| barriers | 4,590 EA barrier pieces |
| `pace_gate` | PASS: -0.18% / +0.03% |
| spike, `fom_gate`, `pkg_audit` | PASS |
| `origin_test` | median -2 m |
| brake lines, corner zones | PASS |
| pit loss | 14.9 s |
| `pit_system` | 25 paths, 0 blocked |

## Measured

| Check | B3 | B4 |
|---|---|---|
| Layered faces < 5 cm, main building, same facing / back to back | 818 / 172 m2 | 67 / 59 m2 (the top-tier stacks: proposed, not done) |
| His slab on our paddock tarmac | 51 m2 | 0 |
| Placed objects within 6 cm of his building | not measured | EA concrete barriers 3.9-5.8 cm, 53 m2, ground level |
| `trackspace.reach` | 160 m2 | 7 m2 |
| `trackspace.overlap` | 0 (excused if not) | 0 |
| Pit-lane area also in main volumes | 53% | 61%: **a regression** (main volumes over the lane, lesson 37), fixed in B4.1 (`CHANG_B41_CHECKLIST.md`) |
| Crowd | 13,484 | 13,413 |
| Texts (names, laps 67, corners 12, 4.554 km / 2.830 mi, no lap record invented) | checked | unchanged |
| ERS | Chang's own | unchanged; braking harvest at the MGU-K limit, torque factor at EA's top |
