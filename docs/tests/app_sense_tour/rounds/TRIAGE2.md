# Triage round 2 (emulator run 2 on the 50 walk-through fixes)

Same setup as `TRIAGE.md` in this folder (read it, plus BRIEF.md / PROOF.md): app branch `claude/sense-fixes` (worktree `sense/base`, now at a5d84c6), test branch `claude/planner-option3-emu2` (worktree `wt_emu`, at 18accfc). Same rules: commit, never push, never write to the database, do not change T.

Run 2 happened Tue 1 Dec ~4:15-5:00 AM trip time. Logs: `sense/logs2/<job>.log` (142598250430 = proof, 142598250312 = robot, 142598250424 = p1, 142598250528 = o3, 142598876313 = deep tour, 142601346185 = deep tour 2, 142598250291 = offline, 142598250434 = find spot). Screenshots: `sense/after2/<run>/`.

Good news first: Accept now works (robot-accept-preview / result / server, walk-3-accept, walk-3-on-t-plan, robot-accept-button-above-nav all pass), proof-T1, T18, S1, S18, T9 pass.

## Still failing
1. robot-accept-reset: "after the reset 9 stops differ from before Accept, 0 extra visits still on a day". The test's reset (undo of the Accept / `e2e_prepare`) left 9 stops changed. Find which 9 and what field differs (time? position? day?). Is it the backend undo (`solver_undo_apply`) not restoring something the newer Accept changes (e.g. the Sleep-row retime added 30 Nov, `20261201030000_accept_sleep_row_time`), or the test comparing a field Accept legitimately rewrote? If it is a backend undo gap, do NOT change the database: write the fix as a migration file in `sense/base` and say so. Read-only SQL on the robot trip `7e57bed0-0000-4000-8000-000000000004` and `solver_applies` is fine.
2. plan-check-details (p1) still fails after your startOpen change. Look at what the screen showed after the tap (TEXT lines, screenshots) and fix the app or the check.
3. proof-S15: on Cunningham's chart the labels "YOU 9:30" and "BEST" still overlap. Fix the chart's label placement (`TChart.tsx`).
4. proof-X2: Snake River's best day is "Tue" on the Stops page and the Subjects tab, but the stop page's day strip marks "Wed" as best. All three must come from `bestDayAhead` with the same inputs (the same place's visits, the same chance number, today's visits still ahead). Find why the stop page differs and fix it.
5. proof-S9, S10, S13, S16: "page did not open" (T.A. Moulton Barn; Cunningham Cabin). An ANR ("Input dispatching timed out", 06:44 UTC) happened in the proof run. Decide whether the pages failed to open because of the ANR (3D on software graphics, a known emulator weakness) or because of an app bug. If it is the emulator, make the proof section reopen the app / page once after an ANR before failing, and order the Sun & Moon checks after the others (they already run last per the e2e helper; check).
6. btn-live-open "no Teton Live row" (o3 and the deep tour; the deep tour therefore saved only 43 pictures) and btn-training-row "no Training trips row" (proof). Did helper A's trips-list change (both years on a trip that crosses the new year, `TripsScreen.tsx`) change the row labels the test looks for, or did the list not load (after an ANR / relaunch)? Fix whichever it is; the tours must reach every screen.
7. o3-day-jump "no day card to tap".
8. Honest skips? proof-T3 ("no day ahead matches T"), proof-T5 (needs a day that is T's plan with every card showing a chance): if these can never run while every day differs from T, add a way to prove them (e.g. T5 on any day ahead: the day number = the average of the card numbers of T's plan as drawn), so the item gets a real PASS/FAIL.

Final report as before: per item the verdict, cause, fix, commit; the last commit on each branch; and any migration file waiting for me.
