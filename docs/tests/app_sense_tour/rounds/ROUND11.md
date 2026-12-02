# Round 11: emulator run 12 (app e9e9c42 = round 10)

Same setup and rules as BRIEF.md / ROUND5-10.md / TRIAGE*.md here: app `claude/sense-fixes` in `sense/base` (e9e9c42), tests `claude/planner-option3-emu2` in `wt_emu` (e4444a2). Commit, never push, never write to the database, never change T (display only; read-only SQL fine).

Run 12 ran Tue 1 Dec ~5:30-6:30 PM trip time (Jackson): TODAY's stops were all over by then (Tue tile shows "done"). Logs `sense/logs12/` (143117740366 = proof, 143117740420 = o3, 143117740444 = p1). Everything else passed (robot 83, offline 17, find spot 51, tours). For EACH failure: real or test, root cause, fix (app first if real), old -> new.

1. proof-R3-7: old Planner Plans tab on "Tue 1 Dec, over" still shows numbers ['4/10','4/10']. Round 10 said a finished day shows "Day over" and no number. Is "over" decided by the date only (Tue is today) rather than "all of today's stops are over"? One rule for "day over" everywhere (trip page tile "done", old Planner, day bar).
2. o3-tile-words: tiles "WED 2 | 4 | 7 changes", "THU 3 | 4 | 10 changes". Read the check: what does it expect (max words, "N changes" vs "N in / out", new times)? Real or stale test.
3. plan-check-shown (p1): no plan-check row on today's card on the trip page or its Details. Today is over: is the row correctly hidden on a finished day (then the test must move to tomorrow), or lost?
4. proof-S1: "weather opened: False" (the test could not open the full weather card); proof-S14: "SOURCES []", "Compare models False" on headline "Weather at 8:00 AM: 32°F, 5 of 6 say peaks hidden at 12:00 PM, your stay's highest chance. Show more". Did round 10 change the weather card's open control / label (S2 changes to the full card, "Show more")? Fix the app if the card no longer opens, else the test. Also read that headline: "5 of 6 say peaks hidden at 12:00 PM, your stay's highest chance" at an 8:00 AM stop — is that sentence sensible (the stay's highest chance is at noon for a stop at 8 AM?) — if it reads wrong, fix the words.

Fix, pure test where logic, update proof checks in wt_emu, type check, all pure tests (sense/r10/pt.sh), py_compile, commit both, copy the app into wt_emu ("App from claude/sense-fixes <sha>"). Final report: per item verdict, cause, fix, commits, last commit on each branch.
