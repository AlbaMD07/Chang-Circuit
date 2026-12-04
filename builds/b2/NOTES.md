# B2: Chang International Circuit 1.1.0 (4 Dec 2026)

**The question:** does Chang look like Chang (his buildings, stands, gantry, walls, with EA's crowd, barriers, trees,
lights and podium), and are the two faults from the B1 drive fixed (the AI off at T5, the pit stop too slow)?

- **File:** `Chang International Circuit - 1.1.0_PRIVATE.swoftyaddon`. It is private and not in git.
- **Size:** 354,000,262 bytes.
- **sha256:** `bed8ee9a6f78858a92e2e328fb0d1b91b9c055c1e879a9442cb07cadbdeee989`
- **Split:** none, because the file is under 400 MiB.
- **Base track file:** `buriram.erp`, sha256 `331d5f520ea26cc788b1830c2415ef74fe89189b937c443ee066c58296224a35`.
  It is kept in `work/a1/final_b2`.
- **Ops:** 15, all strings (`track.add`, 14 `lang.set`), as B1.

Windows check:

    certutil -hashfile "Chang International Circuit - 1.1.0_PRIVATE.swoftyaddon" SHA256

From the B1 drive:
- **T5 (AI off to the right):** brake line 30 stood 80 m before T5's apex, inside the braking zone where no curve limits
  the speed (curve speed / record speed 1.31; EA's in-braking lines 0.87-1.07). Moved back onto the straight; line 60
  (T8, 1.27) the same. Lesson 31, `tools/chang/pace/brakeline_fix.py`, now a gate.
- **Pit stop:** loss 31.3 s -> 14.9 s (EA 12.4-28.4 s). The 80 km/h limit covered 1,073 m; now 440 m, laid out from the
  boxes with Bahrain's distances. Lesson 32, `tools/chang/pace/pit_limiter_ea.py`.
- **Found before shipping:** all 22 garages' working paths were blocked by his building front and 37 barriers; fixed
  (lesson 33), and `pit_system` is now a gate (25 paths, 0 blocked).

Every gate and checklist result is in `docs/reviews/CHANG_B2_CHECKLIST.md`.

To test in game:
1. A race: count AI cars going off at T5 and T8 (expected none).
2. A pit stop: time from the entry to the exit, and the limiter at the 80 sign.
3. Look at the scenery: stands, crowd, gantry lights, podium, walls.
