# B4: Chang International Circuit 1.3.0 (5 Dec 2026)

**The question:** has the main building stopped flickering (the user, 1.2.0: "some aspects of the main building are
still flickering"), and does the whole track pass as a release ("not embarrassed that it's not 100% bulletproof")?

- **File:** `Chang International Circuit - 1.3.0_PRIVATE.swoftyaddon`. It is private and not in git.
- **Size:** 354,160,976 bytes.
- **sha256:** `5700eb0686853c2132113b93c28033d43b47f0069cb6478b7d721ad18bebb11d`
- **Split:** none, because the file is under 400 MiB.
- **Base track file:** `buriram.erp`, sha256 `b9147435d4ca870a9745605e52a08717b30cb2023eff575db1d6869a5c16a9ed`.
  It is kept in `work/a1/final_b4`.
- **Ops:** 15, all strings, as before.
- **Built by:** `sh tools/chang/b4_patch.sh work/a1/final_b3 work/a1/terrain_b4e/buriram_terrain.erp work/a1/h_b4e`.
  The terrain was rebuilt by `build_scenery_chang.sh` with a fresh `SC_CACHE`, using tg_run's ground and layer
  clearing.

Windows check:

    certutil -hashfile "Chang International Circuit - 1.3.0_PRIVATE.swoftyaddon" SHA256

## What changed (lesson 36)

**Layered faces.** His buildings use EA's `object_alpha` shader, which draws both sides, so back-to-back faces show
too. Every pair of parallel overlapping faces is now at least 6 cm apart (KMT H50, Dubai 24). The clearing runs in the
terrain's final assembly, after the drape that had put his faces back on ours. His slabs lying on our ground are sunk
6 cm under it.

Faces closer than 5 cm to a parallel face (`layered_faces.py` at 6 cm):

| | B3 (1.2.0) | B4 (1.3.0) |
|---|---|---|
| Main building, same facing | 818 m2 | 67 m2 |
| Main building, back to back | 172 m2 | 59 m2 |
| Whole circuit, same facing | 773 m2 | 113 m2 |
| His slab under our paddock tarmac | 51 m2 | 0 |

What is left sits on the top tiers of the main stand (y 22-26), where his model stacks four or five faces within
10 cm. There is no room for 6 cm between each layer. Fixing it would mean thickening his parapets or deleting his
hidden inner faces, which is a change to propose first.

**Placed objects against his building** (KMT H102): EA's concrete barriers stand 3.9-5.8 cm from his walls and floor
at ground level, behind the pit building (about 53 m2). Nothing is closer, and no garage, sign or cabin is involved.

**Track-space.** `ts_span.py` after `tsreach`:
- `trackspace.reach`: 160 -> 7 m2.
- `trackspace.overlap`: still 0. Lint no longer excuses it.
- Pit-lane area also inside main volumes: 61%, against 63% on EA's Bahrain.

## Gates

- **Lint:** 19 pass, 1 warn, 0 fail. The warning, `visual.line_jogs`, is a sampling artefact: the line's outer edge
  is straight at 5.88 m.
- **Barriers:** 4,590 pieces.
- **Pace gate:** -0.18% / +0.03% (records untouched).
- **Spike, `fom_gate`, `pkg_audit`:** PASS.
- **`origin_test`:** median -2 m.
- **Brake lines and corner zones:** PASS.
- **Pit loss:** 14.9 s.
- **`pit_system`:** 25 paths, 0 blocked.
- **Crowd:** 13,413 people.

AI pace and ERS are unchanged (`builds/b3/NOTES.md`).

## ERS: the user's "braking to regenerate more, within EA's median"

Measured from the 1.1.0 recording, braking harvest is already at the MGU-K's power limit: p50 363 kW at brake > 0.5,
337 kW at 0.1-0.5. Chang's `HarvestTorqueFactor` is 1.0, which is EA's maximum (EA's median is 0.9). The race cap
(6.47 MJ) is never reached in a lap. No track setting can make braking harvest more within EA's range. The battery
runs down because deploy is larger than harvest (6.2-6.9 MJ against 5.8-6.2 MJ a lap) and mode 3 is used for 8-11%
of the lap. Deploy and derate stay as they are, as asked.

To test in game:
1. Look at the main stand and pit building from the grid, the pit lane and the TV cameras: any flicker left, and where.
2. Drive into the run-off bays beside the pit entry and exit: no reset to the track.
