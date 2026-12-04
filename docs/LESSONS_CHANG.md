# Chang International Circuit: lessons

Every lesson learned on Chang, in the same commit as its fix. Sibling lessons are in `DUBAI_REPORT_LESSONS.md`,
`../Dubai-Autodrome/docs/LESSONS.md`, `../kuwait-f1-mod/docs/LESSONS_*.md`, `../MotorLand-Aragon/docs/LESSONS_ARAGON.md`
and `../Buddh-F1/docs/LESSONS_DELHI.md`; `../Buddh-F1/docs/LESSONS_CHECKLIST.md` lists them as checks.

| # | What happened | Rule |
|---|---|---|
| 1 | Day 1, 4 Dec: the container had none of EA's files (Dubai 4, Delhi 3). The AC-side survey ran without them. | Ask for the donor files on day 1; do every offline measurement while waiting, and mark each check that needs EA's files. |
| 2 | The source's readme forbids converting it to other games without the author's approval; no approval is recorded (unlike Aragón and KMT). | Check a source's licence on day 1 and record the approval in `source/SOURCE.md` before building. |
| 3 | Chang's edges are `old_side_l/r.csv` (no `side_*.csv`), and the timing line and grid are in `layout_gp.kn5` (not `acobjects`/`grid.kn5`): Dubai's `ac_to_traced.py` needed a Chang copy. | Survey the AC files' names before running another track's tools; check the edges against the physics road (`data/traced/circuit_gp_layout.png`). |
| 4 | Chang's start line is ahead of its finish line: AC's pole is 170 m past the timing line. Placed behind the finish line (trackgen's `grid_reference: finish_line`, as Aragón), the 22-car grid ran into the T11 hairpin (`work/chang_v1/preview/zoom_start_pit.png`). | Read where the source's grid is before choosing the grid reference. Chang: `start_line` at s 182.3 (AC pole + 12 m), grid from it; the last slot is 3.3 m behind the finish line, as in AC. Check in game that a race start counts the laps right. |
| 5 | The Bahrain game files alone don't make a package: Aragón's chain also reads Autopolis 1.1.5 (shared EA resources and the package layout), Dubai's starts from KMT H86. | Ask for the known-good package with the game files on day 1 (`source/GAME_FILES.md`). |
| 6 | Chang's pit lane is on the driver's left (entry before T11, exit after T1), the opposite of Bahrain's and Dubai's: Aragón's chain (pits on the left, Bahrain's pit set mirrored) is the one to follow, not Dubai's. Chang's physics keys differ from Aragón's (ROAD, PITLANE; `physical.kn5`), the edges have unequal row counts with a lap-fraction column. | `tools/chang/prepare_inputs.py`: keys mapped, edges paired by lap fraction. |
