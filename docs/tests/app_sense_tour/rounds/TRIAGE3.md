# Triage round 3 (emulator run 3)

Same setup and rules as TRIAGE.md / TRIAGE2.md in this folder (read them, plus BRIEF.md and PROOF.md). App branch `claude/sense-fixes` (worktree `sense/base`, at 6fcd22a). Test branch `claude/planner-option3-emu2` (worktree `wt_emu`, at 1fb2cfd). Commit, never push, never write to the database, do not change T.

Run 3: robot 87/87, p1 44/44, offline 15/15, find spot 51/51, o3 65/66, proof 48/51. Logs `sense/logs3/` (142637910984 = proof, 142637910850 = o3). Screenshots: not downloaded yet; the job log TEXT lines hold the screen text.

## Left
1. proof-S4 (REAL until shown otherwise): Cunningham Cabin at 4:30 PM: the stop page says 27%, its trip card says 47%. The stop page must show exactly the card's number (helper B's S3/S4 fix reads `stopHint`). Find which visit / day / time each one used (which day the page was opened on, the 4:30 PM row vs another visit of the place, `t_day_sky` best over the stay vs `peaks` at the plan's best slot) and make them one number. Add a pure test for the case.
2. proof-T16 flagged the word "same" inside the Details reasons: "Shane Cabins … → Thu instead: same chance there (about 4 in 10 forecasts), and it frees this day for others" / "Snake River Overlook → Wed instead: about the same chance (24 of 51 forecasts there, 25 of 51 here)" / "(24 of 51 forecasts there, about 5 in 10 here)". The word "same" in a sentence is fine (test: only flag the tile word). BUT these reasons count chances three different ways (51 forecast versions, "about N in 10", while everywhere else the app says "N of 6 say peaks …" and one CHANCE %). Make the reasons (`moveReasons` in `plannerDay.ts`, `countText` in `plannerWords.ts` or wherever) speak the one CHANCE number: e.g. "Snake River Overlook → Wed instead: about the same chance (47% there, 48% here), and it frees this day for others". Then fix the test.
3. proof-X4: "no brief header on Overview" on the old Planner. Look at the TEXT lines: is the brief missing (app) or worded differently (test)? Fix accordingly; the brief must show the next day still ahead.
4. o3-day-jump: "no day card to tap" while the screen shows the stop's time editor ("Change time at this stop | 9:30 AM | — 10:00 AM | 30 MIN"): the test is on the wrong screen. Fix the test.
5. Honest skips to confirm only: proof-T3 (proved by proof-T3-robot PASS), T13, T22, o3-chip-reason, o3-t-time, o3-wx-stars, plan-check-checks-link.

Final report: per item verdict, cause, fix, commit; last commit on each branch.
