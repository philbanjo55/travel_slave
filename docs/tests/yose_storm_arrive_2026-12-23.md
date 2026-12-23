# Storm chase: the "be in before the storm" rule, full test, 23 Dec 2026

Phil, 23 Dec: "we have to def arrive a day before the storm"; nights: "As many night as I want"; "No changes until I approve ... to the final watcher". Nothing live was changed.

Plan and pass marks written before the runs: `yose_storm_arrive_prereg.md`. Harness `tools/yose_storm/arrive.py` (main / grid / gauntlet), closures `closures.py` + `truth/closures.csv`; outputs `tools/yose_storm/results/arrive_*.txt`, `closures.txt`. Three independent checkers: two rebuilt the rule from the raw forecast files with their own code (same trips, trip for trip), one went through each trip day by day.

## The rule tested (B)

On morning D: at least 6 in 10 forecast versions call 5 in+ of snow then a dry day, first clear day 3-8 days ahead, AND the forecast has tomorrow dry with the first snow the day after. Then fly tomorrow, stay through the storm to the clear day and the day after. A0 = the same with today's GO level (9 in 10, clear day 2-7 days ahead).

## Results (big forecasts, 9.6 winters; R5 = 5-version set, 20 winters)

| | Trips | In before the snow | Strict prize on paper | Park open on the prize day | Nothing | Days on site |
|---|---|---|---|---|---|---|
| B, big | 15 (1.6 a winter) | 15 | 12 | **9** | 0 | 5.9 (3 to 9) |
| A0, big | 7 (0.7 a winter) | 7 | 7 | 6 | 0 | 4.6 |
| Old plan (GO, arrive on the storm's last day), big | 23 | drives in snow every time | 20 | 16 | 0 | 2 |
| B, R5 | 38 (1.9 a winter) | 37 | 30 | no closure record that far back | 3 | 6.2 |
| A0, R5 | 5 | 3 | 5 | | 0 | 5.2 |

By how many versions agreed on the decision morning: 9 in 10 or more, prize 7 of 7 (R5: 17 of 18); 6 to 8 in 10, prize 5 of 8 (R5: 13 of 20, with all 3 "nothing" trips).

## Pass marks

1-5 are met on paper (held-out +1.04 prizes a winter; 12 of 15 = 80%, nothing 0; R5 30 of 38; in first 15 of 15; B ahead of A0 in 99% of winter resamples). Mark 6: three checkers reproduce. **With the park closures counted B is 9 of 15 = 60%, under the 70% of mark 2.** The checkers' verdict: recommend with conditions, not as tested.

## What the checkers found

- **Park closures (dates checked on the web, `truth/closures.csv`):** the park was closed during 5 of B's 15 stays: 19-31 Jan 2021 (wind damage; could not have entered), 25 Feb - 17 Mar 2023 (two trips: one sent out mid-storm, one could not enter), 1-3 Mar 2024 (told to leave by noon 1 Mar; back in on the 3rd, prize on the 4th still reachable), 19-20 Feb 2026 (whole park closed on the prize day). Three of the last four winters. A room inside helps sometimes, not always (`lodge_guests` column): Feb 2026 guests with a reservation inside were allowed to stay, with the Valley Lodge and the Ahwahnee open; Mar 2024 everyone was sent out by noon 1 Mar and the park hotels closed and refunded; 2023 the park and its lodging shut for three weeks (guests already inside: not confirmed). As a lodge guest B is 10 of 15 and A0 7 of 7.
- **No look-ahead.** Only the run issued that morning is used; day alignment checked; the extra "afternoon of the decision day" reading changes nothing.
- **In first holds:** no trip had 1 in+ of snow on the travel day or the two days before, at either station.
- **One day's notice.** If the flight slips a day, 6 of 15 trips drive in during snow (9 of 15 still in first; 5 by the strict reading). 5 of 15 came with no heads-up before the "fly tomorrow" morning. A rule asking for two dry days first gives 9 trips, 8 prizes.
- **The clear day runs late.** 7 of the 12 prizes came the day after the forecast clear day. The "up to 3 more days" never produced a prize with the big forecasts (3 of 30 on R5). The Feb 2023 miss would have been a prize by re-aiming each morning on site.
- **Prize quality:** 5 excellent, 2 good, 5 thin (the March ones melt fast). 7 of 15 trips are in March.
- **The trip count is soft:** 6 of the 15 sit within 15% of the 5 in line (snow scale x0.85: 9 trips, 7 prizes), and the scale is fitted on the same winters. B's whole gain over A0 comes from 2017-2018 and 2021-2023; in the last three winters B and A0 are the same 3 trips.
- **Storms B could not fly for:** 8 of the old plan's 20 prizes: second and third storms of a wet spell (no dry day to get in) and three calls that sat at 48-57% on the one workable morning.
- **A looser rule** (5 in 10, 4 in) gives more trips at about the same rate (big 20 trips, 18 prizes; R5 55 trips, 41 prizes, 7 nothing): a lead to track, not to adopt.
- **Leaving:** snow falling on the departure day on 2 of 15, fresh snow on the roads on 5 more.
- **The European set** (3 winters): B 2 trips, 2 prizes; it neither supports nor contradicts.

## Honest numbers for B

About 1 to 2 trips a winter, about 6 days on site, a prize about 3 in 4 before closures and about 6 in 10 with them. When 9 in 10 versions agree on the decision morning it is near certain on the forecast side; at 6 to 8 in 10 it is about a 6 in 10 bet.

## Proposed changes to the watcher (none applied; Phil decides)

1. Count only the forecast versions that arrived; print "N of M arrived" (from the A/B test).
2. Build every message around being in first: the forecast storm start, the last dry day to travel, and a **FLY TOMORROW** call on the morning the forecast has tomorrow dry and the snow the day after.
3. Show how many versions agree with every call: 9 in 10+ = strong; 6 to 8 in 10 = a 6 in 10 bet. Which of the two he flies on is Phil's call.
4. A heads-up level (5 in 10, up to 9 days ahead) so the car hold and the room look start before the fly-tomorrow morning.
5. A closure line in every message: read the park's alerts; when 2 ft+ is forecast on the floor or a blizzard warning is out, say the park may close and to hold a room outside the gate.
6. On site: re-aim every morning; stay to the first clear morning the current forecast shows and the day after.
7. Read the forecast to hour 240 (the 3-8 day window needs it; the watcher reads to 216 today), and replay the new reading on the stored European and American days before it goes live.
8. No change to the snow amount or dryness tests. The first live storms are the real proof.
