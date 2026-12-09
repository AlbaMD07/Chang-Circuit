# Chang International Circuit (Buriram) for F1 25 (2026 season pack): standing rules

An Assetto Corsa track (Mitja Bonca's `chang` v0.82) ported to F1 25 by Dubai-Autodrome's method. The KMT, Dubai,
Aragón and Delhi repositories are checked out next to this one (`../kuwait-f1-mod`, `../Dubai-Autodrome`,
`../MotorLand-Aragon`, `../Buddh-F1`). **Never change anything in them**: run their tools in place or copy them
here (`tools/chang/`).

- **The method:** `docs/CONSTITUTION.md` and `docs/DUBAI_REPORT_LESSONS.md`; `docs/PLAN.md` is this track's plan.
  Work down `../Buddh-F1/docs/LESSONS_CHECKLIST.md` (every sibling lesson as a check) before every build.
- **When Dubai's and Kuwait's findings differ, Dubai's win if they match EA.** A finding counts only if it agrees
  with EA's stock tracks and files, or rests on evidence.
- **Licence:** the readme forbids conversion without the author's approval; the user chose private use only, as
  Dubai (4 Dec 2026, `source/SOURCE.md`).
  His files and everything made from them stay out of git (`third_party_private/`) and out of public builds;
  builds are private (`*_PRIVATE.zip`), for the user's own use. Only scripts, measurements and docs are committed.
- **Deliverables:** the Swofty addon only, with Chang's own names (Chang International Circuit, Thailand Grand Prix,
  Buriram, THA). No EGO zip unless asked.
- **Ship code: `buriram`, Chang's own code** (the user, 4 Dec 2026: "use its own code", as Delhi). A deliberate
  exception to KMT lesson 1 (a new code crashed career weekends): the risk is known and accepted. If a career
  weekend crashes, suspect the code first; the fallback is a free stock code checked on the user's database.
  Seven letters, as Bahrain, so KMT's builder renames the donor's files in place (Dubai's `dubaigp`). Confirm it is
  free in the user's `gamedatabases.2025.bin`. Every row is cloned from the copy slot, so every inherited value is
  set from Chang's own data (weather, crowd colours, date, grid side, pit loss, trivia) or kept with a reason.
- **Colours: never desaturate.** Keep the track's colours as vivid as the source, or brighter.
- **Wear the hat of an OCD architect:** every off-track shape neat and deliberate.
- **Never make a drastic change without confirming it first** (walls, collision, layout, stands, removals). One
  build answers one question.
- Cars stay 1.5 m from the white lines (`SHRINK_M = 1.5`). No mesh simplification.
- **The Thai flag:** five horizontal stripes, red, white, blue (double height), white, red.
- Split zips over 400 MiB, manifest at the zip root, sha256 for every build; always give the Windows `copy /b`
  join and `certutil` commands.
- AI pace from the **timing line** (`vporigin.py`, `origin_test.py` ±10 m); EA's AI car model (all seven tables);
  `pace_gate.py` before any zip; the braking cue by `cue_auto.py`, the user's in-game verdicts winning.
- Don't ship a fix for a felt problem until a measurement differs from stock, predicts the symptom's direction and
  ranks the tracks as the user does.
- ERS: race harvest cap 1.42 MJ/km; qualifying at the net-zero rule's cap.
- Every Swofty op and override value is a string; every track value also as a `db.set`.
- **Every lesson learned is documented** in `docs/LESSONS_CHANG.md`, in the same commit as its fix.
- Every shipped build: sha256 recorded in the repo, its base track file kept. Never delete the user's source files
  without asking. No model identifiers in commits.

- **The fleet playbook and gates (9 Dec 2026).** At the start of a session read `../Dubai-Autodrome/docs/PLAYBOOK.md` §0–§3 and §6 (§0: working on a budget; §7: the rulings where lessons conflict; §8.3: symptom → first suspect). Before every zip run `../Dubai-Autodrome/tools/gates/trackgates.py` with this track's config (`tools/gates/README.md` there; copy `configs/watkins_glen.json`). Both are on Dubai-Autodrome's branch `claude/epic-mccarthy-q4tedp` until merged.
