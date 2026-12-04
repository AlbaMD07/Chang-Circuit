# Chang International Circuit: lessons

Every lesson learned on Chang, in the same commit as its fix. Sibling lessons are in `DUBAI_REPORT_LESSONS.md`,
`../Dubai-Autodrome/docs/LESSONS.md`, `../kuwait-f1-mod/docs/LESSONS_*.md`, `../MotorLand-Aragon/docs/LESSONS_ARAGON.md`
and `../Buddh-F1/docs/LESSONS_DELHI.md`; `../Buddh-F1/docs/LESSONS_CHECKLIST.md` lists them as checks.

| # | What happened | Rule |
|---|---|---|
| 1 | Day 1, 4 Dec: the container had none of EA's files (Dubai 4, Delhi 3). The AC-side survey ran without them. | Ask for the donor files on day 1; do every offline measurement while waiting, and mark each check that needs EA's files. |
| 2 | The source's readme forbids converting it to other games without the author's approval; no approval is recorded (unlike Aragón and KMT). | Check a source's licence on day 1 and record the approval in `source/SOURCE.md` before building. |
| 3 | Chang's edges are `old_side_l/r.csv` (no `side_*.csv`), and the timing line and grid are in `layout_gp.kn5` (not `acobjects`/`grid.kn5`): Dubai's `ac_to_traced.py` needed a Chang copy. | Survey the AC files' names before running another track's tools; check the edges against the physics road (`data/traced/circuit_gp_layout.png`). |
