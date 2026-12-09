# B4.1: Chang International Circuit 1.3.1 (9 Dec 2026)

**The question:** is the pit lane's track space right (the user: "have you looked at my documented issues with Brno,
Motorland and Dubai and Kmt regarding pitlane entry/exit, garage entry/exit, the width of the pitlane, the pit wall")?

- **File:** `Chang International Circuit - 1.3.1_PRIVATE.swoftyaddon`. It is private and not in git.
- **Size:** 354,169,918 bytes.
- **sha256:** `e35d68d70a1e85faf4406ba0d97a70fe84354f90cf725c84269792b8134e31ad`
- **Split:** none, because the file is under 400 MiB.
- **Base track file:** `buriram.erp`, sha256 `6b3e778fc77bda9e902502bb15d95e0682743f098554c149e4bc0589839c5289`.
  It is kept in `work/a1/final_b41`.
- **Ops:** 15, all strings, as before.
- **Built by:** `sh tools/chang/b41_patch.sh work/a1/final_b4 work/a1/h_b41`, then
  `make_swofty_chang.py work/a1/final_b41 builds/b41 1.3.1 addon/README.txt`.

Windows check:

    certutil -hashfile "Chang International Circuit - 1.3.1_PRIVATE.swoftyaddon" SHA256

## What changed (lesson 37)

B4 had let the race track's volumes run over the pit lane: 0.5-1 m from the lane's centre along the whole box row and
over the entry and exit. A car in the lane was then on the circuit and in the pit lane at once. That is the fault
behind Aragón's "drive out" hand-back and 360 into the garage, and Brno's lesson 40. `pit_space.py` now runs after the
track-space passes, with six fixes so its cut leaves no ground in neither list. The results are in
`docs/reviews/CHANG_B41_CHECKLIST.md`. Nothing visible changes, and neither do the AI, ERS or the layout.

Proposed, not done: move the Cadillac and Haas stands 0.04-0.08 m back towards the wall. Their fronts are 1.42 and
1.46 m from the lane's centre, and Brno's rule is 1.5 m.
