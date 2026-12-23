# Storm watcher: A/B tuning and gauntlet, 23 Dec 2026

Phil, 23 Dec: "Run more tests a b testing a full scope gamut tuning and testing of the weather watcher"; "No changes until I approve ... to the final watcher". Nothing live was changed by this work: `watch.py`, `rule.json` and the scheduled task are as they were after the audit.

Plan and pass marks, written before any variant ran: `yose_storm_ab_prereg.md`. Harness `tools/yose_storm/ab.py`, gauntlet `gauntlet.py`, lost versions `lost_versions.py`, live-code replay `replay_watch.py`; outputs in `tools/yose_storm/results/` (`ab_one.txt`, `ab_grid.txt`, `gauntlet.txt`, `lost_versions.txt`, `replay_watch.json`). Three independent checkers rebuilt the numbers with their own code and reviewed the conclusions; what follows is what all three support.

Grading everywhere: the strict prize (3 in+ in the two reports ending that morning, first clear day after it). R5 = the 5-version forecast, 20 winters. Big = the 31- and 21-version forecasts, about 10 winters, the kind the watcher reads.

## Bottom line

1. **Keep the alert rule.** Nothing beat it reliably on winters it had not seen. 21 single changes and a grid of 864 rules were tried.
2. **One fault in the watcher, from my own audit fix.** It counts a forecast version that did not arrive as a "no". With 10% missing it would lose about 9 of 23 GO trips; with 13% or more missing it can never say GO, and it says nothing about it. Every tested number counted only the versions that arrived. Proposed fix below; not applied.
3. **"Arrive a day earlier" is not a new finding.** Its whole gain came from GOs with only 3 days' notice, where the clear morning came a day before the tested trip started. The live watcher already calls GO from 2 days ahead, and with that window the extra day wins nothing.
4. **Short-notice GOs are the weak spot.** With the big forecasts all 4 misses in 23 trips were GOs that first showed 3 days ahead (4 of 8 hit); GOs showing 4-6 days ahead hit 15 of 15. Too few for a rule, and the 5-version set does not show it (11 of 20 against 14 of 21).

## Baseline (all three checkers reproduce exactly)

| Rule A, 2 days on site | R5 | Big |
|---|---|---|
| Book 3-6 days ahead (as tested in the audit) | 25 of 41 (61%), nothing 2 | 19 of 23 (83%), nothing 0 |
| Book 2-7 days ahead (as the live watcher calls GO) | 33 of 47 (70%), nothing 2 | 20 of 23 (87%), nothing 0 |

Ranges from resampling winters: R5 45-78%, Big 63-93%. Best guess for the live watcher about 80%.

## One change at a time (strict prizes of trips)

| Change | R5 | Big | Reading |
|---|---|---|---|
| A (today) | 25 of 41 | 19 of 23 | |
| Need 4 in | 36 of 60, nothing 8 | 20 of 25 | worse |
| Need 6 / 7 / 8 in | 18 of 28 / 14 of 23 / 9 of 16 | 14 of 18 / 14 of 16 / 11 of 12 | fewer trips, same rate within noise |
| 8 in 10 versions | 43 of 72, nothing 7 | 20 of 27, nothing 2 | worse |
| Said two mornings running | 11 of 17 | 14 of 18 | no gain |
| Stricter dry afternoon | 17 of 34 | 15 of 16 | mixed |
| Cold guards (+1, 0, -1 C) | 20 of 32 / 15 of 27 / 13 of 22 | 16 of 20 / 14 of 17 / 10 of 13 | no gain |
| 5 in in the last two reports | 14 of 17 | 7 of 7 | higher rate, but about half the GOs (no GO in 3 of 9 big-forecast winters) |
| Book 2-4 days ahead | 31 of 42 | 20 of 23 | same effect as the live 2-7 window |
| Arrive a day earlier, 3 days | 30 of 39 | 20 of 23 | see below |
| Arrive a day earlier, 2 days | 23 of 41 | 12 of 23 | much worse |

## The grid, on winters it had not seen

Best rule picked on the other winters, graded on the winter left out: 2-day stays R5 21 of 36 (58%), Big 10 of 14 (71%), against A's 61% and 83%. The checkers showed this is noise, not a loss: other ways of splitting the winters give 57-77% and 69-85%. Fair reading: tuned rules are **not shown better** than A. The only alternative with a real trade is the stricter amount (5 in in the last two reports): 24 of 34 and 11 of 11 on unseen winters, at about half as many GOs. By the pre-registered marks it fails (strict prizes a winter with the big forecasts fall 47%).

