# B1 against `../Buddh-F1/docs/LESSONS_CHECKLIST.md` (4 Dec 2026)

Every sibling lesson that applies to a track-only build, with B1's result. The package is `work/a1/final_b1`
(not in git). B1 is the track only: the road, the run-off, the grass and EA's Bahrain pit set. There is no AC scenery
yet; that is B2.

## Gates (no zip unless all pass)

| Gate | Result |
|---|---|
| lint (`kuwaitpkg.lint`) | 15 pass, 4 warn, 1 fail. The fail is `trackspace.overlap`: 1 point at s 4450 m R (excluded by the gate, as on Aragón). The warnings: `collision.holes` (0 holes, 4 cracks), 2 steps, `trackspace.reach`, `line_jogs`. |
| `pace_gate` (`tracks/buriram/ai_pace_reference.json`) | PASS: −0.00% top, −0.01% median |
| `fom_gate` | PASS |
| `pkg_audit` | PASS (no foreign identity left) |
| `origin_test` | median −2 m (gate ±10 m) |

## Identity, codes, database

| Check | B1 |
|---|---|
| Ship code | `buriram`, Chang's own (the user, 4 Dec). Free among the 43 Track rows of the user's database. Risk accepted (KMT 1). |
| Inherited values | `tools/chang/career/chang_values.py`. Each value is set from Chang's own data: the date, the weather, the crowd colours, the grid side, the pit loss and the nationality. The nationality is `thailand` (nationality_83; lesson 23). |
| Every Swofty value a string (Dubai 114) | PASS (`make_swofty_chang.py` refuses otherwise) |
| `db.set`s (Dubai 104) | Off, as Delhi: a new code's row exists only after activation. `opcheck` on the user's database first. |
| Swofty shape (Dubai 70) | x.y.z version, `track.chang_international`, minimal `swofty.json`, README inside |
| Trivia | none: a new code has no trivia row (Dubai 70) |

## AI, cue and line

| Check | B1 |
|---|---|
| Records from the timing line | `origin_test` −2 m PASS |
| EA's car model, all seven tables | from Bahrain (KMT route chain) |
| Level against EA (`ai_difficulty`) | top 1.118, bottom 1.375 (both inside EA's 28 tracks) |
| Spikes | 13.8 km/h (limit 40) |
| Braking | 4.5% from EA's |
| Lap times (2026 McLaren) | top 63.31 s, median 74.59 s |
| ERS | race cap 1.42 MJ/km: HarvestLimitMGUK 6,470,000 |
| The braking cue | `cue_auto.py` from the sim; there are no recordings yet. The user's in-game verdicts win. |

## Pit lane

| Check | B1 |
|---|---|
| `pitvol` (Aragón 42) | the garages and the safety car are inside the pit volume: PASS |
| F1Garage facing (Aragón 40) | 10.8–11.3° to travel (Bahrain's +11.5°): PASS |
| Working paths (Dubai 118, 123) | `pit_system`: 25 paths, none blocked; 24 PitGarage, 12 PitBox, 12 F1Garage |
| Pit gates on the ground (Dubai 119) | 81 gates, −0.015 to +0.119 m, median 0.095; 8 over 0.1 m (by ≤ 2 cm); grade 1.2% max: WARN |
| Markup (Dubai 132) | `markup_audit`: pass-by zones per corner and whooshes present; 16 pit markup zones |
| Crew in the wall (Dubai 130) | `wallextent`: crew at lat 2.45 m, wall face 3.56 m |

## Collision, ground, scenery

| Check | B1 |
|---|---|
| Holes and steps | 0 holes after `FREE_BORDER_OBJECTS = set()` and the 8 m grid (lessons 19, 22); 4 cracks, 2 steps (WARN) |
| Drive-through trees | 87 palms that a car could reach were dropped (`trees_trackspace`, lesson 21); 133 were kept |
| Podium on the ground (Dubai 117) | `podiumbase`: cabin 4.59 m, wall face 23.7 m (lesson 17) |
| Spectator cameras (lesson 18) | `specfix` runs after the camera stages, so the mirror holds |
| Start lights (Dubai 113) | **not in B1**. Without the gantry there is nothing to hang them from (lesson 16). They come in B2, with the AC gantry. |
| Light list | Bahrain's (lesson 14) |
| Thai flags trackside | none in B1 (B2) |

## Process

- No source file was deleted.
- The kept stage copies are in `work/a1/`.
- Builds run from a copy of the script (lesson 11).
- Long jobs run with a 2-hour limit.
