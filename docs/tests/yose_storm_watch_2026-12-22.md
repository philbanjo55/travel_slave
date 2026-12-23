# Yosemite storm watch: test on past winters (22 Dec 2026)

Phil: "We need to make a test the storm watch on all past winters"; "see how far out we can truly determine a storm
enough to book trips". Backlog Y45 (tests), Y46 (how far ahead), Y48 (tune the warning), Y47 (chase plan).

## What was tested

- **Forecasts as they were issued:** NOAA's GEFS v12 reforecast, 2000-2019, 5 versions a day, read at the grid
  point by the valley for every day 1 Nov - 31 Mar (3,025 start days; `tools/yose_storm/reforecast.py`, run on
  GitHub's machines by `.github/workflows/yose-storm-reforecast.yml`, data in `tools/yose_storm/reforecast/`).
- **What came:** daily new snow at the valley floor station (GHCN USC00049855) where it has a real value, else
  Hetch Hetchy (USC00043939, same elevation, 23 km north). The valley's snowfall record is mostly "missing,
  presumed zero" (flag P) in winters 2001-2010; counting those as real zeros made real storms look like busts.
- **A storm** = 3 in or more of new snow in two days. 104 in 21 winters (about 5 a winter); 100 have forecasts.
- **Forecast snow** = forecast water x a snow ratio by the 850 hPa temperature (fitted on the stations,
  `cal_ratio.py`) x 0.67 for the model's wet bias. A version "calls a storm" at 3 in or more in the two days.
- Scoring: `tools/yose_storm/backtest.py`. Chart: `yose_storm_watch_2026-12-22.png`.

## Result

| Days before the snow | All 5 agree: storms flagged | 3 in+ came within a day (exact 2 days) | bust, under 1 in | 4 of 5 agree: storms flagged | 3 in+ came within a day | bust |
|---|---|---|---|---|---|---|
| 1 | 47% | 92% (83%) | 6% | 61% | 80% | 11% |
| 2 | 36% | 83% (84%) | 9% | 52% | 77% | 11% |
| 3 | 28% | 89% (82%) | 5% | 41% | 80% | 10% |
| 4 | 20% | 87% (76%) | 8% | 37% | 75% | 19% |
| 5 | 18% | 88% (73%) | 6% | 29% | 69% | 21% |
| 6 | 9% | 94% (77%), 18 cases | 6% | 26% | 73% | 19% |
| 7 | 5% | 87% (72%), 15 cases | 13% | 16% | 67% | 26% |

- When all versions agree the warning is right about 9 times in 10 (3 in or more within a day either side;
  about 3 in 4 on the exact two days at 4-7 days), at any range out to 6 days. Chance is about 13%.
- What changes with range is how many storms get that agreement: half the day before, a quarter at 3 days,
  a fifth at 4-5 days (about one storm a winter), a tenth at 6.
- With 4 of 5 agreeing: about 2 storms a winter flagged at 4 days, right 3 times in 4, bust 1 in 5.
- Same picture in even and odd winters, and against either station alone.

Recent winters, today's models (7 models, forecasts made 1-7 days ahead, Open-Meteo archive, Feb 2024 - Dec 2026;
`recent_models_test.py`): the three big cold storms (7 in Mar 2024, 12 in Mar 2025, 35 in Feb 2026) had every model
agreeing 5-6 days ahead and the watch rule fired 3-5 days ahead, no bust. Missed: three storms with the snow line
at the valley floor (15 in on 2 Mar 2025, 5 in and 3 in in Feb 2024): the models had them as rain or little.

## Checked three times, independently

1. Forecast data vs NOAA's source: 36 rows refetched, all match; all 21 winters complete (172 duplicate rows in
   one NOAA file, harmless here).
2. Station truth: flag P = "missing presumed zero" (NOAA's readme); valley record 10.5% real values 2001-2010;
   89 storms rebuilt exactly (104 once 76 mm counts as 3 in); four big storms checked against park releases.
3. Scoring rebuilt from the written rule: every figure reproduced. Its corrections are applied above: a storm
   counts as flagged only by forecasts read at least that many days ahead, and the exact-days figure is shown
   beside the within-a-day one.

## Limits

- 5 versions of a 2020-era model; the live watch reads 51 versions of today's ECMWF, which should do no worse.
- The snow ratio and the 0.67 scale were fitted on the same winters (a looser scale flags more storms and busts more).
- Long-range cells are 15-40 cases; differences of 10 points between cells are noise.
- 43% of days take their snow from Hetch Hetchy (about 18% lower amounts than the valley, a day of timing slop).
- Not tested yet: the clear day after the storm, and the live rule's own thresholds (40 of 51, NWS snow level).
