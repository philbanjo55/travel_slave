# Round 6: emulator run 7 (on app 6ee1d57) found regressions

Same setup and rules as BRIEF.md / ROUND5.md / TRIAGE*.md in this folder: app `claude/sense-fixes` in `sense/base` (6ee1d57), tests `claude/planner-option3-emu2` in `wt_emu` (5e707ff). Commit, never push, never write to the database, do not change T.

Run 7 ran Tue 1 Dec ~8:55-9:50 AM trip time. Today's sky cleared (cards now 76-77%). Logs `sense/logs7/` (142785063827 = proof, 142785063607 = robot, 142785063547 = find spot). Read the CHECK and TEXT lines around each failure.

## Failures (decide real vs test for each; real ones first)
1. proof-T5 (looks REAL): Tue, a THIS DAY day: cards Taggart 76, Snake River 76, Jenny Lake 77 (average 7.6) but the day number shows 6 "Toss-up". The day number must follow the shown cards (Good bet day 8 here). Find why (stay judgement / under-way visit / dark rule / `tenShown` band cap / a visit counted at a different chance).
2. proof-S3 / proof-S4 (looks REAL): Taggart & Bradley Lakes (6:30 AM, under way at run time): the trip card shows 76% but its stop page T card shows no number ("T · TUE 1 DEC · Good bet", page None%). Round 5 added "Under way"; the page lost the number. Page and card must show the same number for a stop under way.
3. proof-T7 (looks REAL): Sat 28 Nov has no "This day is over." line. A finished day's bar must say it.
4. proof-NEW1 (looks REAL): on Sat 28 Nov (finished) Snake River Overlook 7:15 AM says "Overlaps Snake River Overlook" (a row overlapping another visit of the same place?) and Teton Point 8:15 AM "Overlaps Snake River Overlook". Check `overlapsByList` on finished days and repeat visits of one place (the same place's two rows back to back are one stay, `joinRepeats`); a finished day probably should show no overlap advice at all (rule 6), or only Phil's real clashes.
5. walk-3-on-t-plan "tiles still show changes: []": after Use T's plan, the robot expected "On T's plan". Empty change list in the message: test reading or app state? Check.
6. proof-S8 / proof-S5 "Oxbow Bend page did not open"; proof-S21 / proof-S15 "3D view gave no marker words in 120 s (app not answering: emulator graphics)"; spot-3d-save-asks / spot-3d-refphoto-btn (lost taps before): emulator hangs or test? If the app was hung, make the test recover (fresh app + reopen), as in round 2. If the 3D markers never report while the app answers, that is an app bug in the new marker-words path (round 5, 6ee1d57): check `Sun3DPanel` / page message wiring.
7. proof-NEW6 SKIP: fine if no day had T's number below yours; say so.

Add / adjust pure tests for 1-4. Final report: per item verdict, cause, fix, commit; last commit on each branch.
