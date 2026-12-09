# B4.5: Chang International Circuit 1.3.5 (9 Dec 2026)

**The question:** with every AI lap 3% longer and lazier on corner exits, do you win a 5-lap race at 60 by 9-13 s (lesson 44)?

- **File:** `Chang International Circuit - 1.3.5_PRIVATE.swoftyaddon`. It is private and not in git.
- **Size:** 353,676,731 bytes.
- **sha256:** `4deff0c7156fc2374b646e48d0b91e917fa4632a9a15a2725b0de34e2b5069a8`
- **Split:** none, because the file is under 400 MiB.
- **Base track file:** `buriram.erp`, sha256 `7b226eaff32d1fcad31e8d9fe2e55d2d408778fa147b9ae3a9dda18e230a0f49`, kept in
  `work/a1/final_b45`.
- **Only change, on 1.3.4's package** (`b45_patch.sh`, `ai_shape.py` at +3.0%):
  - every pace record, the safety car's included, becomes the slower of its own trace and Kyalami's implied car on
    Chang's line;
  - the hairpin's approach is kept as it was (route 1163-1523);
  - each record's lap is scaled to +3.0-3.3%, held to its own braking and acceleration limits;
  - the McLaren 2026 top lap goes from 63.31 to 65.10 s and the median from 74.59 to 76.89 s. The pace reference was
    updated with a recorded reason.
- **Kept:** the pit exit fix and ERS 0.65 / 0.3 (the manifest is 1.3.4's).
- **Braking cue** (`cue_check`), the red against the human braking point, before and after:

  | Corner | Before | After | EA's range |
  |---|---|---|---|
  | T1 | -1 m | -19 m | -31..-17 |
  | Hairpin | -30 m | -37 m | -38..-22 |
  | Route 2699 | -12 m | -31 m | -34..-12 |
  | Route 3392 | -17 m | -22 m | -25..+6 |
  | Route 3615 | -13 m | -18 m | -34..-12 |
  | Route 4408 | -22 m | -34 m | -38..-22 |

  Every corner is inside EA's range. T1 was outside it before.
- **Gates:** every gate passes. Lint shows 0 FAIL and 1 WARN (`line_jogs`). Also passed: pace (new reference), spike,
  `fom`, `pkg_audit`, origin (median +0 m), brake lines, zones, pit loss 18.5 s, `pit_system`, `lane_gate` and the
  exit bend.
- **Built by:** `make_swofty_chang.py work/a1/final_b45 builds/b45 1.3.5 addon/README.txt`.

Windows check:

    certutil -hashfile "Chang International Circuit - 1.3.5_PRIVATE.swoftyaddon" SHA256

**Predicted:** the AI's best lap 76.4-77.0 s (it was 75.1-75.4) and a 9-12 s win from P5. To confirm: a recorded race at
60 with the same setup (the AI's laps 2-5).
