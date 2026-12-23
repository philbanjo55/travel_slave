# When to chase a Yosemite snow storm: the storm watch, tested (22 Dec 2026)

> **Audited 23 Dec 2026: read `yose_storm_audit_2026-12-23.md` first.** The numbers below reproduce exactly, but the
> prize as defined here is generous and "about 8 in 10" is flattering. Plan on about 7 in 10. The check two days before
> is withdrawn as a rule. The 51-version trips are the same storms as three of the 31-version ones.

Phil, 22 Dec 2026: "Kick off as massively train/test/tune the watcher ... I want it to be as sure as shit"; "Remember what
the goal is, to determine the best time to chase the storm."
Report page for Phil: https://claude.ai/artifact/JESXUWGb9KoF6doXZSjRhT (source `tools/yose_storm/report_page.py`).
This replaces the first test (`yose_storm_watch_2026-12-22.md`), which scored a looser question (3 in+ within a day
either side of the days named: about 9 in 10) and tested a 5-version forecast only.

## What is scored
The prize ("payoff day"): a day the cliffs can be seen with 3 in+ of fresh snow on the valley floor.
- snow: GHCN-Daily, Yosemite Park HQ (USC00049855) where it has a real value, else Hetch Hetchy (USC00043939). Rows flagged
  "missing, presumed zero" (M flag P) or failing a quality check are dropped, and a report of 3 in+ on almost no water
  (more than 25 to 1) is treated as a typing slip. Fresh = 3 in+ in the three reports ending that morning, some of it in the last two.
- clear: reanalysis low cloud 9 AM-3 PM <= 50%, no more than 1 mm of rain or snow 9 AM-4 PM, and, from 2007, the valley
  camera archive showing the cliffs (`truth/camera_open_daily.csv.gz`, built by a checker; agrees with 230 of 236 labelled days).
A trip = arrive the evening before, 2 full days in the valley. A random 2-day winter trip hits a prize day about 8% of the time.

## Forecasts, as issued at the time (grid point by the valley, 00 UTC runs)
| Set | Versions | Winters | Source |
|---|---|---|---|
| R5 | 5 | 2000-2019 (20) | NOAA GEFS v12 reforecast |
| G31 | 31 | Nov 2020 - Mar 2026 (6) | NOAA GEFS as run (AWS) |
| E51 | 51 (50 since May 2026) | Nov 2023 - Mar 2026 (3) | ECMWF open data (Google mirror): what the live watcher reads |

A version calls a prize day when its own snow for those report days (water x a snow ratio from its 850 hPa temperature
x a wet-bias scale fitted once per set) is at least `need` inches and its late morning and afternoon are dry. The watch
number for a trip = the share of versions calling a prize day on either of its two days.

## The rule and how trips booked on it turned out
Trip simulator (`policy.py`): each morning, book the 2-day trip whose first day is 3-6 days ahead when the share is high
enough; one trip at a time; graded on the truth above.

| Signal | Set | Trips (a winter) | Prize | Prize or a clear day with 1-3 in | Nothing |
|---|---|---|---|---|---|
| GO: 9 in 10 versions (all 5 in R5) give 5 in+ | R5, 20 winters | 41 (2.0) | 80% | 80% | 5% |
| | R5, with the check 2 days before | 30 (1.4) | 90% | 90% | 0% |
| | R5 odd winters / even winters | 23 / 18 | 70% / 94% | | 9% / 0% |
| | G31, 6 winters | 12 (2.0) | 83% | 92% | 0% |
| | E51, 3 winters | 3 (1.0) | 100% | 100% | 0% |
| LIKELY: most versions (4 of 5 in R5, 6 in 10 in G31 / E51) give 5 in+ | R5 | 72 (3.4) | 71% | 79% | 10% |
| | G31 | 15 (2.5) | 80% | 87% | 7% |
| | E51 | 3 (1.0) | 100% | 100% | 0% |

GO over R5 + G31: 53 trips, 43 prizes (81%), 2 with nothing. The other misses are a storm with the view or the timing off.
The check 2 days before (drop the trip if under half of the versions still call it at 3 in) dropped 1 trip in 4 in R5;
about 4 in 10 of the dropped ones would have been prizes.

