# NBM as a second trigger: plan and pass marks (written 24 Dec 2026, before any outcome was read)

## What I had already seen when this was written (honest list)
- The three test write-ups and the reviews write-up (the prize-day list 2017-2026 and how the watcher did on each;
  the reviewer's two NBM claims: Dec 2026 "5-7 in on five mornings", Feb 2026 "36 in, 30 fell, watcher read 20").
- The watcher's own verdict on every stored morning (run_watcher.py: 959 mornings, 4 FLY, 7 POSSIBLE, 51 LATE, 20 HEADS-UP).
- Two scraps of NBM numbers seen while finding out how the archive is laid out: one Wawona text record (25 Jan 2021,
  07 UTC) and the 13 Feb 2026 07 UTC grid values at the valley (used to check that the 11 UTC cycle equals the 07 UTC one).
- No NBM reading of any prize window, call morning or control morning. No threshold below was tried on anything.

## The reading (fixed now)
- Run: the 07 UTC cycle of morning D (the last cycle that takes in new long-range model runs; complete on the host about
  08:35 UTC = 3:35 AM Eastern; the hourly cycles after it, to 11 UTC, repeat it beyond 36 hours: checked on one day).
- Place: the 2.5 km grid point nearest 37.7456 N 119.5936 W (0.6 km away).
- Six-hour periods ending 18 UTC D, 00, 06, 12, 18 UTC D+1 ... to 00 UTC D+10. "Report day n" = the four periods ending
  18 UTC (10 AM Pacific) of D+n, as the watcher's days.
- Snow on the valley floor in a period = the cell's snow (ASNOW) if the snow level (SNOWLVL) at the end of the period is at
  or under 1,250 m (4,100 ft), else 0. This is the reviewer's method. No scale factor.
  Winters 2020-21 and 2021-22 have no snow-level grid: the snow level is taken from the NBM text bulletin for Wawona
  (WWNC1, 100s of ft, every 12 h, to hour 185; in between by straight line; beyond hour 185 held at the last value).
- dry(n): precipitation 12-18 UTC of D+n at most 2.0 mm and 18-00 UTC at most 1.0 mm.
- snow day (n): floor snow in report day n+1 of 0.1 in or more, or more than 1.0 mm 18-00 UTC of D+n. (As the watcher.)
- NBM calls a clear day L days ahead at k in (k = 5, and 3 as the second reading) when, for j = L or L+1:
  dry(j), floor snow of reports j and j-1 at least 0.1 in, and of reports j, j-1, j-2 at least k in.
- storm start for that clear day: the first of the unbroken snow days ending at the last snow day before it (watcher's rule).
- Levels: NBM-FLY(k) = a call with L in 3..8, storm start = D+2, tomorrow not a snow day.
  NBM-LATE(k) = a call (L 2..8) with the start today or tomorrow (or tomorrow a snow day).
  NBM-AHEAD(k) = a call (L 3..9) with the start 3 or more days off. NBM-SEES(k) = any of the three.
- Storm total = the largest floor snow in three report days running, days 1-9 (and the same on the cell's unfiltered snow).
- Sky cover (TCDC) at 18, 21, 00 UTC of the called clear day is read and reported; it is not in the primary rule.

Variants named now, reported as sensitivity only: snow level bar 1,220 / 1,400 m; snow level as the mean of the period's
start and end; afternoon dry bar 0.3 / 2.5 mm; a clear day that also needs mean sky cover of 70% or less.
Primary = 1,250 m at the period end, 1.0 mm, 5 in.

## Mornings
- A: the 8 mornings before each clear-with-fresh-snow day since the grid archive begins (30 Sep 2020): the 21 strict prize
  days of the station record from 9 Nov 2020 to 20 Feb 2026, and 22 Dec 2026 (cameras).
- B: every watcher FLY TOMORROW, POSSIBLE, LATE, HEADS-UP (and UNDER THE BAR) morning.
- C: 150 other stored winter mornings (Nov-Mar, Nov 2020 to Mar 2026) drawn at random with seed 20261224, without
  looking at anything about them. If bandwidth allows, the cheap first stage (cell snow) is then extended to every stored
  winter morning, so that the trigger's trips are a full list; C stays the stated false-alarm sample.
- Controls with under 2 in of floor snow in any three report days cannot call anything: for them precipitation and sky
  are not fetched.

## Grading (as arrive.py)
Trip = fly D+1, on site D+2 to the called clear day + 1, up to 3 more days if no prize yet. Prize = chase.payoff_strict on
a day on site. "In first" = under 1 in fell on the travel day and on the unbroken snow days before it. Closures from
truth/closures.csv, counted both ways. Per winter rates; ranges by resampling whole winters (2021-2026).
Dec 2026 can be graded only by the cameras (22 Dec = prize).

## The five questions
(a) Detector: per prize day, the earliest morning NBM-SEES(5) and (3) for that clear day (called day within X-2..X+1),
    whether an NBM-FLY morning existed (a dry day left to get in), against the watcher's level on the same mornings.
(b) Own trigger NBM-FLY(5) (and (3)): trips, prizes, misses, nothing, in first, false alarms on C.
(c) Confirm / veto: the watcher's FLY and POSSIBLE mornings against NBM-SEES the same morning; would "NBM under 3 in" have
    removed misses without removing prizes; would "POSSIBLE + NBM 5 in" have picked the prizes.
(d) The prize storms the watcher called only LATE, POSSIBLE or under the bar since Nov 2020: how many get an NBM-FLY
    morning that ends in a prize with him in first.
(e) Storm totals: NBM floor and cell totals 1, 2 and 3 mornings before each storm of 3 in+ against what the station
    measured; the watcher's own storm snow on the same mornings; and the 3-day total as a closure-risk bar against the
    snow closures (Feb 2023, Mar 2024, Feb 2026).

## Pass marks
Second trigger (adopt as a call of its own) needs ALL of:
 1. NBM-FLY(5): at least 4 trips in the six winters; strict prize on at least 75% of them; no more than 1 "nothing".
 2. At least 2 prize storms caught that the watcher's FLY TOMORROW did not catch, with no more non-prize trips than added prizes.
 3. In first on at least 90% of trips.
 4. No more than 1 NBM-FLY(5) among the 150 control mornings that ends without a prize.
 5. Resampling winters: the prize rate's lower end (10th percentile) at least 50%.
 6. The method's floor snow within a factor of 1.5 of the station on at least two thirds of the storm days tested
    (else the 5 in line means something else than it says).
Information line (show NBM beside the watcher, no call) needs: NBM-SEES(5) on at least half of the prize storms the watcher
 had only LATE / under the bar, at least 2 mornings before the prize, and not on more than 1 in 10 control mornings
 without a 3 in+ snow following.
Closure line needs: NBM's storm total (floor or cell) flags the snow closures of Feb 2023, Mar 2024 and Feb 2026 at least
 2 mornings before, with no more false spells than the watcher's present 16 in bar (1 false spell in 6 winters), and the
 total within a factor of 1.5 of the fallen snow in at least two thirds of storms of 6 in+.
Nothing: none of the above.

If a variant does better than the primary, it is reported as a lead found after the fact, not as a result.
