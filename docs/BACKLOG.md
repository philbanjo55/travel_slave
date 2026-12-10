# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Mon 7 Dec 2026, evening ET. Every item has a fixed number (#1, #2 ...), the same as on the backlog page; numbers never change, new items get the next one (#41 on).
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on

| # | Item | Status |
|---|------|--------|
| #18 | **Things the emulator found** | Jenny Lake fixes (you: Yes, 8 Dec), test lane only. Replay of this week: fix 1 puts Jenny Lake Wed 9:15 AM, fix 2 Thu 7:15 AM, today's T leaves it out. 76 past weeks: a tie (fix 1 good shots +0.07 +/- 0.06 a week, 6 better / 4 worse; GOD 0, all-GOD weeks 65 in every arm; no rule breaks). Gauntlet done 8 Dec ~9:20 PM ET: 0 rule breaks, 0 notes broken, 0 route-less nights in all 72 runs, changes inside the noise. Faroes test done 10 Dec ~12:15 AM ET (33 periods x 3 arms, three independent checkers agree): a tie. Fix 1 GOD +0.06 +/- 0.06, good shots -0.06 +/- 0.06; both fixes GOD -0.06 +/- 0.06, good shots -0.36 +/- 0.40; S unchanged; no rule breaks, no worse days (no empty days, no early starts, waits unchanged). Fix 1 never fired on the Faroes (no case there), fix 2 on 62 of 495 nights; most changed nights are run-to-run variation. Left: rolled-back live tests on Teton Live / the robot trip, then your call. Nothing into T without your OK. Shane Cabins two numbers = not a bug; robot test = two test misses + one wording clash. |

Closed 10 Dec: #45 Yosemite setup (now the Yosemite tab on the backlog page). #7 and #8 park / road calls (you: no calls, taken off). #6 camera-look margin (no mixed morning in 5 days, too late for the trip; test copy stopped), #9 and #10 wording leftovers (not needed), #13 Jenny Lake after a 9 AM start (fixed by Jenny Lake at 5 h: the 8 Dec sleep-in test planned it in 12 of 12 weeks, starting 10:30-11:15 AM). #12 and #15 Faroes items moved to their own list: https://claude.ai/artifact/JWSJKn39a4MENFBD6fk3DP #44 stuck cameras (fixes A, B, C live since 8 Dec; A and B work on every trip, e.g. Yosemite's frozen Turtleback air-quality camera is marked stuck).

Shipped 8 Dec: #42 stop page day cards show T's own % in the white tag (~1:30 AM ET, work branch 354f2c0), #43 fold the day card to one line (~11:35 AM ET, work branch d120b95 = tested build).

Shipped 7 Dec evening: #41 Tell T resent-request guard (t-notes, live ~9:15 PM ET, sha 92338ddc = repo; migration 20261208010000 t_notes_reqs), #1 T fix + A (live in T 6:55 PM ET), #2 bug hunt round 2 fixes, #3 weather grid stop tap, #4 review top line, #5 score check (TEST app ~8:45 PM ET; solver-actions mark time deployed, sha 2d12971c = repo).

| # | Item | Status |
|---|------|--------|

## Next

| # | Item | Status |
|---|------|--------|

## Decision needed (you)

Nothing right now.

## Later (parked)

- #11 App walk-through, next sweep: `docs/tests/app_sense_tour/PARKED.md`.
- #14 Turn off the old comparison planners (after the trip).
- #16 Places page + Itinerary page (the app redesign), after the Teton trip.
- #17 Ideal light / sunrise-sunset per shot (parked 19 Nov).
