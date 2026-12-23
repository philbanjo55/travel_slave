# Storm chase: "be in before the storm" rule, plan written before the runs (23 Dec 2026)

Phil, 23 Dec: "we have to def arrive a day before the storm"; nights on site: "As many night as I want". No change to the live watcher until he approves.

Already seen on this data (so not blind): the first look in `yose_storm_before_storm_2026-12-23.md`, where one checker's rule (6 in 10, first clear day 3-8 days ahead, act on the last workable morning) gave 15 trips, 12 strict prizes with the big forecasts. That rule is the named candidate **B**. Because it was found on these winters, it is judged by leave-one-winter-out, by the 5-version set, and by three new checkers who rebuild it; live storms are the real proof.

## The constraint (applies to every rule, the baseline included)

- Decide on morning D from the forecast issued that morning. Travel on D+1 at the earliest.
- The travel day must be dry in the forecast, and the forecast storm must start after it.
- Stay through the storm to the first clear day and the day after. No limit on nights; if no prize by the aimed-at clear day + 1, stay up to 3 more days.

## Grading (truth)

- **In first:** the travel day had under 1 in of new snow on the valley floor (next morning's report, valley station, Hetch Hetchy where it is blank) and no floor snow of 1 in+ had fallen in this storm before it. Also reported with the stricter reading (any wet day counts as the storm).
- **Prize:** the strict prize (3 in+ in the two reports ending that morning, first clear day after it) on any full day on site.
- **Miss:** a trip with no strict prize. **Nothing:** no snow and no clear day worth it (ab.py's label).
- Winters: a trip belongs to the winter of its clear day. Big = gefs + gefs11 (about 10 winters); R5 = the 5-version set (20 winters; 9 in 10 = 5 of 5, 8 and 7 = 4 of 5, 6 and 5 = 3 of 5).

## What is compared

Baseline **A0** = today's GO (9 in 10 at 5 in+ with a dry day after, first clear day 2-7 days ahead) under the constraint.
Candidate **B** = 6 in 10, first clear day 3-8 days ahead, act on the morning the forecast has tomorrow dry and the first snow the day after.
Grid around them, for sensitivity and for leave-one-winter-out selection: share 0.5 / 0.6 / 0.7 / 0.8 / 0.9; window 2-7 / 3-8; timing last (the last workable morning) / now (the day after the first call) / hold (commit at the first call, travel the last dry day); amount 4 / 5 / 6 in; forecast snow day called by half or by 3 in 10 of the versions. 180 rules.

## Pass marks for B to be recommended over A0 (all of them)

1. Big, leave-one-winter-out over the grid (score = strict prizes a winter minus misses a winter): the held-out trips give at least 0.3 more strict prizes a winter than A0.
2. Big: B itself has a strict prize on at least 70% of its trips, and at most 1 trip in 10 "nothing".
3. R5: B (at 3 of 5) has more strict prizes a winter than A0 and a strict prize on at least 55% of its trips.
4. In first on at least 85% of B's trips with the big forecasts (floor-snow reading).
5. Resampling winters (big): B has more strict prizes a winter than A0 in at least 9 of 10 resamples.
6. Three independent checkers reproduce B's trips and outcomes from their own code.

If B fails and another grid rule passes 2-5 on the held-out winters, it is reported as a lead, not recommended.

## Gauntlet on B (reported whatever it shows)

By month; by nights on site; snow scale 15% lower / higher; a day-old run; forecast snow day at 3 in 10; travel the same day as the call; the 4 and 6 in amounts; in-first under both readings; each miss listed with what happened; how many days before the trip a first heads-up (5 in 10, first clear day up to 9 days ahead) showed; how often the trip overlapped a park closure cannot be tested (no closure record).