## The best time
- **Book** when GO shows. In the simulator that was 4.0-4.7 days before the first day on average. Accuracy does not rise by
  waiting: GO alert days were right 76-92% at every lead from 2 to 7 days (R5 + G31 pooled: 92, 84, 81, 76, 85, 81%), with no steady trend. What changes is
  coverage: of real prize spells, GO had flagged 24 / 43 / 33 / 33 / 9 / 14% at 2 / 3 / 4 / 5 / 6 / 7 days ahead (G31).
- **Be there** the night the snow stops. Of 120 storms of 3 in+ (26 winters), the first clear day was the same day as the
  last snowy report in 56%, the next day in 33% (89% by the next day). Two full days cover it.
- **Season**: bare ground by the next morning after 7-10% of December and January storms, about 44% of February and March
  ones (late snow on bare ground melts in a day).
- About 4 prize spells a winter; GO catches about 4 in 10 of them, LIKELY about 6 in 10. One winter of 27 (2014-15) had none.

## Does the 5-version test carry to the live 51-version forecast?
- Size test on G31, same days: skill (Brier skill score for a prize day on the trip) with all 31 versions 0.24-0.26 at 3-6
  days ahead, with 5 of them 0.14-0.17 (20 random picks). More versions help.
- E51 against G31 on the same 449 days: 0.27-0.45 against 0.12-0.34 at 2-5 days ahead. The European forecast is no worse.
- So the live watch should do at least as well as R5. The direct evidence on E51 itself is only 3 GO trips.

## Checked by three independent checkers
1. Forecast files: 153 rows re-read from the source with separate code, max difference = rounding; units, run hour and
   completeness hold. Noted: the three grid points sit over high terrain (the wet-bias scale is fitted per set; ECMWF's
   0.4 degree period to Feb 2024 is brought to the 0.25 degree footing), one start day with a gap, no control version in
   ECMWF since May 2026, runs sometimes reach the mirror late (the watcher falls back to the day before).
2. Truth: found that the first "clear" rule passed lulls in the middle of a storm (about 1 in 5 such days had the cliffs
   hidden on the cameras) and one typing slip in the station record. Both fixed; the camera archive added to the truth.
   Storm shape and snow persistence re-derived and confirmed.
3. Scoring: rebuilt from the written definition with separate code; every number reproduced exactly. Found the scripts
   used different sets of start days (2-4 points); now one rule (`chase.usable`). Its read on trust: the effect is real
   (8% by chance against about 3 in 4), alert days of one storm are not independent, leads cannot be ranked by accuracy,
   and E51 alone is too small to set a threshold.
An earlier checker found the first watcher read the archive's water amounts 3 times too low (`weather_ensemble.precip_mm10`
is one hour's amount at each stored step, not the step total): fixed in `check.py`.

## Limits
GO is about 8 in 10, give or take 1, not certain. E51 has 3 winters. Snow truth leans on Hetch Hetchy where the valley
record has gaps. Cameras start in 2007. The snow ratio table was fitted on R5's temperatures. Warm storms, with the snow
line at the valley floor, are the ones missed.

## Live
`tools/yose_storm/watch.py` (rule in `rule.json`) reads today's ECMWF and GEFS runs directly, daily at ~2:50 PM ET
(scheduled task "Yosemite storm watch"), and logs `yose_storm_watch2: <verdict>` to `app_logs`. First reading 22 Dec:
WATCHING for Sat 26 Dec (7 of 50 European, 18 of 31 American versions). The first watcher had Fri 25 Dec as a heads-up
(NWS 4 in, snow level 3,400 ft); the tested rule reads that system as mostly rain on the floor. To grade when the station
and camera record are in.

## Rerun
`cd tools/yose_storm && ./run_all.sh && python3 summary.py` (results in `results/`); data by
`.github/workflows/yose-storm-ens.yml` and `yose-storm-reforecast.yml` on branch `claude/yose-storm`.