## The extra day

| Days of notice when booked | R5: A, then a day earlier | Big: A, then a day earlier |
|---|---|---|
| 3 | 11 of 20, then 16 of 18 | 4 of 8, then 5 of 8 |
| 4 or more | 14 of 21, then 14 of 21 | 15 of 15, then 15 of 15 |

With the live 2-7 window: R5 33 of 47 with 2 days, 33 of 44 with the extra day; Big 20 of 23 both ways. So a third day is worth nothing measurable once a GO two days ahead is acted on. What matters is being in the valley by the morning two days after the alert when a GO comes late.

## Gauntlet (rule A, strict prize)

- By month, storm temperature, storm size, El Niño / La Niña, snowy / dry winter, first GO of the winter: no slice is reliably different. Both "nothing" trips were in the warmest third of storms (R5).
- Snow scale 15% lower / higher: R5 18 of 31 / 27 of 49, Big 15 of 19 / 20 of 24. The rate holds; the number of GOs moves.
- A day-old run (today's run late): Big 16 of 18, R5 21 of 32; a fifth of the trips disappear.
- Other truth readings: valley station only R5 20 of 28, Big 14 of 18; Hetch Hetchy only 23 of 40, 20 of 23; no cameras 26 of 41, 19 of 23.
- Still GO the next morning: Big 13 of 15 when yes, 6 of 8 when no; R5 9 of 11 and 16 of 30. Weak evidence, same direction.
- Get ready before GO (big forecasts): came first for 17 of 23 GO trips, 1-4 days earlier; 6 GOs came with no get-ready first. About 2 in 3 get-ready spells became a GO (31-version forecast 11 of 12; the older 21-version one about half).
- The live watcher's own code against the test on stored days: 385 days, 0 differences in GO; a checker's fully independent rebuild matched every count (3,080 cells) on 384 days, the one odd day being a stored run missing its last hours (the watcher fell back to the day before, as designed).

## Lost versions (big forecasts, 23 GO trips with complete data)

| Versions lost | Missing = no (watcher today) | Arrived only (as tested) | Arrived + guard |
|---|---|---|---|
| 4% | 22.2 | 23.3 | 23.3 |
| 10% | 14.4 | 22.6 | 22.6 |
| 15% | 0 | 22.9 | 19.9 |
| 20% | 0 | 23.1 | 14.9 |

GO trips complete data would not have called: 0.1 to 0.3 of 23 (arrived only), 0 to 0.3 (guard). Guard = the versions calling it must also be 8 in 10 of the full set (40 of 50, 25 of 31). The stored runs are complete, so this has never happened in the record; it is a stress test.

## Proposed changes (none applied; Phil decides)

1. **Count the versions that arrived**, use a run when 8 in 10 arrived, keep the guard, and always print "N of M arrived" (status partial when any is missing). This puts the watcher back on the rule every tested number was made with.
2. **Say the notice in the message**: a GO first seen 2-3 days ahead is flagged "short notice, less sure"; a GO seen 4+ days ahead is not. Information only, no change to when GO is called.
3. **Quote the live window's numbers** in `rule.json` (GO 2-7 days ahead: 70% and 87%), and fix the wrong comment ("as in the test").
4. No change to amounts, shares, dryness or the booking window.

## Departures from the plan (found by the checkers)

- The split of the grid into 2-day / 3-day classes, and the unit of pass mark 4 (per forecast set or pooled), were not fixed in advance. Read per set, as the plan's tables are, no challenger passes.
- "Said twice" on the 5-version set was mapped to 5 of 5 on both mornings (no slack); with 4 of 5 the day before it is 20 of 31, the same rate.
- The 3-against-4+ days split and the 4% and 15% lost-version levels were added after seeing results; they are reported as such.
- The first get-ready count used leads 2-8 and counted trips with no get-ready as "0 days"; fixed (2-7; 17 of 23, not 18).
- Faults fixed in the test scripts (not the watcher): ECMWF version count 51 to 50, winter thirds cut over winters, the lost-version rows for the 5-version set removed (10% of 5 is none).

## Rerun

```
cd tools/yose_storm
python3 ab.py base && python3 ab.py one && python3 ab.py grid
python3 gauntlet.py --json results/gauntlet.json
python3 lost_versions.py
python3 replay_watch.py
```
