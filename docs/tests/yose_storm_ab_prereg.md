# Storm watcher A/B tuning and gauntlet: written down BEFORE any variant is run (23 Dec 2026)

Phil, 23 Dec 2026: "Run more tests a b testing a full scope gambit tuning and testing of the weather watcher".
Baseline A = the live rule (`rule.json`): GO when 9 in 10 versions (5 of 5 with the 5-version forecast) call 5 in+ of
snow in three reports with a dry day (4-10 AM <= 2.0 mm, 10 AM-4 PM <= 0.3 mm), book the 2-day trip whose first day is
3-6 days ahead with the highest share, one trip at a time.

## What is graded (fixed)
- Primary prize: STRICT = fresh snow (3 in+ in the two reports ending that morning) on the FIRST clear day after it
  (`chase.payoff_strict`). Also reported: the first, looser prize and the floor (Hetch Hetchy stands in only at 6 in+).
- Per rule and forecast set: trips a winter, strict prize %, "good" % (strict prize or a clear day with 1 in+ fresh),
  nothing %, strict prizes a winter.
- Sets: 5 versions 2000-2019 (R5), 31 versions Nov 2020 on (G31), 21 versions 2017-2020 (G11). "Big" = G31 + G11, the
  kind the watcher reads. The 51-version European set is the same three storms as G31's last three: shown, never
  counted as separate evidence. Scales fixed per set (0.740, 0.725, 1.348, 0.907).

## The knobs (one at a time against A, then a small grid of the ones that show something)
1. need: 4, 5, 6, 7, 8 in
2. share: big 0.8 / 0.9 / 1.0; R5 4 of 5 / 5 of 5
3. said twice: the forecast of the day before must agree (share - 0.1) for the same days
4. dry afternoon limit 0.1 / 0.3 / 1.0 mm; dry morning limit 0.5 / 2.0 mm
5. cold guard: a version counts only if its precipitation-weighted 850 hPa temperature over the two reports is at or
   under +1 / 0 / -1 C (the audit: both empty trips were the warmest forecasts)
6. two-report amount (a + b >= need) instead of three (the strict prize looks at two reports)
7. booking window 2-4, 3-5, 3-6, 4-7, 2-7 days ahead
8. trip length 2 or 3 days; arrive one day earlier (2 or 3 days)

## How a winner is chosen (so tuning does not flatter itself)
- Score of a rule = mean of (strict prize % on R5, strict prize % on Big), only for rules with at least 1.2 trips a
  winter on R5 and at least 1.0 on Big. Tie: more trips.
- Honest estimate: leave one winter out (out of all sets at once), pick the best-scoring rule of the grid on the other
  winters, grade it on the winter left out; pool the left-out trips.
- A challenger replaces A only if ALL hold: (1) its left-one-winter-out strict prize % beats A's by 5 points or more,
  pooled; (2) it does not lose to A on R5 and on Big taken separately; (3) "nothing" is not higher; (4) strict prizes a
  winter do not fall by more than a quarter; (5) resampling winters, it beats A at least 9 times in 10; (6) three
  independent checkers reproduce it. Otherwise A stays, and that is reported as the result.

## The gauntlet (for A and for any winner)
By month; by lead at booking; warm / middle / cold storms (forecast 850 hPa temperature terciles); small / big storms
(forecast median snow); snowy / dry winters and El Nino / neutral / La Nina; first GO of a winter vs later; signal
still there the next morning vs gone; each forecast set; truth readings (looser, strict, floor, valley station only,
Hetch Hetchy only, no cameras); scale +/- 15%; 10% and 20% of versions lost; a day-old run; the live watcher's decision
code replayed on every stored day against this test (0 differences expected). Also: how often GET READY comes before
GO and how much earlier; why each strict miss missed.
