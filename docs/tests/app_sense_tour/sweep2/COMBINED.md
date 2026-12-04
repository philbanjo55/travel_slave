# Walk-through sweep 2 (3-4 Dec 2026): combined list for Phil

Tours 47230539225 / 47230543129 (app = work branch be71642), Teton Live's last evening (Thu 3 Dec ~5 PM MST).
Three fresh reviewers (A trip pages, B stop pages, C other screens; none saw PARKED.md), 41 claims; fact-check
`verify_sweep2.json`: 34 confirmed, 6 data, 1 unproven, 0 wrong, 0 regressions (all pre-existing).
Rec = my recommendation; Phil decides each.

| # | problem (claims) | parked | rec |
|---|---|---|---|
| 1 | Last evening: bar says "Re-plan from tomorrow on ... covers every day left" (A-1, C-1, C-8) | new | fix (app: trip-over state) |
| 2 | Unmarked past stop: "Done" on the day page, "Not marked" on its page, "to shoot" on Stops (A-2, B-1, C-3, B-15) | R4-1/N7-4 word | fix (one word everywhere) |
| 3 | Past days keep amber drive warnings; overlap size wrong (A-3, B-5) | N8-2 | fix |
| 4 | Teton Live has leftover entries from old Accepts: same place twice, Sleep after a 41-min drive (A-4, C-2, A-5, A-8); real trip clean | new (data) | fix (set aside on Teton Live) |
| 5 | "Sleep" rows before dinner / mid-afternoon (A-6) | new (data) | Phil's call |
| 6 | Today's finished stops faded, earlier days not (A-7) | new | fix |
| 7 | Ski stays: past outings after dark with no word; "~4 h" ski vs "6h 30m" stay (A-9, B-16, C-4) | new | fix |
| 8 | Glacier View "Nailed" shown on Thursday's tile, nailed Sat (B-2) | new | fix |
| 9 | Peaks words: "Sources unsure" at 0 of 6 out; "Even at 7:45" with no number; Jenny two "best" times (B-3, B-4, B-9) | new | fix |
| 10 | Weather age says 47 min while the peaks words are 8 h old (B-6) | new | fix |
| 11 | Stop chart: "BEST" and "YOU" drawn on top of each other; no YOU mark before first light (B-7, B-8) | new | fix |
| 12 | Weather words: "low cloud 57% · mostly high cloud"; More panel shows hPa / Open-Meteo / model talk (B-10, B-14) | new | fix |
| 13 | Stop notes disagree with the app (sunset 4:58 vs 4:46, "18 mi" = 18.6 km) and use internal words (B-11, B-12) | new (data) | Phil's call (his notes) |
| 14 | A Tuesday visit's page opens on Thursday's camera picture with no day (B-13) | new | fix |
| 15 | 3D says "in the sun" while every source says peaks hidden (B-17) | new | fix (say "if clear") |
| 16 | Old Planner screen: Plans / Map don't show the day; "OUT OF 10" with no numbers; "My guesses"; empty Subjects (C-5..C-8) | new | fix |
| 17 | Cameras: black picture read as "peaks hidden"; stuck time without day; last daylight hour's pictures hidden; "0.2 km" from what (C-9, C-10, C-12, C-13) | N7-6 part | fix |
| 18 | Trips list counts the robot trip in "3 running"; Chapel name cut (C-14, C-15) | new | fix |
| - | C-11 Kelly "live" picture at dusk (unproven) | - | watch |
| - | Test gap: the Feeds airport / data-age sections never reached (swipe limit) | - | fix the test |
