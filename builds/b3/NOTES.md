# B3: Chang International Circuit 1.2.0 (5 Dec 2026)

**The question:** from the user's 1.1.0 race recording, do the AI make turn 4 (the fast left after the hairpin), alone
and side by side, and has the main building stopped flickering?

- **File:** `Chang International Circuit - 1.2.0_PRIVATE.swoftyaddon`. It is private and not in git.
- **Size:** 354,150,686 bytes.
- **sha256:** `962ecaa3fbfd7d3ba01d5b6f24de7021bf8e5afc28fd00cc527a08dea6759820`
- **Split:** none, because the file is under 400 MiB.
- **Base track file:** `buriram.erp`, sha256 `70ff0d995a7c440ed4b3dabfa4c316223afdeec5b906f3d6b79e84fa2ca520c0`.
  It is kept in `work/a1/final_b3` (B2's in `work/a1/final_b2`).
- **Ops:** 15, all strings, as B1 and B2.
- **Built by:** `sh tools/chang/b3_patch.sh work/a1/final_b2 work/a1/terrain_b3/buriram_terrain.erp work/a1/h_b3`, with
  the terrain rebuilt by `build_scenery_chang.sh` (`CHANG_LAYER_KN5`, a fresh `SC_CACHE`). The full chain now has both.

Windows check:

    certutil -hashfile "Chang International Circuit - 1.2.0_PRIVATE.swoftyaddon" SHA256

From the 1.1.0 race (`kmt_20261205_092705.kmtrec`, 22 cars, 53 AI laps):
- **Turn 4:** 4 of 53 AI laps off on the outside, 96 m past the apex; none at any other corner (T5 and T8, fixed in
  1.1.0, clean). The corner lay in no corner zone (zone 2 ended on its brake line; EA: 47-153 m after it). Zone 2 now
  ends 142 m after the line, past the corner's exit (lesson 34).
- **Flicker:** layered faces in his buildings separated to 5 cm (lesson 35): same-facing overlap 795 -> 201 m2
  (main building 741 -> 137), all layered faces 4,298 -> 317 m2.
- **AI pace (unchanged):** top difficulty 1.117 x the car's physics lap; EA's 28 tracks p50 1.115 (p10-p90
  1.101-1.130); Dubai G14 (the level the user liked) 1.115. Bottom step 1.381 against EA's 1.380. Pace gate -0.18% /
  +0.03%.
- **ERS (unchanged):** Chang's own, solved on Chang's lap by EA's net-zero rule: deploy 0.7, derate 0.2, harvest
  torque 1.0; qualifying cap 5.6 MJ (net +0.05 MJ a lap; EA's median +0.05); race cap 6.47 MJ (1.42 MJ/km, the user's
  margin). Bahrain's donor settings would drain 1.23 MJ a lap here.

To test in game:
1. A race: count AI cars off at turn 4, alone and side by side (expected none).
2. Look at the main stand and pit building from the grid, the pit lane and the TV cameras.
