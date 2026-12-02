# Triage of the first emulator run on the 50 fixes

Context: read `/tmp/claude-0/-home-user/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/sense/BRIEF.md` (rules) and `PROOF.md` (what each fix should show) in the same folder.

The app with all 50 fixes is branch `claude/sense-fixes` (worktree `/tmp/claude-0/-home-user/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/sense/base`). The emulator tests are branch `claude/planner-option3-emu2` (worktree `/tmp/claude-0/-home-user/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/wt_emu`, scripts in `e2e/`). The run happened Tue 1 Dec 2026 about 3:15-3:45 AM trip time (America/Denver, the phone set to Eastern), so today's stops had not started yet.

Job logs (search for `CHECK <name>`, `TEXT [...]` = the screen's text, `INFO`): `/tmp/claude-0/-home-user/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/sense/logs/<job>.log`
- 142562361693 = proof section (`sense_proof`)
- 142562361663 = robot section (robot_* and walk-*)
- 142562361617 = p1 (plan check card, Tell T, re-plan)
- 142562361644 = o3 (trip page / stop page checks, Stops page)
- 142562467644 / 142560771013 = the two screen tours (all passed; texts useful as evidence)
Screenshots of this run: `/tmp/claude-0/-home-user/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/sense/after1/<run>/<seq>_<tag>.jpg` (view with the Read tool). Some later shots are missing (a daily cap on saved pictures was hit; now raised).

## Failures to sort (each: real app bug, test mistake, or an artefact of the 3 AM run time)
1. proof-T1: "2026-12-03 8:45 AM Willow Flats Overlook, not in T's plan overlaps but says nothing; 9:45 AM Snake River Overlook, not in T's plan overlaps but says nothing". Does a row that T leaves out (faded) skip the "Overlaps <name>" marker? Phil's own rows that overlap must say so, faded or not.
2. proof-T18: "there-line: 3:20 AM there; under the buttons: []" — read the check's code and decide why it failed.
3. proof-S1: the test matched "★ cabin" in the stop's settings line (★ there = the starred shot, not rating stars). Likely a test mistake; confirm the opened weather card itself has no stars / verdict.
4. proof-S18: "wind 'Sun'" — parse mistake in the test, or the wind line really missing / mislabelled?
5. proof-S10: Cunningham Cabin (7:15 AM stop) — Sun & Moon shows 3:37 PM and no "your stop time". Helper B says the inline section now opens at the stop's time. Find out why it did not here (the starred shot's saved ideal light? a later state reset? the 3D tab default?).
6. robot-accept-preview / robot-accept-result / robot-accept-server: after tapping "Use T's plan" on the robot trip, no preview line came in 30 s. walk-3-accept failed the same way. Did the Accept bar / preview change (labels, where it shows, a new "Below: your list…" line moving it), or does the preview no longer open? This is the most important item: Accept must work.
7. walk-1-planned-newest: bar said "T planned 11 min ago" while the newest T plan was 0.5 min old (walk-2 passed). Real (bar not refreshing after a re-plan) or a race in the test?
8. robot-tell-preview: Tell T answered "It's after midnight. Which day do you mean by 'tomorrow'…" (3:30 AM). That is the note reader asking, not the app; likely a time-of-day artefact of the test note. Confirm and make the test pick the offered day (or use a note naming a weekday).
9. plan-check-details / plan-check-checks-link: tapping the plan check line did not show details. Did helper A's change (PlanCheck "Sun 9:13 PM") break the tap / details, or is this the old known test miss? Compare with the app code before the fixes (`git show 456fa7d:src/components/planner/PlanCheck.tsx`).
10. cut-stop-page-end: known to fail on the old app too; confirm nothing new.
11. robot chips list shows each card twice (`'Emily's Pond Levee', 'Glacier View Turnout', 'Snake River Overlook', 'Emily's Pond Levee', ...`) on the robot trip: is the trip page drawing rows twice (e.g. the new clock order or ghost list), or is it the test reading label + text? Check the screenshots / screen text.
12. SKIPs that should have run: proof-T9 (no plan check line on any day ahead), proof-T13, proof-S6, o3-* skips. Only say whether each skip is honest; do not force them.

## What to do
- Sort every item. For a real app bug: fix it in `sense/base` on `claude/sense-fixes` (follow BRIEF.md rules; type check; run the pure tests in `tools/day_number`, `tools/sense_b`, `tools/camera_age`, `tools/alert_time`, `tools/stops_page`, `tools/old_planner` with `npx esbuild <f> --bundle --platform=node --outfile=<scratch>.js && node <scratch>.js`; commit). For a test mistake: fix the check in `wt_emu` (`python3 -m py_compile`; commit). Then copy the fixed app into the emulator branch: in `wt_emu` run `git fetch` is NOT possible for unpushed commits, so instead `git -C wt_emu checkout <base worktree's branch commit> -- src tools supabase` won't work across worktrees without the ref… they share one repository, so `git -C <wt_emu> checkout claude/sense-fixes -- src tools supabase` works (same object store); commit "App from claude/sense-fixes <sha>".
- NEVER push. NEVER write to the database (read-only SQL is fine: script `/tmp/claude-0/-home-user-travel-slave/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/speed/q.sh "<select>"`). Do not change T.
- Final report: per item, the verdict (real / test / time artefact), cause in one or two plain sentences, the fix and its commit, and how the next run proves it. End with the last commit id on each of the two branches.
