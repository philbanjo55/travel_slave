# Look-around: a word where the number is already loaded (5 Dec 2026)

Phil, 5 Dec 2026: "Look around and make sure stuff like this doesn't happen" (after the stop page's day cards said
"Not planned" while each day's chance was loaded). Two independent reviewers (A, B; B never saw A's list), read-only,
on `claude/stop-day-odds`. Key claims checked in the code (stopHint.ts 30-53, DayTimeline.tsx 322-336, daySky.ts 36-44,
StopWeatherCompact.tsx 155-168, TripScreen.tsx 1032-1036): all as described. Display only; T unchanged by every item.

| # | Where Phil sees it | Now | Could show | Found by | Rec |
|---|---|---|---|---|---|
| 1 | Trip page, struck-through row T leaves out | "T moved it to Wed", no number | "23% here · T: Wed 61%" | A, B | fix |
| 2 | Trip page Try / Better chips | "Try 10:45 AM · Good bet"; no chip for 41% -> 68% (same word) | "Try 10:45 AM · 68%", chip on a real gain | A, B | fix |
| 3 | Trip page moved row | "was 7:30 AM · Long shot -> Good bet" | "was 7:30 AM · 34%" | A, B | fix |
| 4 | Trip card / stop page, rated row added or moved after T planned | sky words, no number; stop page "No chance for this stop at this time." | the sky's chance at his time | A, B | fix |
| 5 | Trip card, row whose time has no T visit within 20 min | the chance of another time of day | the chance at the row's own time | A (note), B | fix |
| 6 | Stops page | "Best: Sat · Good bet"; nothing when T doesn't plan it | "Best: Sat · 72%" | A, B | fix |
| 7 | Stops page / stop page / Better chip | best day can be a day with no forecast (typical light) | only forecast days count as best | A, B | fix |
| 8 | Stop page hour strip "Chance the peaks are out, by hour" | shaded bars only | % under each bar | B | fix |
| 9 | Day Details "Morning: 5 of 6 say peaks hidden" | count only (the % is computed and dropped) | "· 41%" | B | fix |
| 10 | Stop page best window "peaks out in 5 of 6 forecasts" | count | the % | A, B | fix |
| 11 | Day bar / Accept "Not in T's week: ..." | names + tier | each place's best day % | A | Phil's call |
| 12 | Old Planner (menu): Subjects blank cells, Plans "Toss-up -> Good bet", Map words | words / blanks | numbers | A, B | leave (old screens) |
| 13 | Main app stop section (not the TEST app) | "Good bet at your time", "not in T's plan" | numbers | A | leave (main app) |

Part of the day-odds fix itself (A3 / B2): every day card now shows the same reading (the day's best daylight chance,
d24929a); the green outline marks the day T goes, not the highest number.
