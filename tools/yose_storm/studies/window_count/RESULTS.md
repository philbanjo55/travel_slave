# Window count, snow bar, two runs, eleven versions: backtest results (24 Dec 2026)

Backtest only. Nothing in the live watcher, `rule.json`, `message.py`, `chase.py`, `arrive.py` or anywhere outside this
folder was changed. Plan written before the runs: `PLAN.md`. Scripts: `wclib.py` (harness), `s0_reproduce.py`,
`s1_variants.py`, `s2_diag.py`, `s3_confirm.py`, `s4_refc11.py`, `s5_report.py`. Numbers: `results_*.json`, `out_*.txt`.

## Read this first

1. **The baseline reproduces exactly.** With arrive.py's own `trips()` and with this folder's harness (same trips, trip
   for trip): A0 (9 in 10, clear day 3-8 days ahead) = 8 trips / 8 strict prizes, 7 with the park open; B (6 in 10) =
   15 / 12, 9 with the park open. On the 5-version set: A0 5 / 5, B 38 / 30 with 3 "nothing".
2. **The stored rule already counts a two-day window.** The brief took A0 to count versions that clear on EXACTLY the
   target day. It does not: `arrive.fires` calls `ab.share` with `trip=2`, so a version counts if it calls the prize on
   the target day OR the day after (the live watcher's `clear_day_window`). The brief's window (a) IS A0 / B. Counting
   the exact day only would have given 4 strong calls, not 8.
3. **At 9 in 10, no wider window adds a single trip on the big forecasts.** Day before to day after, day before to two
   after, any day 3-9 ahead: the same 8 trips, the counts move by one version at most. The versions that do not call a
   storm are mostly short of snow, not a day off on the clearing (below).
4. **No variant is a clear improvement.** Everything that adds trips adds them at about the rate of today's POSSIBLE
   grade (roughly 2 prizes in 3), mostly on storms B already flies. Differences between variants are one to three
   trips; that is not a result. 123 variants were run on the same ten winters every earlier test used; some will look
   good by luck.
5. **Asking for two runs in a row would have lost half of the strong calls** (4 of 8, all prizes).

## Summary table (big forecasts: 21 versions Jan 2017 - Mar 2020, 31 versions Nov 2020 - Mar 2026, 9.6 winters)

Prize = the strict prize somewhere in the stay (arrive.stay: through the aimed clear day + 1, then up to 3 more days).
Park open = a strict prize day of the stay on which the park was open (truth/closures.csv). Wasted = trips without the
prize; in brackets those with nothing at all. In first = floor reading of "in before the snow". Prize mornings caught =
the truth's strict prize mornings (38 in the period, two of them in early April) that fall inside some trip's stay. New
storms vs A0 = trips on storms A0 did not fly at all. 2017-21 = winters to 2021 (4.6 winters), 2022-26 = 5 winters.
5-version set = the reforecast 2000-2019 (20 winters); there 9 in 10 means 5 of 5, 8 and 7 in 10 both mean 4 of 5,
6 in 10 means 3 of 5 (arrive.fires' own rounding). The full table of all 123 variants is under each idea.

| Variant | Trips | Prize on paper | Park open | Wasted (nothing) | In first | Prize mornings caught | Days on site | Days per prize | New storms vs A0 | A0 trips lost | 2017-21 prize/trips | 2022-26 prize/trips | 5-version set: trips / prize / nothing | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **A0** = that day or the day after (stored rule), 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 40 | 5.0 | 0 | 0 | 4/4 | 4/4 | 5 / 5 / 0 | under 10 trips |
| **B** = that day or the day after (stored rule), 6 in 10 | 15 | 12 | 9 | 3 (0) | 15 | 12 of 38 | 88 | 7.3 | 7 | 0 | 6/7 | 6/8 | 38 / 30 / 3 | 1 ungraded (5-set) |
| that day only, 9 in 10 | 4 | 4 | 4 | 0 (0) | 4 | 4 of 38 | 20 | 5.0 | 0 | 4 | 3/3 | 1/1 | 5 / 5 / 0 | under 10 trips |
| day before to day after, 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 42 | 5.2 | 0 | 0 | 4/4 | 4/4 | 10 / 9 / 0 | under 10 trips |
| day before to two after, 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 41 | 5.1 | 0 | 0 | 4/4 | 4/4 | 10 / 9 / 0 | under 10 trips |
| any day 3-9 ahead, 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 40 | 5.0 | 0 | 0 | 4/4 | 4/4 | 9 / 9 / 0 | under 10 trips |
| any day 3-9, aimed at the likeliest day (added after), 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 40 | 5.0 | 0 | 0 | 4/4 | 4/4 | 9 / 9 / 0 | under 10 trips |
| that day or the day after (stored rule), 8 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 48 | 6.0 | 1 | 0 | 4/5 | 4/4 | 18 / 17 / 0 | under 10 trips; 1 ungraded (5-set) |
| day before to two after, 8 in 10 | 10 | 9 | 8 | 1 (0) | 10 | 9 of 38 | 55 | 6.1 | 2 | 0 | 5/6 | 4/4 | 21 / 18 / 0 | 1 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 8 in 10 | 10 | 9 | 8 | 1 (0) | 10 | 9 of 38 | 54 | 6.0 | 2 | 0 | 5/6 | 4/4 | 23 / 20 / 1 | 1 ungraded (5-set) |
| that day or the day after (stored rule), 7 in 10 | 10 | 8 | 7 | 2 (0) | 10 | 8 of 38 | 57 | 7.1 | 2 | 0 | 4/5 | 4/5 | 18 / 17 / 0 | 1 ungraded (5-set) |
| day before to two after, 7 in 10 | 11 | 9 | 8 | 2 (0) | 11 | 9 of 38 | 64 | 7.1 | 3 | 0 | 5/6 | 4/5 | 21 / 18 / 0 | 1 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 7 in 10 | 13 | 11 | 9 | 2 (0) | 13 | 11 of 38 | 76 | 6.9 | 5 | 0 | 7/8 | 4/5 | 23 / 20 / 1 | 1 ungraded (5-set) |
| day before to two after, 6 in 10 | 18 | 14 | 11 | 4 (1) | 18 | 14 of 38 | 113 | 8.1 | 10 | 0 | 7/9 | 7/9 | 42 / 33 / 3 | 1 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 6 in 10 | 18 | 14 | 11 | 4 (1) | 18 | 14 of 38 | 109 | 7.8 | 10 | 0 | 7/9 | 7/9 | 42 / 33 / 3 | 1 ungraded (5-set) |
| that day or the day after (stored rule), 4 in bar, 9 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 48 | 6.0 | 1 | 0 | 4/5 | 4/4 | 15 / 14 / 0 | under 10 trips |
| that day or the day after (stored rule), 3 in bar, 9 in 10 | 11 | 9 | 8 | 2 (0) | 11 | 9 of 38 | 63 | 7.0 | 3 | 0 | 4/5 | 5/6 | 24 / 21 / 1 | 1 ungraded (5-set) |
| day before to two after, 3 in bar, 9 in 10 | 13 | 11 | 10 | 2 (0) | 13 | 11 of 38 | 77 | 7.0 | 5 | 0 | 6/7 | 5/6 | 32 / 25 / 2 | 1 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 4 in bar, 9 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 49 | 6.1 | 1 | 0 | 4/5 | 4/4 | 20 / 18 / 0 | under 10 trips; 2 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 3 in bar, 9 in 10 | 16 | 13 | 11 | 3 (0) | 16 | 14 of 38 | 98 | 7.5 | 7 | 0 | 7/8 | 6/8 | 31 / 26 / 2 | 2 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 4 in bar, 8 in 10 | 12 | 11 | 9 | 1 (0) | 12 | 11 of 38 | 69 | 6.3 | 4 | 0 | 6/7 | 5/5 | 42 / 35 / 4 | 2 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 3 in bar, 8 in 10 | 24 | 17 | 15 | 7 (2) | 24 | 18 of 38 | 143 | 8.4 | 15 | 0 | 9/12 | 8/12 | 53 / 43 / 7 | 1 ungraded (big); 3 ungraded (5-set) |
| that day or the day after (stored rule), said on two mornings running, 9 in 10 | 4 | 4 | 4 | 0 (0) | 4 | 4 of 38 | 19 | 4.8 | 0 | 4 | 3/3 | 1/1 | 1 / 1 / 0 | under 10 trips |
| that day or the day after (stored rule), yesterday at 6 in 10, 9 in 10 | 6 | 6 | 6 | 0 (0) | 6 | 6 of 38 | 26 | 4.3 | 0 | 2 | 3/3 | 3/3 | 4 / 4 / 0 | under 10 trips |
| that day or the day after (stored rule), two runs pooled, 9 in 10 | 4 | 4 | 4 | 0 (0) | 4 | 4 of 38 | 19 | 4.8 | 0 | 4 | 3/3 | 1/1 | 5 / 5 / 0 | under 10 trips |
| that day or the day after (stored rule), 9 in 10 today OR said twice at the lower bar, 8 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 41 | 5.1 | 0 | 0 | 4/4 | 4/4 | 9 / 9 / 0 | under 10 trips |
| that day or the day after (stored rule), 9 in 10 today OR said twice at the lower bar, 6 in 10 | 10 | 8 | 7 | 2 (0) | 10 | 8 of 38 | 56 | 7.0 | 2 | 0 | 4/5 | 4/5 | 18 / 16 / 0 |  |
| that day or the day after (stored rule), 9 in 10 today OR two runs pooled at the lower bar, 6 in 10 | 12 | 10 | 8 | 2 (0) | 12 | 10 of 38 | 71 | 7.1 | 4 | 0 | 5/6 | 5/6 | 24 / 22 / 0 |  |
| any day 3-9 ahead, 9 in 10 today OR said twice at the lower bar, 6 in 10 | 11 | 9 | 7 | 2 (0) | 11 | 9 of 38 | 63 | 7.0 | 3 | 0 | 5/6 | 4/5 | 27 / 24 / 0 |  |
| any day 3-9 ahead, 9 in 10 today OR two runs pooled at the lower bar, 6 in 10 | 14 | 12 | 10 | 2 (0) | 14 | 13 of 38 | 84 | 7.0 | 6 | 0 | 6/7 | 6/7 | 34 / 30 / 1 | 1 ungraded (5-set) |

## Why the count is low on the missed prize mornings (`s2_diag.py`)

For each of the 38 prize mornings, the best morning on which the travel timing worked for it (forecast: tomorrow dry,
first snow day the day after):

- 8 reached 9 in 10 (A0's eight). 4 sat at 6 to 9 in 10. 7 at 3 to 6 in 10. 11 under 3 in 10.
  8 had no workable morning at all (storm trains, snow already falling, or April).
- On the 22 workable mornings under the bar, 398 versions did not call the prize. **300 of them (75%) had under 5 in.**
  74 (19%) had the snow and a clear day, on another day of the 3-9 window. 24 (6%) had 5 in+ but no dry day.

So a wider window can only win back about one silent version in five; the snow amount is the main reason. This matches
the reviewers' list ("forecast under the 5 in bar: 12").

## Idea 1: the window

All at 5 in. `stored` is A0 / B.

| Variant | Trips | Prize on paper | Park open | Wasted (nothing) | In first | Prize mornings caught | Days on site | Days per prize | New storms vs A0 | A0 trips lost | 2017-21 prize/trips | 2022-26 prize/trips | 5-version set: trips / prize / nothing | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| that day only, 9 in 10 | 4 | 4 | 4 | 0 (0) | 4 | 4 of 38 | 20 | 5.0 | 0 | 4 | 3/3 | 1/1 | 5 / 5 / 0 | under 10 trips |
| that day only, 8 in 10 | 7 | 7 | 6 | 0 (0) | 7 | 7 of 38 | 39 | 5.6 | 0 | 1 | 3/3 | 4/4 | 13 / 12 / 0 | under 10 trips |
| that day only, 7 in 10 | 8 | 7 | 6 | 1 (0) | 8 | 7 of 38 | 47 | 6.7 | 1 | 1 | 3/4 | 4/4 | 13 / 12 / 0 | under 10 trips |
| that day only, 6 in 10 | 10 | 8 | 7 | 2 (0) | 10 | 8 of 38 | 61 | 7.6 | 3 | 1 | 3/4 | 5/6 | 28 / 24 / 3 | 1 ungraded (5-set) |
| **A0** = that day or the day after (stored rule), 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 40 | 5.0 | 0 | 0 | 4/4 | 4/4 | 5 / 5 / 0 | under 10 trips |
| that day or the day after (stored rule), 8 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 48 | 6.0 | 1 | 0 | 4/5 | 4/4 | 18 / 17 / 0 | under 10 trips; 1 ungraded (5-set) |
| that day or the day after (stored rule), 7 in 10 | 10 | 8 | 7 | 2 (0) | 10 | 8 of 38 | 57 | 7.1 | 2 | 0 | 4/5 | 4/5 | 18 / 17 / 0 | 1 ungraded (5-set) |
| **B** = that day or the day after (stored rule), 6 in 10 | 15 | 12 | 9 | 3 (0) | 15 | 12 of 38 | 88 | 7.3 | 7 | 0 | 6/7 | 6/8 | 38 / 30 / 3 | 1 ungraded (5-set) |
| day before to day after, 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 42 | 5.2 | 0 | 0 | 4/4 | 4/4 | 10 / 9 / 0 | under 10 trips |
| day before to day after, 8 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 50 | 6.2 | 1 | 0 | 4/5 | 4/4 | 21 / 18 / 0 | under 10 trips; 1 ungraded (5-set) |
| day before to day after, 7 in 10 | 11 | 9 | 8 | 2 (0) | 11 | 9 of 38 | 65 | 7.2 | 3 | 0 | 5/6 | 4/5 | 21 / 18 / 0 | 1 ungraded (5-set) |
| day before to day after, 6 in 10 | 16 | 13 | 10 | 3 (0) | 16 | 13 of 38 | 96 | 7.4 | 8 | 0 | 7/8 | 6/8 | 39 / 31 / 3 | 1 ungraded (5-set) |
| that day and two after, 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 40 | 5.0 | 0 | 0 | 4/4 | 4/4 | 9 / 9 / 0 | under 10 trips |
| that day and two after, 8 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 48 | 6.0 | 1 | 0 | 4/5 | 4/4 | 20 / 18 / 0 | under 10 trips; 1 ungraded (5-set) |
| that day and two after, 7 in 10 | 11 | 9 | 8 | 2 (0) | 11 | 9 of 38 | 61 | 6.8 | 3 | 0 | 5/6 | 4/5 | 20 / 18 / 0 | 1 ungraded (5-set) |
| that day and two after, 6 in 10 | 16 | 13 | 10 | 3 (0) | 16 | 13 of 38 | 90 | 6.9 | 8 | 0 | 7/8 | 6/8 | 40 / 31 / 3 | 1 ungraded (5-set) |
| day before to two after, 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 41 | 5.1 | 0 | 0 | 4/4 | 4/4 | 10 / 9 / 0 | under 10 trips |
| day before to two after, 8 in 10 | 10 | 9 | 8 | 1 (0) | 10 | 9 of 38 | 55 | 6.1 | 2 | 0 | 5/6 | 4/4 | 21 / 18 / 0 | 1 ungraded (5-set) |
| day before to two after, 7 in 10 | 11 | 9 | 8 | 2 (0) | 11 | 9 of 38 | 64 | 7.1 | 3 | 0 | 5/6 | 4/5 | 21 / 18 / 0 | 1 ungraded (5-set) |
| day before to two after, 6 in 10 | 18 | 14 | 11 | 4 (1) | 18 | 14 of 38 | 113 | 8.1 | 10 | 0 | 7/9 | 7/9 | 42 / 33 / 3 | 1 ungraded (5-set) |
| any day 3-8 ahead, 9 in 10 | 7 | 7 | 6 | 0 (0) | 7 | 7 of 38 | 32 | 4.6 | 0 | 1 | 3/3 | 4/4 | 8 / 8 / 0 | under 10 trips |
| any day 3-8 ahead, 8 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 46 | 5.8 | 2 | 1 | 4/5 | 4/4 | 21 / 19 / 1 | under 10 trips; 1 ungraded (5-set) |
| any day 3-8 ahead, 7 in 10 | 11 | 9 | 8 | 2 (0) | 11 | 9 of 38 | 63 | 7.0 | 3 | 0 | 5/6 | 4/5 | 21 / 19 / 1 | 1 ungraded (5-set) |
| any day 3-8 ahead, 6 in 10 | 18 | 14 | 11 | 4 (1) | 17 | 14 of 38 | 115 | 8.2 | 10 | 0 | 7/9 | 7/9 | 35 / 28 / 3 | 1 ungraded (5-set) |
| any day 3-9 ahead, 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 40 | 5.0 | 0 | 0 | 4/4 | 4/4 | 9 / 9 / 0 | under 10 trips |
| any day 3-9 ahead, 8 in 10 | 10 | 9 | 8 | 1 (0) | 10 | 9 of 38 | 57 | 6.3 | 2 | 0 | 5/6 | 4/4 | 24 / 21 / 1 | 1 ungraded (5-set) |
| any day 3-9 ahead, 7 in 10 | 13 | 11 | 9 | 2 (0) | 13 | 11 of 38 | 79 | 7.2 | 5 | 0 | 7/8 | 4/5 | 24 / 21 / 1 | 1 ungraded (5-set) |
| any day 3-9 ahead, 6 in 10 | 18 | 14 | 11 | 4 (1) | 17 | 14 of 38 | 118 | 8.4 | 10 | 0 | 7/9 | 7/9 | 44 / 35 / 3 | 1 ungraded (5-set) |
| any day 3-8, aimed at the likeliest day (added after), 9 in 10 | 7 | 7 | 6 | 0 (0) | 7 | 7 of 38 | 32 | 4.6 | 0 | 1 | 3/3 | 4/4 | 8 / 8 / 0 | under 10 trips |
| any day 3-8, aimed at the likeliest day (added after), 8 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 46 | 5.8 | 2 | 1 | 4/5 | 4/4 | 20 / 19 / 0 | under 10 trips; 1 ungraded (5-set) |
| any day 3-8, aimed at the likeliest day (added after), 7 in 10 | 11 | 9 | 8 | 2 (0) | 11 | 9 of 38 | 63 | 7.0 | 3 | 0 | 5/6 | 4/5 | 20 / 19 / 0 | 1 ungraded (5-set) |
| any day 3-8, aimed at the likeliest day (added after), 6 in 10 | 18 | 14 | 11 | 4 (1) | 18 | 14 of 38 | 109 | 7.8 | 10 | 0 | 7/9 | 7/9 | 35 / 28 / 3 | 1 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 40 | 5.0 | 0 | 0 | 4/4 | 4/4 | 9 / 9 / 0 | under 10 trips |
| any day 3-9, aimed at the likeliest day (added after), 8 in 10 | 10 | 9 | 8 | 1 (0) | 10 | 9 of 38 | 54 | 6.0 | 2 | 0 | 5/6 | 4/4 | 23 / 20 / 1 | 1 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 7 in 10 | 13 | 11 | 9 | 2 (0) | 13 | 11 of 38 | 76 | 6.9 | 5 | 0 | 7/8 | 4/5 | 23 / 20 / 1 | 1 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 6 in 10 | 18 | 14 | 11 | 4 (1) | 18 | 14 of 38 | 109 | 7.8 | 10 | 0 | 7/9 | 7/9 | 42 / 33 / 3 | 1 ungraded (5-set) |

- **9 in 10:** every window gives the same 8 trips as A0 on the big forecasts. "Any day 3-8" loses one (16 Jan 2017:
  its clear day was 8-9 days ahead). On the 5-version set, 5 of 5 goes from 5 trips / 5 prizes to 9-10 trips / 9
  prizes: there the window does add strong calls, at the same rate, but a 5-version count moves in steps of 20 points
  and reads lower than the operational forecast on the same storms (idea 4), so this is weak support, not proof.
- **8 in 10:** stored 9 trips / 8; the widest windows 10 / 9. The one added trip is 11 Mar 2018 (prize), a storm B
  already flies. One trip.
- **7 in 10:** stored 10 / 8; any day 3-9 gives 13 / 11. Added: 11 Mar 2018 (prize), 6 Feb 2019 (prize, a storm no
  stored rule flew), 22 Jan 2021 (prize on paper, park closed). All three are in the first half (7 of 8 against 4 of 5
  in the second half, where nothing is added).
- **6 in 10:** stored 15 / 12; the widest windows 18 / 14: plus 6 Feb 2019 and 20 Dec 2021 (prizes) and 16 Jan 2018
  (nothing at all, the first "nothing" on the big forecasts). 5-version set: 38 / 30 to 42 / 33.
- **Exact day only** (what the brief described): 4 / 4 at 9 in 10. The two-day window is what makes A0 work.
- **The literal "any day" window has a flaw,** found on the first look: the travel timing can attach to a weak system
  two days out while the versions agree on a different storm a week out (24 Feb 2024: flew on a 0-of-31 day-3 target,
  then merged into A0's 27 Feb call: 8 days on site instead of 5; also 23 Mar 2023, 16 Jan 2018). The rows marked
  "added after" tie the target to the day most versions clear on. They were added after seeing this, so treat them as
  a repair, not as a pre-planned test. The totals barely differ.

### Where the prize fell against the aimed clear day

| Variant | Big: prize on the day before or earlier / on the aimed day / the day after / later | Big: prize only in the 3 extra days | 5-set: earlier / aimed / day after / later | 5-set: only in the extra days |
|---|---|---|---|---|
| that day or the day after (stored rule), 9 in 10 | 0 / 2 / 6 / 0 | 0 | 0 / 3 / 2 / 0 | 0 |
| that day or the day after (stored rule), 6 in 10 | 0 / 5 / 7 / 0 | 0 | 4 / 10 / 13 / 3 | 3 |
| day before to day after, 9 in 10 | 0 / 4 / 4 / 0 | 0 | 2 / 4 / 3 / 0 | 0 |
| day before to day after, 6 in 10 | 1 / 6 / 6 / 0 | 0 | 7 / 10 / 11 / 3 | 3 |
| day before to two after, 9 in 10 | 1 / 1 / 6 / 0 | 0 | 0 / 5 / 3 / 1 | 1 |
| day before to two after, 6 in 10 | 3 / 4 / 7 / 0 | 0 | 9 / 11 / 10 / 3 | 3 |
| any day 3-9 ahead, 6 in 10 | 2 / 5 / 7 / 0 | 0 | 8 / 11 / 12 / 4 | 4 |
| any day 3-9, aimed at the likeliest day (added after), 9 in 10 | 0 / 2 / 6 / 0 | 0 | 0 / 4 / 4 / 1 | 1 |
| any day 3-9, aimed at the likeliest day (added after), 6 in 10 | 1 / 6 / 7 / 0 | 0 | 6 / 10 / 14 / 3 | 3 |
| day before to two after, 3 in bar, 9 in 10 | 1 / 4 / 5 / 1 | 1 | 7 / 10 / 8 / 0 | 0 |
| any day 3-9, aimed at the likeliest day (added after), 3 in bar, 9 in 10 | 1 / 4 / 6 / 2 | 2 | 6 / 11 / 9 / 0 | 0 |
| any day 3-9, aimed at the likeliest day (added after), 3 in bar, 8 in 10 | 1 / 7 / 7 / 2 | 2 | 16 / 13 / 11 / 3 | 3 |

With the stored window the prize came on the aimed day or the day after every time on the big forecasts (2 and 6 for
A0), never in the 3 extra days. Wider windows move the aimed day a little: the prize then also falls the day BEFORE
the aimed day (1 to 3 trips), which the stay still covers because he is there from the day after the flight. At 5 in
no big-forecast prize needed the extra days. On the 5-version set 3 of B's 30 prizes came only in the extra days, and
the wide windows do not change that. A negative number of several days in the JSON is a merged stay (a second call
lengthened it), not a drift.

## Idea 2: the snow bar with the window

What was known: on the stored window, 4 in and 6 in at 6 in 10 (gauntlet: 18 trips / 14 prizes; 9 / 7), and reviewer 3's
3 in bar at 9 in 10 (adds 6 Dec 2022 prize, 24 Nov 2019 and 19 Feb 2023 misses) and at 8 in 10. Reproduced here: 3 in at
9 in 10 on the stored window = 11 trips / 9 prizes. New here: 4 in at 9 in 10 under the travel rule, and every bar
crossed with every window (run on all windows, not on a picked "best").

| Variant | Trips | Prize on paper | Park open | Wasted (nothing) | In first | Prize mornings caught | Days on site | Days per prize | New storms vs A0 | A0 trips lost | 2017-21 prize/trips | 2022-26 prize/trips | 5-version set: trips / prize / nothing | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| that day only, 4 in bar, 9 in 10 | 5 | 5 | 5 | 0 (0) | 5 | 5 of 38 | 25 | 5.0 | 0 | 3 | 3/3 | 2/2 | 12 / 12 / 0 | under 10 trips |
| that day only, 4 in bar, 8 in 10 | 7 | 7 | 6 | 0 (0) | 7 | 7 of 38 | 39 | 5.6 | 0 | 1 | 3/3 | 4/4 | 27 / 21 / 3 | under 10 trips; 1 ungraded (5-set) |
| that day only, 3 in bar, 9 in 10 | 5 | 5 | 5 | 0 (0) | 5 | 5 of 38 | 25 | 5.0 | 0 | 3 | 3/3 | 2/2 | 19 / 18 / 0 | under 10 trips; 1 ungraded (5-set) |
| that day only, 3 in bar, 8 in 10 | 10 | 9 | 8 | 1 (0) | 10 | 9 of 38 | 59 | 6.6 | 3 | 1 | 3/4 | 6/6 | 35 / 27 / 5 | 2 ungraded (5-set) |
| that day or the day after (stored rule), 4 in bar, 9 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 48 | 6.0 | 1 | 0 | 4/5 | 4/4 | 15 / 14 / 0 | under 10 trips |
| that day or the day after (stored rule), 4 in bar, 8 in 10 | 10 | 9 | 8 | 1 (0) | 10 | 9 of 38 | 55 | 6.1 | 2 | 0 | 4/5 | 5/5 | 35 / 29 / 3 | 2 ungraded (5-set) |
| that day or the day after (stored rule), 3 in bar, 9 in 10 | 11 | 9 | 8 | 2 (0) | 11 | 9 of 38 | 63 | 7.0 | 3 | 0 | 4/5 | 5/6 | 24 / 21 / 1 | 1 ungraded (5-set) |
| that day or the day after (stored rule), 3 in bar, 8 in 10 | 14 | 11 | 10 | 3 (0) | 14 | 11 of 38 | 82 | 7.5 | 5 | 0 | 5/6 | 6/8 | 46 / 37 / 5 | 3 ungraded (5-set) |
| day before to day after, 4 in bar, 9 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 50 | 6.2 | 1 | 0 | 4/5 | 4/4 | 20 / 17 / 0 | under 10 trips; 1 ungraded (5-set) |
| day before to day after, 4 in bar, 8 in 10 | 10 | 9 | 8 | 1 (0) | 10 | 9 of 38 | 56 | 6.2 | 2 | 0 | 4/5 | 5/5 | 37 / 31 / 3 | 2 ungraded (5-set) |
| day before to day after, 3 in bar, 9 in 10 | 12 | 10 | 9 | 2 (0) | 12 | 10 of 38 | 71 | 7.1 | 4 | 0 | 5/6 | 5/6 | 31 / 24 / 2 | 1 ungraded (5-set) |
| day before to day after, 3 in bar, 8 in 10 | 16 | 13 | 12 | 3 (0) | 16 | 13 of 38 | 96 | 7.4 | 7 | 0 | 6/7 | 7/9 | 47 / 38 / 5 | 1 ungraded (big); 3 ungraded (5-set) |
| that day and two after, 4 in bar, 9 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 48 | 6.0 | 1 | 0 | 4/5 | 4/4 | 19 / 17 / 0 | under 10 trips; 1 ungraded (5-set) |
| that day and two after, 4 in bar, 8 in 10 | 10 | 9 | 8 | 1 (0) | 10 | 9 of 38 | 55 | 6.1 | 2 | 0 | 4/5 | 5/5 | 37 / 31 / 3 | 2 ungraded (5-set) |
| that day and two after, 3 in bar, 9 in 10 | 12 | 10 | 9 | 2 (0) | 12 | 10 of 38 | 69 | 6.9 | 4 | 0 | 5/6 | 5/6 | 29 / 24 / 2 | 1 ungraded (5-set) |
| that day and two after, 3 in bar, 8 in 10 | 16 | 13 | 12 | 3 (0) | 16 | 13 of 38 | 94 | 7.2 | 7 | 0 | 6/7 | 7/9 | 47 / 38 / 5 | 1 ungraded (big); 3 ungraded (5-set) |
| day before to two after, 4 in bar, 9 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 49 | 6.1 | 1 | 0 | 4/5 | 4/4 | 21 / 18 / 0 | under 10 trips; 1 ungraded (5-set) |
| day before to two after, 4 in bar, 8 in 10 | 11 | 10 | 9 | 1 (0) | 11 | 10 of 38 | 62 | 6.2 | 3 | 0 | 5/6 | 5/5 | 39 / 32 / 3 | 2 ungraded (5-set) |
| day before to two after, 3 in bar, 9 in 10 | 13 | 11 | 10 | 2 (0) | 13 | 11 of 38 | 77 | 7.0 | 5 | 0 | 6/7 | 5/6 | 32 / 25 / 2 | 1 ungraded (5-set) |
| day before to two after, 3 in bar, 8 in 10 | 18 | 15 | 14 | 3 (0) | 18 | 15 of 38 | 111 | 7.4 | 9 | 0 | 8/9 | 7/9 | 50 / 39 / 6 | 1 ungraded (big); 3 ungraded (5-set) |
| any day 3-8 ahead, 4 in bar, 9 in 10 | 8 | 7 | 6 | 1 (0) | 8 | 7 of 38 | 40 | 5.7 | 1 | 1 | 3/4 | 4/4 | 17 / 16 / 0 | under 10 trips; 1 ungraded (5-set) |
| any day 3-8 ahead, 4 in bar, 8 in 10 | 11 | 10 | 9 | 1 (0) | 11 | 10 of 38 | 61 | 6.1 | 3 | 0 | 5/6 | 5/5 | 36 / 30 / 4 | 2 ungraded (5-set) |
| any day 3-8 ahead, 3 in bar, 9 in 10 | 15 | 12 | 11 | 3 (0) | 15 | 13 of 38 | 90 | 7.5 | 6 | 0 | 6/7 | 6/8 | 27 / 23 / 2 | 1 ungraded (5-set) |
| any day 3-8 ahead, 3 in bar, 8 in 10 | 21 | 16 | 14 | 5 (0) | 21 | 17 of 38 | 127 | 7.9 | 12 | 0 | 9/10 | 7/11 | 45 / 36 / 6 | 1 ungraded (big); 4 ungraded (5-set) |
| any day 3-9 ahead, 4 in bar, 9 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 49 | 6.1 | 1 | 0 | 4/5 | 4/4 | 20 / 18 / 0 | under 10 trips; 2 ungraded (5-set) |
| any day 3-9 ahead, 4 in bar, 8 in 10 | 12 | 11 | 9 | 1 (0) | 12 | 11 of 38 | 72 | 6.5 | 4 | 0 | 6/7 | 5/5 | 42 / 35 / 4 | 2 ungraded (5-set) |
| any day 3-9 ahead, 3 in bar, 9 in 10 | 16 | 13 | 11 | 3 (0) | 16 | 14 of 38 | 98 | 7.5 | 7 | 0 | 7/8 | 6/8 | 33 / 26 / 4 | 2 ungraded (5-set) |
| any day 3-9 ahead, 3 in bar, 8 in 10 | 24 | 17 | 15 | 7 (2) | 24 | 18 of 38 | 146 | 8.6 | 15 | 0 | 9/12 | 8/12 | 53 / 43 / 7 | 1 ungraded (big); 5 ungraded (5-set) |
| any day 3-8, aimed at the likeliest day (added after), 4 in bar, 9 in 10 | 8 | 7 | 6 | 1 (0) | 8 | 7 of 38 | 40 | 5.7 | 1 | 1 | 3/4 | 4/4 | 17 / 16 / 0 | under 10 trips; 1 ungraded (5-set) |
| any day 3-8, aimed at the likeliest day (added after), 4 in bar, 8 in 10 | 11 | 10 | 9 | 1 (0) | 11 | 10 of 38 | 61 | 6.1 | 3 | 0 | 5/6 | 5/5 | 35 / 30 / 3 | 2 ungraded (5-set) |
| any day 3-8, aimed at the likeliest day (added after), 3 in bar, 9 in 10 | 15 | 12 | 11 | 3 (0) | 15 | 13 of 38 | 90 | 7.5 | 6 | 0 | 6/7 | 6/8 | 26 / 23 / 1 | 1 ungraded (5-set) |
| any day 3-8, aimed at the likeliest day (added after), 3 in bar, 8 in 10 | 21 | 16 | 14 | 5 (0) | 21 | 17 of 38 | 127 | 7.9 | 12 | 0 | 9/10 | 7/11 | 45 / 36 / 6 | 1 ungraded (big); 3 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 4 in bar, 9 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 49 | 6.1 | 1 | 0 | 4/5 | 4/4 | 20 / 18 / 0 | under 10 trips; 2 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 4 in bar, 8 in 10 | 12 | 11 | 9 | 1 (0) | 12 | 11 of 38 | 69 | 6.3 | 4 | 0 | 6/7 | 5/5 | 42 / 35 / 4 | 2 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 3 in bar, 9 in 10 | 16 | 13 | 11 | 3 (0) | 16 | 14 of 38 | 98 | 7.5 | 7 | 0 | 7/8 | 6/8 | 31 / 26 / 2 | 2 ungraded (5-set) |
| any day 3-9, aimed at the likeliest day (added after), 3 in bar, 8 in 10 | 24 | 17 | 15 | 7 (2) | 24 | 18 of 38 | 143 | 8.4 | 15 | 0 | 9/12 | 8/12 | 53 / 43 / 7 | 1 ungraded (big); 3 ungraded (5-set) |

- **4 in at 9 in 10** (stored window): one more trip, 24 Nov 2019, a miss (snow, no view). Nothing gained.
- **3 in at 9 in 10** plus a wide window: 13 trips / 11 prizes (day before to two after), 16 / 13 (any day 3-9), with
  10 and 11 park-open prizes. That is B's size and rate (15 / 12, 9 open) reached another way; 5-version set 31-32
  trips, 25-26 prizes, 2 nothing (B: 38 / 30 / 3). The added storms are mostly B's POSSIBLE ones.
- **4 in at 8 in 10, any day 3-9:** 12 trips / 11 prizes on the big forecasts (the highest rate of any variant with 10
  trips or more), but 42 / 35 with 4 nothing on the 5-version set, the same as B. One of 123 rows; do not read it as
  a winner.
- **3 in at 8 in 10, any day 3-9:** the widest net: 24 trips, 17 prizes, 7 wasted (2 nothing), 18 of 38 prize mornings.
- With the 3 in bar the clear day drifts more: 2 prizes came only in the 3 extra days (30 Jan 2019, +3 days;
  22 Jan 2021, +4 days).

## Idea 3: two runs in a row, and two runs pooled

`twice` = today's run and yesterday's run both at the bar for the same calendar days. `pool` = both runs' versions
counted together (42 or 62 versions; 10 on the 5-version set). `9 in 10 today OR ...` = a strong call still flies alone,
only the lower band needs confirming. A trip that is not confirmed is lost for good: the next morning the snow starts
tomorrow, so there is no later morning to fly on. "Lost" below is that count.

| Confirmation | Against | Big: kept (prizes) | Big: lost = too late (prizes / not) | Big: added (prizes) | 5-set: kept (prizes) | 5-set: lost (prizes / not) | 5-set: added (prizes) |
|---|---|---|---|---|---|---|---|
| said on two mornings running, stored window, 9 in 10 | the same window and share on one morning (8 trips / 8 prizes; 5-set 5 / 5) | 4 (4) | 4 (4 / 0) | 0 (0) | 1 (1) | 4 (4 / 0) | 0 (0) |
| today at the bar, yesterday at 6 in 10, stored window, 9 in 10 | the same window and share on one morning (8 trips / 8 prizes; 5-set 5 / 5) | 6 (6) | 2 (2 / 0) | 0 (0) | 4 (4) | 1 (1 / 0) | 0 (0) |
| two runs pooled, stored window, 9 in 10 | the same window and share on one morning (8 trips / 8 prizes; 5-set 5 / 5) | 4 (4) | 4 (4 / 0) | 0 (0) | 2 (2) | 3 (3 / 0) | 3 (3) |
| said on two mornings running, stored window, 8 in 10 | the same window and share on one morning (9 trips / 8 prizes; 5-set 18 / 17) | 5 (5) | 4 (3 / 1) | 0 (0) | 7 (7) | 11 (10 / 1) | 0 (0) |
| today at the bar, yesterday at 6 in 10, stored window, 8 in 10 | the same window and share on one morning (9 trips / 8 prizes; 5-set 18 / 17) | 7 (6) | 2 (2 / 0) | 0 (0) | 11 (10) | 7 (7 / 0) | 0 (0) |
| two runs pooled, stored window, 8 in 10 | the same window and share on one morning (9 trips / 8 prizes; 5-set 18 / 17) | 6 (6) | 3 (2 / 1) | 0 (0) | 8 (8) | 10 (9 / 1) | 1 (1) |
| 9 in 10 today, or said twice, stored window, 8 in 10 | the same window and share on one morning (9 trips / 8 prizes; 5-set 18 / 17) | 8 (8) | 1 (0 / 1) | 0 (0) | 9 (9) | 9 (8 / 1) | 0 (0) |
| 9 in 10 today, or pooled, stored window, 8 in 10 | the same window and share on one morning (9 trips / 8 prizes; 5-set 18 / 17) | 8 (8) | 1 (0 / 1) | 0 (0) | 9 (9) | 9 (8 / 1) | 1 (1) |
| said on two mornings running, stored window, 7 in 10 | the same window and share on one morning (10 trips / 8 prizes; 5-set 18 / 17) | 6 (6) | 4 (2 / 2) | 0 (0) | 7 (7) | 11 (10 / 1) | 0 (0) |
| today at the bar, yesterday at 6 in 10, stored window, 7 in 10 | the same window and share on one morning (10 trips / 8 prizes; 5-set 18 / 17) | 7 (6) | 3 (2 / 1) | 0 (0) | 11 (10) | 7 (7 / 0) | 0 (0) |
| two runs pooled, stored window, 7 in 10 | the same window and share on one morning (10 trips / 8 prizes; 5-set 18 / 17) | 7 (6) | 3 (2 / 1) | 1 (0) | 11 (10) | 7 (7 / 0) | 5 (5) |
| 9 in 10 today, or said twice, stored window, 7 in 10 | the same window and share on one morning (10 trips / 8 prizes; 5-set 18 / 17) | 8 (8) | 2 (0 / 2) | 0 (0) | 9 (9) | 9 (8 / 1) | 0 (0) |
| 9 in 10 today, or pooled, stored window, 7 in 10 | the same window and share on one morning (10 trips / 8 prizes; 5-set 18 / 17) | 9 (8) | 1 (0 / 1) | 1 (0) | 12 (11) | 6 (6 / 0) | 5 (5) |
| said on two mornings running, stored window, 6 in 10 | the same window and share on one morning (15 trips / 12 prizes; 5-set 38 / 30) | 8 (6) | 7 (6 / 1) | 0 (0) | 16 (14) | 22 (16 / 6) | 1 (1) |
| two runs pooled, stored window, 6 in 10 | the same window and share on one morning (15 trips / 12 prizes; 5-set 38 / 30) | 10 (8) | 5 (4 / 1) | 1 (1) | 20 (18) | 18 (12 / 6) | 3 (3) |
| 9 in 10 today, or said twice, stored window, 6 in 10 | the same window and share on one morning (15 trips / 12 prizes; 5-set 38 / 30) | 10 (8) | 5 (4 / 1) | 0 (0) | 17 (15) | 21 (15 / 6) | 1 (1) |
| 9 in 10 today, or pooled, stored window, 6 in 10 | the same window and share on one morning (15 trips / 12 prizes; 5-set 38 / 30) | 11 (9) | 4 (3 / 1) | 1 (1) | 21 (19) | 17 (11 / 6) | 3 (3) |
| said on two mornings running, day before to day after, 9 in 10 | the same window and share on one morning (8 trips / 8 prizes; 5-set 10 / 9) | 4 (4) | 4 (4 / 0) | 0 (0) | 4 (3) | 6 (6 / 0) | 0 (0) |
| today at the bar, yesterday at 6 in 10, day before to day after, 9 in 10 | the same window and share on one morning (8 trips / 8 prizes; 5-set 10 / 9) | 7 (7) | 1 (1 / 0) | 0 (0) | 7 (6) | 3 (3 / 0) | 0 (0) |
| two runs pooled, day before to day after, 9 in 10 | the same window and share on one morning (8 trips / 8 prizes; 5-set 10 / 9) | 5 (5) | 3 (3 / 0) | 0 (0) | 5 (4) | 5 (5 / 0) | 2 (2) |
| said on two mornings running, day before to day after, 8 in 10 | the same window and share on one morning (9 trips / 8 prizes; 5-set 21 / 18) | 6 (6) | 3 (2 / 1) | 0 (0) | 8 (7) | 13 (11 / 2) | 0 (0) |
| today at the bar, yesterday at 6 in 10, day before to day after, 8 in 10 | the same window and share on one morning (9 trips / 8 prizes; 5-set 21 / 18) | 8 (7) | 1 (1 / 0) | 0 (0) | 13 (11) | 8 (7 / 1) | 0 (0) |
| two runs pooled, day before to day after, 8 in 10 | the same window and share on one morning (9 trips / 8 prizes; 5-set 21 / 18) | 6 (6) | 3 (2 / 1) | 0 (0) | 9 (8) | 12 (10 / 2) | 2 (2) |
| 9 in 10 today, or said twice, day before to day after, 8 in 10 | the same window and share on one morning (9 trips / 8 prizes; 5-set 21 / 18) | 8 (8) | 1 (0 / 1) | 0 (0) | 12 (11) | 9 (7 / 2) | 0 (0) |
| 9 in 10 today, or pooled, day before to day after, 8 in 10 | the same window and share on one morning (9 trips / 8 prizes; 5-set 21 / 18) | 8 (8) | 1 (0 / 1) | 0 (0) | 12 (11) | 9 (7 / 2) | 1 (1) |
| said on two mornings running, day before to day after, 7 in 10 | the same window and share on one morning (11 trips / 9 prizes; 5-set 21 / 18) | 8 (7) | 3 (2 / 1) | 0 (0) | 8 (7) | 13 (11 / 2) | 0 (0) |
| today at the bar, yesterday at 6 in 10, day before to day after, 7 in 10 | the same window and share on one morning (11 trips / 9 prizes; 5-set 21 / 18) | 9 (8) | 2 (1 / 1) | 0 (0) | 13 (11) | 8 (7 / 1) | 0 (0) |
| two runs pooled, day before to day after, 7 in 10 | the same window and share on one morning (11 trips / 9 prizes; 5-set 21 / 18) | 9 (8) | 2 (1 / 1) | 2 (1) | 15 (13) | 6 (5 / 1) | 5 (5) |
| 9 in 10 today, or said twice, day before to day after, 7 in 10 | the same window and share on one morning (11 trips / 9 prizes; 5-set 21 / 18) | 9 (8) | 2 (1 / 1) | 0 (0) | 12 (11) | 9 (7 / 2) | 0 (0) |
| 9 in 10 today, or pooled, day before to day after, 7 in 10 | the same window and share on one morning (11 trips / 9 prizes; 5-set 21 / 18) | 9 (8) | 2 (1 / 1) | 2 (1) | 16 (14) | 5 (4 / 1) | 5 (5) |
| said on two mornings running, day before to day after, 6 in 10 | the same window and share on one morning (16 trips / 13 prizes; 5-set 39 / 31) | 11 (9) | 5 (4 / 1) | 0 (0) | 17 (15) | 22 (16 / 6) | 3 (2) |
| two runs pooled, day before to day after, 6 in 10 | the same window and share on one morning (16 trips / 13 prizes; 5-set 39 / 31) | 11 (9) | 5 (4 / 1) | 1 (1) | 22 (20) | 17 (11 / 6) | 4 (3) |
| 9 in 10 today, or said twice, day before to day after, 6 in 10 | the same window and share on one morning (16 trips / 13 prizes; 5-set 39 / 31) | 11 (9) | 5 (4 / 1) | 0 (0) | 20 (18) | 19 (13 / 6) | 2 (1) |
| 9 in 10 today, or pooled, day before to day after, 6 in 10 | the same window and share on one morning (16 trips / 13 prizes; 5-set 39 / 31) | 11 (9) | 5 (4 / 1) | 1 (1) | 23 (21) | 16 (10 / 6) | 4 (3) |
| said on two mornings running, any day 3-9, 9 in 10 | the same window and share on one morning (8 trips / 8 prizes; 5-set 9 / 9) | 4 (4) | 4 (4 / 0) | 0 (0) | 2 (2) | 7 (7 / 0) | 1 (1) |
| today at the bar, yesterday at 6 in 10, any day 3-9, 9 in 10 | the same window and share on one morning (8 trips / 8 prizes; 5-set 9 / 9) | 8 (8) | 0 (0 / 0) | 0 (0) | 6 (6) | 3 (3 / 0) | 0 (0) |
| two runs pooled, any day 3-9, 9 in 10 | the same window and share on one morning (8 trips / 8 prizes; 5-set 9 / 9) | 6 (6) | 2 (2 / 0) | 0 (0) | 5 (5) | 4 (4 / 0) | 2 (2) |
| said on two mornings running, any day 3-9, 8 in 10 | the same window and share on one morning (10 trips / 9 prizes; 5-set 24 / 21) | 6 (6) | 4 (3 / 1) | 1 (1) | 9 (9) | 15 (12 / 3) | 0 (0) |
| today at the bar, yesterday at 6 in 10, any day 3-9, 8 in 10 | the same window and share on one morning (10 trips / 9 prizes; 5-set 24 / 21) | 8 (7) | 2 (2 / 0) | 1 (1) | 13 (12) | 11 (9 / 2) | 0 (0) |
| two runs pooled, any day 3-9, 8 in 10 | the same window and share on one morning (10 trips / 9 prizes; 5-set 24 / 21) | 7 (6) | 3 (3 / 0) | 1 (1) | 9 (9) | 15 (12 / 3) | 2 (2) |
| 9 in 10 today, or said twice, any day 3-9, 8 in 10 | the same window and share on one morning (10 trips / 9 prizes; 5-set 24 / 21) | 7 (7) | 3 (2 / 1) | 1 (1) | 12 (12) | 12 (9 / 3) | 0 (0) |
| 9 in 10 today, or pooled, any day 3-9, 8 in 10 | the same window and share on one morning (10 trips / 9 prizes; 5-set 24 / 21) | 8 (7) | 2 (2 / 0) | 1 (1) | 12 (12) | 12 (9 / 3) | 1 (1) |
| said on two mornings running, any day 3-9, 7 in 10 | the same window and share on one morning (13 trips / 11 prizes; 5-set 24 / 21) | 8 (7) | 5 (4 / 1) | 1 (1) | 9 (9) | 15 (12 / 3) | 0 (0) |
| today at the bar, yesterday at 6 in 10, any day 3-9, 7 in 10 | the same window and share on one morning (13 trips / 11 prizes; 5-set 24 / 21) | 9 (8) | 4 (3 / 1) | 1 (1) | 13 (12) | 11 (9 / 2) | 0 (0) |
| two runs pooled, any day 3-9, 7 in 10 | the same window and share on one morning (13 trips / 11 prizes; 5-set 24 / 21) | 9 (8) | 4 (3 / 1) | 2 (1) | 15 (14) | 9 (7 / 2) | 5 (5) |
| 9 in 10 today, or said twice, any day 3-9, 7 in 10 | the same window and share on one morning (13 trips / 11 prizes; 5-set 24 / 21) | 9 (8) | 4 (3 / 1) | 1 (1) | 12 (12) | 12 (9 / 3) | 0 (0) |
| 9 in 10 today, or pooled, any day 3-9, 7 in 10 | the same window and share on one morning (13 trips / 11 prizes; 5-set 24 / 21) | 9 (8) | 4 (3 / 1) | 2 (1) | 16 (15) | 8 (6 / 2) | 5 (5) |
| said on two mornings running, any day 3-9, 6 in 10 | the same window and share on one morning (18 trips / 14 prizes; 5-set 44 / 35) | 9 (8) | 9 (6 / 3) | 2 (1) | 22 (19) | 22 (16 / 6) | 3 (3) |
| two runs pooled, any day 3-9, 6 in 10 | the same window and share on one morning (18 trips / 14 prizes; 5-set 44 / 35) | 11 (10) | 7 (4 / 3) | 3 (2) | 29 (25) | 15 (10 / 5) | 4 (4) |
| 9 in 10 today, or said twice, any day 3-9, 6 in 10 | the same window and share on one morning (18 trips / 14 prizes; 5-set 44 / 35) | 9 (8) | 9 (6 / 3) | 2 (1) | 25 (22) | 19 (13 / 6) | 2 (2) |
| 9 in 10 today, or pooled, any day 3-9, 6 in 10 | the same window and share on one morning (18 trips / 14 prizes; 5-set 44 / 35) | 11 (10) | 7 (4 / 3) | 3 (2) | 30 (26) | 14 (9 / 5) | 4 (4) |

- **Strong calls:** yesterday's run was at 9 in 10 on only 4 of A0's 8 mornings. `twice` and `pool` at 9 in 10 keep
  4 trips and lose 4, all prizes (16 Jan 2017, 10 Dec 2021, 10 Mar 2025, 13 Feb 2026). Even "yesterday at 6 in 10"
  loses 2 (16 Jan 2017, 13 Feb 2026: 10 of 31 the day before, 29 of 31 on the morning). 5-version set: 1 of 5 kept.
  Counts jump on the decision morning itself; that is the nature of this call, not noise to be filtered.
- **The 6 to 8 in 10 band, big forecasts:** B's band is 8 trips, 5 prizes. Requiring confirmation keeps 3 of them
  (1 prize: 9 Mar 2025, which is A0's storm a day early; 2 misses: 24 Nov 2019, 26 Mar 2023) and loses 5 (4 prizes,
  1 miss). The confirmed calls were the wrong ones. `9 in 10 OR said twice` at 8 or 7 in 10 flies A0's eight storms
  and nothing else.
- **The band on the 5-version set** goes the other way: confirmed band 13 trips / 11 prizes, unconfirmed 21 / 15 with
  all the "nothing" trips. But it costs 15 prizes to avoid 6 misses.
- **Pooling** is milder (it keeps a trip when today's jump is big enough) and adds a few of its own (4 Nov 2022, a
  prize), but at 9 in 10 it still loses 4 of the 8.
- A two-run rule cannot see a target 8 days ahead in full: yesterday's file ends one day short of the day after it
  (16 Jan 2017 and 22 Jan 2021 are such calls).

Answer to the question asked: neither makes the 6 to 8 band more reliable on the big forecasts, and both lose A0
trips unless a strong call is exempted, in which case they add nothing.

Full table:

| Variant | Trips | Prize on paper | Park open | Wasted (nothing) | In first | Prize mornings caught | Days on site | Days per prize | New storms vs A0 | A0 trips lost | 2017-21 prize/trips | 2022-26 prize/trips | 5-version set: trips / prize / nothing | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| that day or the day after (stored rule), said on two mornings running, 9 in 10 | 4 | 4 | 4 | 0 (0) | 4 | 4 of 38 | 19 | 4.8 | 0 | 4 | 3/3 | 1/1 | 1 / 1 / 0 | under 10 trips |
| that day or the day after (stored rule), two runs pooled, 9 in 10 | 4 | 4 | 4 | 0 (0) | 4 | 4 of 38 | 19 | 4.8 | 0 | 4 | 3/3 | 1/1 | 5 / 5 / 0 | under 10 trips |
| that day or the day after (stored rule), said on two mornings running, 8 in 10 | 5 | 5 | 5 | 0 (0) | 5 | 5 of 38 | 22 | 4.4 | 0 | 3 | 3/3 | 2/2 | 7 / 7 / 0 | under 10 trips |
| that day or the day after (stored rule), two runs pooled, 8 in 10 | 6 | 6 | 6 | 0 (0) | 6 | 6 of 38 | 29 | 4.8 | 0 | 2 | 3/3 | 3/3 | 9 / 9 / 0 | under 10 trips |
| that day or the day after (stored rule), 9 in 10 today OR said twice at the lower bar, 8 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 41 | 5.1 | 0 | 0 | 4/4 | 4/4 | 9 / 9 / 0 | under 10 trips |
| that day or the day after (stored rule), 9 in 10 today OR two runs pooled at the lower bar, 8 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 43 | 5.4 | 0 | 0 | 4/4 | 4/4 | 10 / 10 / 0 | under 10 trips |
| that day or the day after (stored rule), said on two mornings running, 7 in 10 | 6 | 6 | 6 | 0 (0) | 6 | 6 of 38 | 27 | 4.5 | 0 | 2 | 3/3 | 3/3 | 7 / 7 / 0 | under 10 trips |
| that day or the day after (stored rule), two runs pooled, 7 in 10 | 8 | 6 | 6 | 2 (0) | 8 | 6 of 38 | 44 | 7.3 | 2 | 2 | 3/4 | 3/4 | 16 / 15 / 0 | under 10 trips |
| that day or the day after (stored rule), 9 in 10 today OR said twice at the lower bar, 7 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 41 | 5.1 | 0 | 0 | 4/4 | 4/4 | 9 / 9 / 0 | under 10 trips |
| that day or the day after (stored rule), 9 in 10 today OR two runs pooled at the lower bar, 7 in 10 | 10 | 8 | 7 | 2 (0) | 10 | 8 of 38 | 58 | 7.2 | 2 | 0 | 4/5 | 4/5 | 17 / 16 / 0 |  |
| that day or the day after (stored rule), said on two mornings running, 6 in 10 | 8 | 6 | 6 | 2 (0) | 8 | 6 of 38 | 42 | 7.0 | 2 | 2 | 3/4 | 3/4 | 17 / 15 / 0 | under 10 trips |
| that day or the day after (stored rule), two runs pooled, 6 in 10 | 11 | 9 | 7 | 2 (0) | 11 | 9 of 38 | 63 | 7.0 | 4 | 1 | 4/5 | 5/6 | 23 / 21 / 0 |  |
| that day or the day after (stored rule), 9 in 10 today OR said twice at the lower bar, 6 in 10 | 10 | 8 | 7 | 2 (0) | 10 | 8 of 38 | 56 | 7.0 | 2 | 0 | 4/5 | 4/5 | 18 / 16 / 0 |  |
| that day or the day after (stored rule), 9 in 10 today OR two runs pooled at the lower bar, 6 in 10 | 12 | 10 | 8 | 2 (0) | 12 | 10 of 38 | 71 | 7.1 | 4 | 0 | 5/6 | 5/6 | 24 / 22 / 0 |  |
| that day or the day after (stored rule), yesterday at 6 in 10, 9 in 10 | 6 | 6 | 6 | 0 (0) | 6 | 6 of 38 | 26 | 4.3 | 0 | 2 | 3/3 | 3/3 | 4 / 4 / 0 | under 10 trips |
| that day or the day after (stored rule), yesterday at 6 in 10, 8 in 10 | 7 | 6 | 6 | 1 (0) | 7 | 6 of 38 | 35 | 5.8 | 1 | 2 | 3/4 | 3/3 | 11 / 10 / 0 | under 10 trips |
| that day or the day after (stored rule), yesterday at 6 in 10, 7 in 10 | 7 | 6 | 6 | 1 (0) | 7 | 6 of 38 | 35 | 5.8 | 1 | 2 | 3/4 | 3/3 | 11 / 10 / 0 | under 10 trips |
| day before to day after, said on two mornings running, 9 in 10 | 4 | 4 | 4 | 0 (0) | 4 | 4 of 38 | 19 | 4.8 | 0 | 4 | 3/3 | 1/1 | 4 / 3 / 0 | under 10 trips |
| day before to day after, two runs pooled, 9 in 10 | 5 | 5 | 5 | 0 (0) | 5 | 5 of 38 | 24 | 4.8 | 0 | 3 | 3/3 | 2/2 | 7 / 6 / 0 | under 10 trips |
| day before to day after, said on two mornings running, 8 in 10 | 6 | 6 | 6 | 0 (0) | 6 | 6 of 38 | 29 | 4.8 | 0 | 2 | 3/3 | 3/3 | 8 / 7 / 0 | under 10 trips |
| day before to day after, two runs pooled, 8 in 10 | 6 | 6 | 6 | 0 (0) | 6 | 6 of 38 | 31 | 5.2 | 0 | 2 | 3/3 | 3/3 | 11 / 10 / 0 | under 10 trips |
| day before to day after, 9 in 10 today OR said twice at the lower bar, 8 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 42 | 5.2 | 0 | 0 | 4/4 | 4/4 | 12 / 11 / 0 | under 10 trips |
| day before to day after, 9 in 10 today OR two runs pooled at the lower bar, 8 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 46 | 5.8 | 0 | 0 | 4/4 | 4/4 | 13 / 12 / 0 | under 10 trips |
| day before to day after, said on two mornings running, 7 in 10 | 8 | 7 | 7 | 1 (0) | 8 | 7 of 38 | 43 | 6.1 | 1 | 1 | 4/5 | 3/3 | 8 / 7 / 0 | under 10 trips |
| day before to day after, two runs pooled, 7 in 10 | 11 | 9 | 7 | 2 (0) | 11 | 9 of 38 | 68 | 7.6 | 3 | 0 | 5/6 | 4/5 | 20 / 18 / 0 |  |
| day before to day after, 9 in 10 today OR said twice at the lower bar, 7 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 50 | 6.2 | 1 | 0 | 4/5 | 4/4 | 12 / 11 / 0 | under 10 trips |
| day before to day after, 9 in 10 today OR two runs pooled at the lower bar, 7 in 10 | 11 | 9 | 7 | 2 (0) | 11 | 9 of 38 | 68 | 7.6 | 3 | 0 | 5/6 | 4/5 | 21 / 19 / 0 |  |
| day before to day after, said on two mornings running, 6 in 10 | 11 | 9 | 7 | 2 (0) | 11 | 9 of 38 | 65 | 7.2 | 3 | 0 | 5/6 | 4/5 | 20 / 17 / 0 |  |
| day before to day after, two runs pooled, 6 in 10 | 12 | 10 | 8 | 2 (0) | 12 | 10 of 38 | 73 | 7.3 | 4 | 0 | 5/6 | 5/6 | 26 / 23 / 0 | 1 ungraded (5-set) |
| day before to day after, 9 in 10 today OR said twice at the lower bar, 6 in 10 | 11 | 9 | 7 | 2 (0) | 11 | 9 of 38 | 65 | 7.2 | 3 | 0 | 5/6 | 4/5 | 22 / 19 / 0 |  |
| day before to day after, 9 in 10 today OR two runs pooled at the lower bar, 6 in 10 | 12 | 10 | 8 | 2 (0) | 12 | 10 of 38 | 73 | 7.3 | 4 | 0 | 5/6 | 5/6 | 27 / 24 / 0 | 1 ungraded (5-set) |
| day before to day after, yesterday at 6 in 10, 9 in 10 | 7 | 7 | 6 | 0 (0) | 7 | 7 of 38 | 35 | 5.0 | 0 | 1 | 3/3 | 4/4 | 7 / 6 / 0 | under 10 trips |
| day before to day after, yesterday at 6 in 10, 8 in 10 | 8 | 7 | 6 | 1 (0) | 8 | 7 of 38 | 43 | 6.1 | 1 | 1 | 3/4 | 4/4 | 13 / 11 / 0 | under 10 trips |
| day before to day after, yesterday at 6 in 10, 7 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 50 | 6.2 | 1 | 0 | 4/5 | 4/4 | 13 / 11 / 0 | under 10 trips |
| any day 3-9 ahead, said on two mornings running, 9 in 10 | 4 | 4 | 4 | 0 (0) | 4 | 4 of 38 | 17 | 4.2 | 0 | 4 | 3/3 | 1/1 | 3 / 3 / 0 | under 10 trips |
| any day 3-9 ahead, two runs pooled, 9 in 10 | 6 | 6 | 6 | 0 (0) | 6 | 6 of 38 | 26 | 4.3 | 0 | 2 | 3/3 | 3/3 | 7 / 7 / 0 | under 10 trips |
| any day 3-9 ahead, said on two mornings running, 8 in 10 | 7 | 7 | 7 | 0 (0) | 7 | 7 of 38 | 35 | 5.0 | 0 | 1 | 4/4 | 3/3 | 9 / 9 / 0 | under 10 trips |
| any day 3-9 ahead, two runs pooled, 8 in 10 | 8 | 7 | 7 | 1 (0) | 8 | 7 of 38 | 42 | 6.0 | 1 | 1 | 4/5 | 3/3 | 11 / 11 / 0 | under 10 trips |
| any day 3-9 ahead, 9 in 10 today OR said twice at the lower bar, 8 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 41 | 5.1 | 0 | 0 | 4/4 | 4/4 | 12 / 12 / 0 | under 10 trips |
| any day 3-9 ahead, 9 in 10 today OR two runs pooled at the lower bar, 8 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 48 | 6.0 | 1 | 0 | 4/5 | 4/4 | 13 / 13 / 0 | under 10 trips |
| any day 3-9 ahead, said on two mornings running, 7 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 50 | 6.2 | 2 | 1 | 5/6 | 3/3 | 9 / 9 / 0 | under 10 trips |
| any day 3-9 ahead, two runs pooled, 7 in 10 | 11 | 9 | 7 | 2 (0) | 11 | 9 of 38 | 63 | 7.0 | 3 | 0 | 5/6 | 4/5 | 20 / 19 / 0 |  |
| any day 3-9 ahead, 9 in 10 today OR said twice at the lower bar, 7 in 10 | 10 | 9 | 7 | 1 (0) | 10 | 9 of 38 | 56 | 6.2 | 2 | 0 | 5/6 | 4/4 | 12 / 12 / 0 |  |
| any day 3-9 ahead, 9 in 10 today OR two runs pooled at the lower bar, 7 in 10 | 11 | 9 | 7 | 2 (0) | 11 | 9 of 38 | 63 | 7.0 | 3 | 0 | 5/6 | 4/5 | 21 / 20 / 0 |  |
| any day 3-9 ahead, said on two mornings running, 6 in 10 | 11 | 9 | 7 | 2 (0) | 11 | 9 of 38 | 63 | 7.0 | 3 | 0 | 5/6 | 4/5 | 25 / 22 / 0 |  |
| any day 3-9 ahead, two runs pooled, 6 in 10 | 14 | 12 | 10 | 2 (0) | 14 | 13 of 38 | 84 | 7.0 | 6 | 0 | 6/7 | 6/7 | 33 / 29 / 1 | 1 ungraded (5-set) |
| any day 3-9 ahead, 9 in 10 today OR said twice at the lower bar, 6 in 10 | 11 | 9 | 7 | 2 (0) | 11 | 9 of 38 | 63 | 7.0 | 3 | 0 | 5/6 | 4/5 | 27 / 24 / 0 |  |
| any day 3-9 ahead, 9 in 10 today OR two runs pooled at the lower bar, 6 in 10 | 14 | 12 | 10 | 2 (0) | 14 | 13 of 38 | 84 | 7.0 | 6 | 0 | 6/7 | 6/7 | 34 / 30 / 1 | 1 ungraded (5-set) |
| any day 3-9 ahead, yesterday at 6 in 10, 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 8 of 38 | 40 | 5.0 | 0 | 0 | 4/4 | 4/4 | 6 / 6 / 0 | under 10 trips |
| any day 3-9 ahead, yesterday at 6 in 10, 8 in 10 | 9 | 8 | 7 | 1 (0) | 9 | 8 of 38 | 48 | 6.0 | 1 | 0 | 4/5 | 4/4 | 13 / 12 / 0 | under 10 trips |
| any day 3-9 ahead, yesterday at 6 in 10, 7 in 10 | 10 | 9 | 7 | 1 (0) | 10 | 9 of 38 | 56 | 6.2 | 2 | 0 | 5/6 | 4/4 | 13 / 12 / 0 |  |

## Idea 4: eleven versions on the reforecast Wednesdays (`s4_refc11.py`, `out_s4_refc11.txt`)

431 Wednesdays, 2000-2019, all with 11 versions (the stored five + p05-p10). Same per-version test, same scale (0.740).
**One morning in seven: the trip counts below are 3 to 6. Nothing here is a rate.**

- **Counts side by side** (every Wednesday x target day 3-8, stored two-day window): when the five say 5 of 5 (28
  pairs), the eleven say 10 or 11 of 11 on 21 (75%) and 9+ on 24. When the five say 4 of 5 (24 pairs), the eleven say
  10 of 11 on 7 (29%): about 3 times in 10 a "4 of 5" hides a strong call. 3 of 5 never hides one (0 of 47).
  The six extra versions alone, when the five are unanimous: 6 of 6 on 12, 5 of 6 on 9, 4 or fewer on 7.
- **Wednesday decision mornings re-graded:** with 11 versions, strong (10 or 11 of 11) = **3 trips, 3 strict prizes**
  (17 Nov 2010, 14 Mar 2012, 6 Feb 2019). All three read 4 of 5 on the stored five, so the 5-version A0 flew none of
  them (0 Wednesday trips at 5 of 5). At 4 of 5 the five fly 6 Wednesday trips, 6 prizes; at 3 of 5, 9 trips, 8 prizes,
  1 nothing. With 11 versions at 6 in 10: 5 trips, 5 prizes.
- **What a 5-of-5 means for a full ensemble.** Two separate effects:
  1. Sampling. Taking the big forecasts' own counts: when a random five would all call it, the full ensemble is at
     9 in 10+ in 73% of cases, 8-9 in 14%, lower in 13%; and when the full ensemble is at 9 in 10+, a random five are
     unanimous 71% of the time. Cut down to five versions and run through the same trip simulation (30 random draws),
     the big forecasts give 7.7 trips, 6.7 prizes (87%) against A0's 8 / 8; cut to eleven (10 of 11 needed), 7.9 trips,
     7.1 prizes (91%). So 5 of 5 is a blunter bar, not a stricter one: about as many calls, 1 or 2 of them on a weaker
     forecast, and 1 or 2 real strong calls missed. If each version called it independently with chance p, 5 of 5
     passes 33% of the time at p = 0.8 where 28 of 31 passes 11%, and 59% against 62% at p = 0.9.
  2. The model. The reforecast reads LOWER than the operational forecast on the same mornings. In the overlap (Jan 2017
     - Dec 2019), on the six workable pairs where the 21-version forecast stood at 9 in 10+, the five stood at 2, 3, 3,
     3, 3 and 4 of 5; A0's three storms of those winters read 4, 3 and 3 of 5. That is why 5-of-5 fires 0.25 times a
     winter there against 0.8 for the live rule.
  Together: the 5-version "5 of 5" record (5 of 5; 9 of 9 or 9 of 10 with a wide window) is too strict a stand-in for
  the live strong call, and its "4 of 5 or more" record (18 trips, 17 prizes) is probably the nearer one. Neither can
  be converted into a rate for 28 of 31; they only say that the top grade held up in 20 other winters.

## Idea 5: the split by halves and the independent check

The halves and the 5-version set are columns of every table above. What they show:

- A0 is 4 of 4 in each half. B is 6 of 7 and 6 of 8.
- The window's gain at 7 in 10 is all in 2017-21 (three trips); at 6 in 10 it is one prize in each half plus a
  "nothing". The 3 in bar's gain is spread over both halves, and so are its misses (any day 3-9, 3 in, 9 in 10: 7 of 8
  and 6 of 8).
- On the 5-version set every widening adds trips at the rate of the grade it is added to (4 of 5: 17 of 18 becomes 18
  of 21 to 20 of 23; 3 of 5: 30 of 38 becomes 33 of 42), never better.
- Two-run confirmation disagrees between the two sets (worse on big, a little better on the 5-version set).

Rows resting on fewer than 10 big-forecast trips are marked in the tables. That includes A0 itself and every variant
at 9 in 10 with 5 in.

## New trips (big forecasts)

**Window at 9 in 10 (the idea as asked): none.** Every window flies A0's eight mornings and no other.

Every morning that ANY of the 123 variants flew and A0 did not (24 mornings; the counts are for the best target day
whose timing worked; "yesterday" is yesterday's run for the same days):

| Decided | Fly | On site (typical) | What happened | Park | A0 / B that morning | Stored count | Any day 3-9 | Stored at 3 in | Yesterday (stored) | Flown by |
|---|---|---|---|---|---|---|---|---|---|---|
| 2018-01-16 | 2018-01-17 | 2018-01-18 to 2018-01-26 (9 d) | nothing | open | no call (under 6 in 10) | 9/21 | 14/21 | 11/21 | 4/21 | 5 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2018-03-11 | 2018-03-12 | 2018-03-13 to 2018-03-18 (6 d) | prize 03-17 | open | POSSIBLE (B) | 13/21 | 17/21 | 18/21 | 4/21 | 40 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2018-11-25 | 2018-11-26 | 2018-11-27 to 2018-12-03 (7 d) | prize 12-02 | open | no call (under 6 in 10) | 10/21 | 12/21 | 16/21 | 6/21 | 3 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2018-11-26 | 2018-11-27 | 2018-11-28 to 2018-12-03 (6 d) | prize 12-02 | open | no call (under 6 in 10) | 10/21 | 12/21 | 14/21 | 10/21 | 2 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2019-01-03 | 2019-01-04 | 2019-01-05 to 2019-01-11 (7 d) | nothing | open | no call (under 6 in 10) | 7/21 | 10/21 | 13/21 | 8/21 | 2 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2019-01-30 | 2019-01-31 | 2019-02-01 to 2019-02-06 (6 d) | prize 02-06 | closed on 1 of his days; prize day open | no call (under 6 in 10) | 10/21 | 11/21 | 16/21 | 4/21 | 12 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2019-02-06 | 2019-02-07 | 2019-02-08 to 2019-02-13 (6 d) | prize 02-11 | open | no call (under 6 in 10) | 12/21 | 15/21 | 15/21 | 9/21 | 16 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2019-11-24 | 2019-11-25 | 2019-11-26 to 2019-12-03 (8 d) | snow no view | open | POSSIBLE (B) | 17/21 | 18/21 | 19/21 | 12/21 | 89 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2020-01-06 | 2020-01-07 | 2020-01-08 to 2020-01-13 (6 d) | nothing | open | no call (under 6 in 10) | 2/21 | 7/21 | 5/21 | 3/21 | 2 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2021-01-22 | 2021-01-23 | 2021-01-24 to 2021-01-31 (8 d) | prize 01-30 | closed on 9 of his days; prize not reachable | POSSIBLE (B) | 19/31 | 23/31 | 19/31 | 17/31 | 35 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2021-12-20 | 2021-12-21 | 2021-12-22 to 2021-12-28 (7 d) | prize 12-26 | open | no call (under 6 in 10) | 16/31 | 20/31 | 19/31 | 15/31 | 5 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2022-11-04 | 2022-11-05 | 2022-11-06 to 2022-11-11 (6 d) | prize 11-09 | open | no call (under 6 in 10) | 17/31 | 17/31 | 26/31 | 22/31 | 15 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2022-11-28 | 2022-11-29 | 2022-11-30 to 2022-12-06 (7 d) | part | open | no call (under 6 in 10) | 5/31 | 10/31 | 19/31 | 4/31 | 4 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2022-12-06 | 2022-12-07 | 2022-12-08 to 2022-12-13 (6 d) | prize 12-12 | open | POSSIBLE (B) | 21/31 | 21/31 | 28/31 | 3/31 | 34 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2022-12-31 | 2023-01-01 | 2023-01-02 to 2023-01-07 (6 d) | part | open | no call (under 6 in 10) | 6/31 | 12/31 | 20/31 | 5/31 | 4 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2023-01-11 | 2023-01-12 | 2023-01-13 to 2023-01-19 (7 d) | prize 01-17 | open | no call (under 6 in 10) | 12/31 | 18/31 | 21/31 | 14/31 | 13 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2023-02-19 | 2023-02-20 | 2023-02-21 to 2023-03-01 (9 d) | snow no view | closed on 5 of his days | POSSIBLE (B) | 23/31 | 24/31 | 28/31 | 12/31 | 32 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2023-03-02 | 2023-03-03 | 2023-03-04 to 2023-03-07 (4 d) | prize 03-07 | closed on 5 of his days; prize not reachable | POSSIBLE (B) | 19/31 | 19/31 | 23/31 | 8/31 | 8 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2023-03-23 | 2023-03-24 | 2023-03-25 to 2023-04-03 (10 d) | part | open | no call (under 6 in 10) | 0/31 | 21/31 | 0/31 | 0/31 | 2 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2023-03-26 | 2023-03-27 | 2023-03-28 to 2023-04-04 (8 d) | part | open | POSSIBLE (B) | 20/31 | 21/31 | 20/31 | 27/31 | 25 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2024-01-04 | 2024-01-05 | 2024-01-06 to 2024-01-08 (3 d) | prize 01-07 | open | no call (under 6 in 10) | 8/31 | 17/31 | 18/31 | 4/31 | 2 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2024-02-24 | 2024-02-25 | 2024-02-26 to 2024-03-04 (8 d) | prize 03-04 | closed on 3 of his days; prize day open | no call (under 6 in 10); A0 flew this storm on the call of 2024-02-27 | 0/31 | 27/31 | 2/31 | 1/31 | 7 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2025-03-03 | 2025-03-04 | 2025-03-05 to 2025-03-11 (7 d) | part | open | no call (under 6 in 10); A0 flew this storm on the call of 2025-03-10 | 12/31 | 18/31 | 25/31 | 4/31 | 12 of 123 variants; none of the 5 in windows at 9 in 10 |
| 2025-03-09 | 2025-03-10 | 2025-03-11 to 2025-03-16 (6 d) | prize 03-15 | open | POSSIBLE (B); A0 flew this storm on the call of 2025-03-10 | 26/31 | 27/31 | 26/31 | 27/31 | 91 of 123 variants; none of the 5 in windows at 9 in 10 |

Of the 16 mornings no stored rule flew: 8 prizes on 7 storms (25 / 26 Nov 2018, 30 Jan 2019, 6 Feb 2019, 20 Dec 2021,
4 Nov 2022, 11 Jan 2023, 4 Jan 2024), 2 on storms A0 flew anyway (24 Feb 2024 a prize by merging into A0's call, 3 Mar
2025 a "part" a week before A0's call), 3 "nothing" and 3 "part". Nine of the 16 are flown only with a 3 in or 4 in
bar; the other seven come from the widest windows at 6 or 7 in 10 or from pooling two runs. No one variant takes the
prizes without the misses.

Four variants, listed because they have the most prizes for few wasted trips (chosen AFTER seeing the results: an
illustration of what a second grade could look like, not a recommendation). Trips that are not A0's:

Any day 3-9, 5 in, 7 in 10 (13 trips, 11 prizes, 9 park open; 5-version set 23 / 20 / 1 nothing):

| Decided | Count | Fly | Aimed clear day | On site | What happened | Prize vs aimed day | Park | A0 / B that morning (stored count) |
|---|---|---|---|---|---|---|---|---|
| 2018-03-11 | 17 of 21 | 2018-03-12 | 2018-03-17 | 2018-03-13 to 2018-03-18 (6 d) | prize 03-17 | on it | open | POSSIBLE (B) (13 of 21, day 6) |
| 2019-02-06 | 15 of 21 | 2019-02-07 | 2019-02-11 | 2019-02-08 to 2019-02-12 (5 d) | prize 02-11 | on it | open | no call (12 of 21, day 5) |
| 2019-11-24 | 18 of 21 | 2019-11-25 | 2019-11-28 | 2019-11-26 to 2019-12-02 (7 d) | snow no view | - | open | POSSIBLE (B) (17 of 21, day 4) |
| 2021-01-22 | 23 of 31 | 2021-01-23 | 2021-01-30 | 2021-01-24 to 2021-01-31 (8 d) | prize 01-30 | on it | closed 9 d, prize not reachable | POSSIBLE (B) (19 of 31, day 8) |
| 2023-02-19 | 24 of 31 | 2023-02-20 | 2023-02-25 | 2023-02-21 to 2023-03-01 (9 d) | snow no view | - | closed 5 d | POSSIBLE (B) (23 of 31, day 6) |
| 2025-03-09 | 27 of 31 | 2025-03-10 | 2025-03-14 | 2025-03-11 to 2025-03-15 (5 d) | prize 03-15 | +1 d | open | POSSIBLE (B) (26 of 31, day 5); same storm as A0's call of 2025-03-10 |

Any day 3-9, 4 in, 8 in 10 (12 trips, 11 prizes, 9 park open; 5-version set 42 / 35 / 4 nothing):

| Decided | Count | Fly | Aimed clear day | On site | What happened | Prize vs aimed day | Park | A0 / B that morning (stored count) |
|---|---|---|---|---|---|---|---|---|
| 2018-03-11 | 18 of 21 | 2018-03-12 | 2018-03-17 | 2018-03-13 to 2018-03-18 (6 d) | prize 03-17 | on it | open | POSSIBLE (B) (13 of 21, day 6) |
| 2019-11-24 | 19 of 21 | 2019-11-25 | 2019-11-29 | 2019-11-26 to 2019-12-03 (8 d) | snow no view | - | open | POSSIBLE (B) (17 of 21, day 4) |
| 2021-01-22 | 26 of 31 | 2021-01-23 | 2021-01-30 | 2021-01-24 to 2021-01-31 (8 d) | prize 01-30 | on it | closed 9 d, prize not reachable | POSSIBLE (B) (19 of 31, day 8) |
| 2022-12-06 | 26 of 31 | 2022-12-07 | 2022-12-12 | 2022-12-08 to 2022-12-13 (6 d) | prize 12-12 | on it | open | POSSIBLE (B) (21 of 31, day 6) |
| 2025-03-09 | 28 of 31 | 2025-03-10 | 2025-03-14 | 2025-03-11 to 2025-03-15 (5 d) | prize 03-15 | +1 d | open | POSSIBLE (B) (26 of 31, day 5); same storm as A0's call of 2025-03-10 |

Day before to two after, 3 in, 9 in 10 (13 trips, 11 prizes, 10 park open; 5-version set 32 / 25 / 2 nothing):

| Decided | Count | Fly | Aimed clear day | On site | What happened | Prize vs aimed day | Park | A0 / B that morning (stored count) |
|---|---|---|---|---|---|---|---|---|
| 2018-03-11 | 20 of 21 | 2018-03-12 | 2018-03-17 | 2018-03-13 to 2018-03-18 (6 d) | prize 03-17 | on it | open | POSSIBLE (B) (13 of 21, day 6) |
| 2019-01-30 | 19 of 21 | 2019-01-31 | 2019-02-04 | 2019-02-01 to 2019-02-06 (6 d) | prize 02-06 | +2 d (extra days) | closed 1 d | no call (10 of 21, day 4) |
| 2019-11-24 | 20 of 21 | 2019-11-25 | 2019-11-29 | 2019-11-26 to 2019-12-03 (8 d) | snow no view | - | open | POSSIBLE (B) (17 of 21, day 4) |
| 2022-12-06 | 28 of 31 | 2022-12-07 | 2022-12-12 | 2022-12-08 to 2022-12-13 (6 d) | prize 12-12 | on it | open | POSSIBLE (B) (21 of 31, day 6) |
| 2023-02-19 | 28 of 31 | 2023-02-20 | 2023-02-25 | 2023-02-21 to 2023-03-01 (9 d) | snow no view | - | closed 5 d | POSSIBLE (B) (23 of 31, day 6) |

Any day 3-9, 3 in, 9 in 10 (16 trips, 13 prizes, 11 park open; 5-version set 31 / 26 / 2 nothing):

| Decided | Count | Fly | Aimed clear day | On site | What happened | Prize vs aimed day | Park | A0 / B that morning (stored count) |
|---|---|---|---|---|---|---|---|---|
| 2018-03-11 | 20 of 21 | 2018-03-12 | 2018-03-17 | 2018-03-13 to 2018-03-18 (6 d) | prize 03-17 | on it | open | POSSIBLE (B) (13 of 21, day 6) |
| 2019-01-30 | 19 of 21 | 2019-01-31 | 2019-02-03 | 2019-02-01 to 2019-02-06 (6 d) | prize 02-06 | +3 d (extra days) | closed 1 d | no call (10 of 21, day 4) |
| 2019-11-24 | 20 of 21 | 2019-11-25 | 2019-11-29 | 2019-11-26 to 2019-12-03 (8 d) | snow no view | - | open | POSSIBLE (B) (17 of 21, day 4) |
| 2021-01-22 | 29 of 31 | 2021-01-23 | 2021-01-26 | 2021-01-24 to 2021-01-30 (7 d) | prize 01-30 | +4 d (extra days) | closed 8 d, prize not reachable | POSSIBLE (B) (19 of 31, day 8) |
| 2022-12-06 | 28 of 31 | 2022-12-07 | 2022-12-12 | 2022-12-08 to 2022-12-13 (6 d) | prize 12-12 | on it | open | POSSIBLE (B) (21 of 31, day 6) |
| 2023-01-11 | 29 of 31 | 2023-01-12 | 2023-01-19 | 2023-01-13 to 2023-01-20 (8 d) | prize 01-17, 01-20 | -2 d | open | no call (12 of 31, day 8) |
| 2023-02-19 | 28 of 31 | 2023-02-20 | 2023-02-25 | 2023-02-21 to 2023-03-01 (9 d) | snow no view | - | closed 5 d | POSSIBLE (B) (23 of 31, day 6) |
| 2025-03-03 | 28 of 31 | 2025-03-04 | 2025-03-07 | 2025-03-05 to 2025-03-11 (7 d) | part | - | open | no call (12 of 31, day 4); same storm as A0's call of 2025-03-10 |
| 2025-03-09 | 29 of 31 | 2025-03-10 | 2025-03-14 | 2025-03-11 to 2025-03-15 (5 d) | prize 03-15 | +1 d | open | POSSIBLE (B) (26 of 31, day 5); same storm as A0's call of 2025-03-10 |

## What might be worth putting to the owner

1. **No change to FLY TOMORROW.** The window idea is already in it, and no wider window finds another strong call.
2. **Do not add a two-run confirmation.** It would have cut the strong calls from 8 to 4.
3. **Two numbers for the message, information only:** beside the stored count, "N of M have the storm clearing on some
   day 3-9 ahead" and "N of M at 3 in". On B's POSSIBLE mornings they separate "the storm is agreed, the detail is
   not" (11 Mar 2018: 13 of 21 stored, 17 any day, 18 at 3 in; 6 Dec 2022: 21 of 31, 28 at 3 in) from "half the
   versions have no storm" (16 Jan 2018: 9 of 21, 11 at 3 in). They did not separate prizes from misses cleanly
   (24 Nov 2019 and 19 Feb 2023, both misses, read 18-20 of 21 and 24-28 of 31).
4. **A second grade defined by 3 in, any day, 9 in 10** is a possible alternative wording of POSSIBLE (16 trips, 13
   prizes, 11 with the park open, against B's 15 / 12 / 9), but the difference is two trips and it was not planned
   as a single hypothesis. A lead to keep on paper, as the earlier "looser rule" lead was.
5. **Eleven versions:** the 5-version history understates how often a strong call would have fired (a 4 of 5 hid a
   10 of 11 about 3 times in 10, and the reforecast reads low against the operational forecast). Fetching p05-p10 for
   every day, not only Wednesdays, would turn 3 trips into about 20 and is the only route here to more strong-call
   evidence.

## Limits

- **Small numbers.** A0 is 8 trips. Every difference reported is 1 to 5 trips. Nothing here separates a variant at
  75% from one at 90%.
- **No unseen data.** These are the same ten winters every earlier rule, scale and bar was chosen on. 123 variants on
  them is a many-comparisons exercise; the best-looking row is expected to be partly luck.
- **Truth unknown.** A trip whose stay holds a day the truth cannot grade (both stations missing, or no reanalysis),
  and no prize day, gets outcome None; `arrive.simulate` then drops it silently: not a trip, not a miss, and he is
  treated as free the next morning. Counted here per variant ("ungraded"): on the big forecasts only 22 Dec 2025
  (station reports missing 26 Dec; flown by the 3 in, 8 in 10 variants); on the 5-version set 24 Feb 2010, 28 Mar 2010,
  23 Mar 2012, 13 Dec 2012, 16 Feb 2013. Where the valley station is missing Hetch Hetchy stands in at any amount (the
  strict reading used everywhere). In the in-first test and the snow-day test a missing snow report counts as zero.
- **Closures** are the list in truth/closures.csv, which says of itself that it is not complete; before 2017 it holds
  one entry (2011), so "park open" on the 5-version set means little.
- **The 5-version set is not the live forecast with fewer versions** (idea 4): shares do not carry over.
- **The European forecast is not in this study.** The live watcher reads it too; the window and bar effects on its 50
  versions were not tested.
- **Design choices made here** (all in `PLAN.md` before the runs, except the "added after" rows): which target day a
  wide window aims at (highest window share, then the day most versions clear on); the stay still ends at the aimed
  day + 1 (+3); windows are cut at report day 9; yesterday's run drops the day it cannot see.
- The snow scale is fitted on these winters; the earlier finding that 6 of B's 15 trips sit within 15% of the 5 in line
  applies to every bar variant here too.
