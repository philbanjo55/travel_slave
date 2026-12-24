# Emulator checks that fail inside green runs (23 Dec 2026)

Phil, 23 Dec 2026: "Look into it". GitHub shows an emulator job green even when checks inside it print `CHECK <name> FAIL`.
Run 51473734277 (emu2 dd67061, 24 Dec 00:31 UTC = Wed 23 Dec evening in Jackson) had 10 failed checks; run 51452502016
(the day before's app) had 17, 9 of them the same. Three independent checkers (reports 1-3 here, none saw the others)
read the test code, both runs' logs and the live data. Nothing was changed.

## Result: none of the ten is an app problem (3 of 3 agree on every check)

| check | why it failed | kind | agree |
|---|---|---|---|
| o3-added-opens-day | the app says "T goes Thu 9:30 AM · no row of yours ahead" (right, by design); the test only accepts "... · your row is ..." | test out of date | 3/3 |
| proof-NEWER6 | the app drops "overlap" words on a finished day on purpose; the test still wants them on Tue 22 Dec, now finished | test out of date | 3/3 |
| proof-LA-strip | the test cuts labels at 90 characters; "the day you opened" ends at character 97 | test's own fault | 3/3 |
| dr-teton-readonly | the app did return to the trip page; the test takes the trip page's "Review your day" button for the review screen | test's own fault | 3/3 |
| proof-R3-7 | the only "4/10" on screen is Thursday's day chip, not the finished day; the test's chip filter let it through (exact slip: one checker's reading, likely) | test's own fault | 3/3 |
| proof-R3-1 | the card borrowed the hotel row's 7:00 AM reading (4°F); the test only compares with photo stops' readings (5°F) | test's own fault | 3/3 |
| wg-cloud-mark | the test reads only the first screen; the one "fine in cloud" place (Emily's Pond Levee) is the last of 17 rows | test's own fault (likely) | 3/3 |
| offo3-tcard-number | the test opened the hotel row "... — Check Out" (the last day's first row), not a photo stop | test's own fault, last day only | 3/3 |
| robot-tell-next-tab | the test opens "the day after the card"; the card was the trip's last day, so there is no 25 Dec tab | test's own fault, last day only | 3/3 |
| wg-real-3-days | the test expects "No forecast" on the real trip's first 3 days; the forecast now reaches them | the calendar | 3/3 |

Failed the day before, not on the 23rd (one line each, less certain): spot-done-photo, o3-settings-open, proof-X6,
proof-S11 = timing in the test or a slow load; wg-fo-fewer = the day's data; tell-button-on-card, proof-R3-4c = the test
switches to tomorrow at 5 PM while the app calls today done earlier; proof-N5-7 = test out of date (it was skipped on the
23rd, not passed, and will fail again).

## Seen on the way (not one of the ten)

1. **"After sunset" on morning rows of finished days** (2 of 3 checkers, and the code read confirms it): a row that
   starts before sunrise on a day that is over reads "After sunset" (Tue 22 Dec 6:30 AM Taggart Lake, 7:30 AM Snake River
   Overlook; sunrise 7:54 AM). `afterSunset()` in `src/components/planner/DayTimeline.tsx` is true whenever the sun is
   down at the row's start. The person using the app sees this. No check covers it.
2. **Two temperatures for one visit** (1 of 3, not confirmed): Cunningham Cabin at T's Thu 9:30 AM read 13°F on the
   trip-page card and 19°F on its stop page six minutes apart. Not looked into further.
3. On an exact tie in time the card's borrowed temperature takes the first stop on the list, not the nearer one (1°F
   here; a nit).

## Not determined

- proof-R3-7: the exact slip in the test's filter (the screen is right).
- wg-cloud-mark: whether the test would find the mark with the row on screen.
- Why the Feeds page was still loading after 10 s in the earlier run.

Nothing is fixed. Phil decides.
