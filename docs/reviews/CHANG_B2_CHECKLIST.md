# B2 against `../Buddh-F1/docs/LESSONS_CHECKLIST.md` (4 Dec 2026)

The package is `work/a1/final_b2` (not in git): B1's track with Mitja Bonca's buildings and walls, EA's crowd, barriers,
trees, start lights and podium, and the fixes from the B1 drive. B1's checks that B2 does not touch (identity, codes,
database values, the cue) stand as in `CHANG_B1_CHECKLIST.md`.

## Gates (no zip unless all pass): `tools/chang/b2_patch.sh`

| Gate | Result |
|---|---|
| lint | 17 pass, 2 warn (`trackspace.reach` 289 m2, `visual.line_jogs` 2 m), 1 fail excluded as B1 (`trackspace.overlap`, 1 point) |
| barriers | 4,590 EA barrier pieces (min 500) |
| `pace_gate` | PASS: top step 63.20 s (-0.18%), median 74.61 s (+0.03%) |
| spike | PASS: 13.8 km/h largest step (limit 40) |
| `fom_gate` | PASS (2026 and 2025 packages) |
| `pkg_audit` | PASS |
| `origin_test` | median -2 m (gate +-10 m) |
| brake lines (new, lesson 31) | PASS: no line in a braking zone without a limiting curve (30, 60 now 'straight') |
| pit loss (new, lesson 32) | 14.9 s (EA 12.4-28.4) |
| `pit_system` (new, lesson 33) | 25 paths, 0 blocked |

## Scenery (measured; no renders)

| Check | B2 |
|---|---|
| Collision | 892 cells (limit 1000), 0 holes, 0 cracks, 0 steps |
| Drive-through scenery | `scene.drivable` 0 of 1,156; `scene.tall` 0 |
| Seating | 0 of 5,766 grounded objects float or sink |
| Crowd | 13,353 people in 159 zones on 405 treads (roof slats excluded, lesson 30) |
| Trees | 1,068 (502 broadleaf, 566 palm), none reachable |
| Cameras and scenes | 8 cameras, 55 scenes: 0 problems |
| Colours | his textures as shipped, none desaturated |
| Podium | EA's cabin at s 408, 20 m out (lesson 33) |
| Pit signs | 80 and end-of-limit signs at the markup's limit (`functional.limiter_xz`) |
