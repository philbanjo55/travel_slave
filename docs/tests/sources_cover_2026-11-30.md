# Do T's 7 weather sources cover enough? (30 Nov 2026)

Phil's question before the weather stories screen uses more sources: do the 7 services T plans on
already cover what really happens, and are the extra saved versions signal or noise?

Scripts: `tools/weather_cover/winter_seven.py`, `tools/weather_cover/fall_ensemble.py` (they read JSON
pulled with SQL from `replay_wx`, `replay_hidden_vote`, `weather_ensemble`; the queries are in the
session notes, paths point at a scratch folder). Report only, nothing in T changed.

## 1. The 7, two winters (30 Nov - 31 Jan, 2024-25 and 2025-26)

378 day-parts (morning / midday / afternoon), truth = camera vote, each service's cloud turned into
peaks-out odds with a leave-one-winter-out table (as T does). Peaks were out in 48%.

| services saying "out" (of 7) | times | really out |
|---|---|---|
| 0 | 92 | 14% |
| 1 | 65 | 28% |
| 2 | 55 | 33% |
| 3 | 31 | 55% |
| 4 | 37 | 73% |
| 5 | 18 | 89% |
| 6 | 24 | 83% |
| 7 | 56 | 93% |

Complete surprises day-ahead: 17 of 378 (4.5%): peaks out with no service calling it 13 (7% of the
out-parts), hidden with all seven saying out 4 (2%). Two days ahead 21 + 0, three days ahead 15 + 4.
Adding Japan (JMA, has history, not in T's builds): surprises 13 -> 9, Brier 0.168 -> 0.161.

## 2. The saved extra versions (20 Oct - 30 Nov 2026, 41 days, 113 three-hour blocks)

Only ECMWF's 51 versions have cloud saved. The US (GFS) and UK sets were saved with visibility only,
so "about 100 versions" was wrong: it is 51, all from one service.

How well each sorts hidden from clear (AUC, 50 = coin flip): ECMWF single 81, the 51's average total
cloud 84, the 51's average LOW cloud 91, T's 7 average cloud 77, 7 + 51 together 82.

The 51 agree with each other more than the 7 do (spread 16 vs 25 cloud points). All 51 cloudy on 34
blocks, peaks out anyway on 3; all 7 cloudy on 25 blocks, out anyway on 0.

## Reading

- The 7 cover the range: about 1 day-part in 20 was something none of them called.
- The 51 are not noise, but they are one service's opinion repeated: sharper odds, no wider cover.
- Small sample for part 2 (one autumn, raw cloud thresholds). ECMWF low cloud beating total cloud
  repeats the 8-9 Nov layer tests (better odds, no better plans in T).
