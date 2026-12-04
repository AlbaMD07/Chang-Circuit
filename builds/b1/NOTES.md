# B1: Chang International Circuit 1.0.0 (4 Dec 2026)

**The question:** does Chang's track drive at EA's standard under its own code `buriram`? That covers the road, the
AI, the pit lane and the career values. The scenery comes in B2.

- **File:** `Chang International Circuit - 1.0.0_PRIVATE.swoftyaddon`. It is private and not in git.
- **Size:** 324,111,172 bytes.
- **sha256:** `7286ff5736742633ede424e21da2578b54aea5723dd29f8d187c19f2d6606533`
- **Split:** none, because the file is under 400 MiB.
- **Base track file:** `buriram.erp`, sha256 `3b234e4af8df2909684a7c21cebb6299fb3a33387f073cf809c736955bd406e8`.
  It is kept in `work/a1/final_b1`.
- **Ops:** 15, all strings:
  - `track.add`;
  - 14 `lang.set`.
  - No `db.set`, because a new code's row exists only after activation (as Delhi).

Windows check:

    certutil -hashfile "Chang International Circuit - 1.0.0_PRIVATE.swoftyaddon" SHA256

Every gate and checklist result is in `docs/reviews/CHANG_B1_CHECKLIST.md`.

To test in game:
1. A Grand Prix.
2. A pit stop.
3. A drive braking at the start of red, recorded.
4. A career weekend, with saves backed up.
