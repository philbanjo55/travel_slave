# The European forecast over ten winters: can a European-only strong call be flown on? (24 Dec 2026)

Backtest only. Nothing in the live watcher, `rule.json`, `message.py`, `chase.py`, `ab.py`, `arrive.py`, `exam.py` or the
stored data folders was changed; every file of this study is in this folder. Scripts: `eulib.py` (loader + harness),
`s0_reproduce.py`, `s1_check.py`, `s1_load.py`, `s2_analysis.py`, `s3_diag.py`, `tfill_fetch.py`, `s9_report.py`,
`run_all.sh`. Numbers: `results_*.json`, `out_*.txt`. Every table below is written by `s9_report.py` from the JSON.

## One screen

**Can a European-only strong call be flown on? The record still cannot say, because it never happened.** With seven more
winters (European 50 versions, Jan 2016 on: 1,603 gradable mornings, 10.6 winters), the European forecast reached
9 in 10 on a fly-tomorrow morning **once** (26 Feb 2018: prize, park open), and that morning the American forecast stood
at 21 of 21. European-only strong fly calls in ten winters: **0**. So the "no track record" label is still true, and
removing the downgrade would not have added or lost a single trip in ten winters (variant (a) below = the same 8 trips).

What the ten winters do show, all of it indirect:

1. **A European 9 in 10 is rare at the fly-tomorrow moment, not unreliable.** Whatever the timing, the European count
   was at 9 in 10 on 50 of the mornings both forecasts exist (American: 64), but on 46 of them its storm was starting
   that day or the next (LATE; American 52 of 64, with 8 fly-tomorrow mornings against the European's 1).
   When it does say 9 in 10 for a day 3-8 days ahead, the strict prize came on that day or the next 50 times in 70 (71%;
   American 74 of 95, 78%): 17 of 19 separate storms against 21 of 23. As a count it is about as honest as the American.
2. **The one thing close to "European-only" does not look like a strong call.** Timing ignored, the European count was at
   9 in 10 for a day while the American count for the same day was under 9 in 10 on 23 morning-targets: prize on 13 (57%).
   With the American under 6 in 10 for that day: 6 morning-targets on 4 mornings, prize on 2 (one storm). An American
   9 in 10 paid about 3 times in 4 whatever the European said (75-79% in every European band). Small numbers, and these
   are mostly mornings too late to fly on. They point to "treat it as a possible", which is what the message does.
3. **A European "no" on an American strong call does not predict a miss.** On the 8 American strong calls the European
   count for the same day was 28 of 50, 36, 37, 39 of 50, 37, 11 and 45 of 51 (one morning not judged): under 9 in 10
   every time, under 6 in 10 twice, and all 8 were prizes. (On 26 Feb 2018 it was 48 of 50 for the day after.)
4. **"Both agree" is one trip in ten winters** (26 Feb 2018). Asking for both would have thrown away 7 of the 8 strong
   calls, all prizes.
5. **The European count does not sort the POSSIBLE band.** The 8 American possible calls (5 prizes) had the European at
   30, 38, 22, 40, 31, 30, 32 of 50 and 21 of 51 for the same day: never 9 in 10, and the three misses sit in the
   middle (38, 31, 32).
6. **The European forecast alone at 6 in 10** gives 14 trips, 9 prizes on paper, 7 with the park open: weaker than the
   American (15 trips, 12 prizes, 9 open). Six of the 14 came with the American under 6 in 10 or out of time: 4 prizes on
   paper (3 with the park open), 2 "part": about the POSSIBLE grade.
7. **No earlier heads-up from the European forecast**, on average (below).
8. **Why the European count runs low:** on the 15 American call mornings, the European versions that stayed silent
   mostly had the snow and failed the dry-afternoon test (163 of 237; American 42 of 80). The dry test was set on the
   American model. This was looked at, not tuned.

### The four cells (fly-eligible mornings, Jan 2017 - Mar 2026, both forecasts read; 9.6 winters)

| Cell (fly-eligible mornings) | Mornings | Mornings followed by a prize in the stay | Trips (flown whenever not already on site) | Strict prize on paper | Park open on a prize day | Wasted | of them nothing at all | Winters to 2021: prize/trips | 2022 on: prize/trips |
|---|---|---|---|---|---|---|---|---|---|
| Both at 9 in 10 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 1/1 | 0/0 |
| American only at 9 in 10 | 7 | 7 | 7 | 7 | 6 | 0 | 0 | 3/3 | 4/4 |
| European only at 9 in 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/0 | 0/0 |
| Neither at 9 in 10 | 197 | 36 | 105 | 18 | 17 | 87 | 76 | 8/52 | 10/53 |
| ... of which: one or both at 6 to 9 in 10 (the POSSIBLE grade) | 15 | 10 | 14 | 9 | 7 | 5 | 0 | 5/6 | 4/8 |
| ... of which: the better one at 3 to 6 in 10 | 21 | 11 | 17 | 8 | 8 | 9 | 5 | 5/11 | 3/6 |
| ... of which: both under 3 in 10 (a forecast wet spell, no call) | 161 | 15 | 94 | 9 | 9 | 85 | 75 | 5/48 | 4/46 |

208 fly-eligible mornings; not gradable by the truth: 2025-12-19, 2025-12-21, 2025-12-22; mornings on which one forecast could not be judged at all: none. A "trip" here is a stay graded exactly as a stored trip (fly tomorrow, stay through the aimed clear day and
the day after, up to 3 more days), flown only when he is not still on site from the trip before; each row is flown
on its own, so the three sub-rows do not add up to the "neither" row. **Every cell but the last rests on fewer than
10 trips.** The 8 strong trips are the live rule's 8, trip for trip. The bottom row is the base rate: flying before
every forecast wet spell that neither forecast calls gets the prize about 1 time in 10.

## 1. The load

- **WB2 months:** all 38 landed (run 51591542913, commit `2a465c7a` on `claude/wb2-data`; copied to `wb2data/` with
  `git archive`). 1,149 morning runs, none absent, none failed; 2,883 six-hour precipitation leads rebuilt by the fetch,
  6 missing (Jan 2016, Mar 2017); 1,417 temperature leads missing, all in the 13 months of the 2016-2024 store
  (Jan 2016 - Dec 2017, Jan - Mar 2023); 74 leads with fewer than 50 versions.
- **The set:** WB2 for Jan 2016 - Mar 2023 + the stored open-data files after. **There is no overlap to decide:** the
  stored files start in Nov 2023, not Jan 2023 (`ecmwf/2023-11.csv.gz` is the first), and the WB2 months end in
  Mar 2023. The WB2 months are read with the project's own reader (`chase.load_fc` given the folder), so the 0.4-degree
  correction (/0.89) is applied only where the project applies it: stored runs before 29 Feb 2024. Snow scale 0.907
  throughout (`ab.SCALE`).
- **No control version:** WB2 runs have 50 versions, stored runs 51 to May 2026 and 50 after. The project counts the
  versions that are there and needs 8 in 10 of 50 (`arrive.fires`), so nothing has to be done. Dropping the control from
  the stored runs changes no trip (`sens` table).
- **Missing temperatures, the project's way:** `chase.t_at` fills a missing hour from the temperatures 6 hours either
  side; if neither is there the day's snow is not worked out and that target day is not judged for the run. The fetch
  writes temperatures every 12 hours, so as fetched a missing lead can never be filled, and almost every run of the
  2016-2024 store has one (385 of 393). `tfill_fetch.py` (this folder) fetched the 850 hPa temperature 6 hours either
  side of each missing lead with `wb2_fetch.py`'s own reader (2,066 fetched, 519 not in the store either) into
  `tfill/`; `chase.t_at` then does its usual job. That is the main configuration. What is still unjudged stays
  unjudged.
- **Usable share** (a run can be asked about six target days, 3 to 8 days ahead):

| Winter | Days Nov-Mar | Morning runs in the files | as fetched (project reader only): all six target days judged / some / none | with the 6-hour neighbours fetched here (tfill): all six target days judged / some / none | 6-hour neighbours, then what is still missing from 12 h away (sensitivity): all six target days judged / some / none | Versions a run |
|---|---|---|---|---|---|---|
| 2015-16 | 152 | 91 | 1 / 37 / 53 | 68 / 20 / 3 | 78 / 11 / 2 | 50 |
| 2016-17 | 151 | 151 | 4 / 66 / 81 | 111 / 40 / 0 | 127 / 24 / 0 | 50 |
| 2017-18 | 151 | 151 | 92 / 29 / 30 | 139 / 12 / 0 | 145 / 6 / 0 | 50 |
| 2018-19 | 151 | 151 | 151 / 0 / 0 | 151 / 0 / 0 | 151 / 0 / 0 | 50 |
| 2019-20 | 152 | 152 | 152 / 0 / 0 | 152 / 0 / 0 | 152 / 0 / 0 | 50 |
| 2020-21 | 151 | 151 | 151 / 0 / 0 | 151 / 0 / 0 | 151 / 0 / 0 | 50 |
| 2021-22 | 151 | 151 | 151 / 0 / 0 | 151 / 0 / 0 | 151 / 0 / 0 | 50 |
| 2022-23 | 151 | 151 | 62 / 37 / 52 | 131 / 20 / 0 | 142 / 9 / 0 | 50 |
| 2023-24 | 152 | 152 | 0 / 152 / 0 | 0 / 152 / 0 | 0 / 152 / 0 | 51 |
| 2024-25 | 151 | 151 | 0 / 151 / 0 | 0 / 151 / 0 | 0 / 151 / 0 | 51 |
| 2025-26 | 151 | 151 | 0 / 151 / 0 | 0 / 151 / 0 | 0 / 151 / 0 | 51 |
| 2026-27 | 151 | 52 | 0 / 52 / 0 | 0 / 52 / 0 | 0 / 52 / 0 | 50 |
| all |  | 1655 | 764 / 675 / 216 (75.0% of target days judged) | 1054 / 598 / 3 (92.3% of target days judged) | 1097 / 556 / 2 (93.5% of target days judged) |  |

  WB2 runs alone: 71% of target days judged as fetched, 96% with the 6-hour neighbours. The stored runs can never judge
  the 8-day target (see "What looked wrong", 3), which is why every stored winter reads "some".
- **Sanity:** the storms light up.

| Morning | European best count (5 in+ then a dry day, any target 1-8 days ahead) | Middle version: snow on the floor, next 8 reports (in) | Station: new snow that morning (in) |
|---|---|---|---|
| 28 Jan 2019 | 12 of 50 for 2019-02-04 | 3.2 | 0.0 |
| 29 Jan 2019 | 23 of 50 for 2019-02-04 | 6.8 | 0.0 |
| 30 Jan 2019 | 39 of 50 for 2019-02-05 | 12.2 | 0.0 |
| 31 Jan 2019 | 50 of 50 for 2019-02-05 | 15.8 | 0.0 |
| 1 Feb 2019 | 50 of 50 for 2019-02-06 | 19.9 | 0.0 |
| 2 Feb 2019 | 50 of 50 for 2019-02-06 | 24.0 | 0.0 |
| 3 Feb 2019 | 50 of 50 for 2019-02-06 | 22.7 | 2.5 |
| 4 Feb 2019 | 50 of 50 for 2019-02-05 | 15.6 | 2.5 |
| 5 Feb 2019 | 25 of 50 for 2019-02-11 | 6.5 | 20.0 |
| 6 Feb 2019 | 42 of 50 for 2019-02-11 | 11.7 | 3.0 |
| 7 Feb 2019 | 45 of 50 for 2019-02-11 | 17.5 | 0.0 |
| 8 Feb 2019 | 48 of 50 for 2019-02-11 | 27.3 | 0.0 |
| 9 Feb 2019 | 50 of 50 for 2019-02-10 | 17.7 | 7.0 |
| 10 Feb 2019 | 20 of 50 for 2019-02-17 | 9.4 | 14.0 |
| 11 Feb 2019 | 10 of 50 for 2019-02-17 | 4.9 | 1.5 |
| 12 Feb 2019 | 35 of 50 for 2019-02-17 | 11.6 | 0.0 |
| 18 Jan 2021 | 15 of 50 for 2021-01-26 | 6.2 | 0.0 |
| 19 Jan 2021 | 12 of 50 for 2021-01-27 | 6.2 | 0.0 |
| 20 Jan 2021 | 17 of 50 for 2021-01-28 | 9.3 | 0.0 |
| 21 Jan 2021 | 21 of 50 for 2021-01-29 | 10.4 | 0.0 |
| 22 Jan 2021 | 34 of 50 for 2021-01-29 | 18.5 | 0.0 |
| 23 Jan 2021 | 33 of 50 for 2021-01-29 | 22.4 | 0.0 |
| 24 Jan 2021 | 23 of 50 for 2021-01-30 | 31.5 | 0.0 |
| 25 Jan 2021 | 40 of 50 for 2021-02-02 | 33.0 | 1.0 |
| 26 Jan 2021 | 45 of 50 for 2021-01-30 | 27.8 | 0.0 |
| 27 Jan 2021 | 50 of 50 for 2021-01-29 | 19.1 | 5.0 |
| 28 Jan 2021 | 46 of 50 for 2021-01-29 | 12.5 | 5.0 |
| 29 Jan 2021 | 18 of 50 for 2021-02-03 | 5.0 | 8.5 |
| 30 Jan 2021 | 2 of 50 for 2021-02-03 | 1.7 | 0.0 |
| 31 Jan 2021 | 0 of 50 for 2021-02-01 | 0.8 | 0.0 |

- **The snow scale, for information only (not used):** the project's fit (`chase.fit_scale`) on the longer record.
  0.907 sits inside it; the refit to 0.791 on the three stored winters was those winters' noise.

| Days used for the fit (chase.fit_scale) | Scale | Storm days observed | Days |
|---|---|---|---|
| WB2 months only (2016 - Mar 2023) | 0.898 | 95 | 1147 |
| stored open data only (Nov 2023 on) | 0.791 | 18 | 448 |
| all | 0.837 | 113 | 1595 |
| WB2 complete store only (2018-2022) | 1.012 | 59 | 754 |
| all but winter 2016 | 0.857 | 109 | 1504 |
| all but winter 2017 | 0.881 | 101 | 1444 |
| all but winter 2018 | 0.837 | 105 | 1444 |
| all but winter 2019 | 0.789 | 95 | 1446 |
| all but winter 2020 | 0.81 | 103 | 1443 |
| all but winter 2021 | 0.81 | 103 | 1444 |
| all but winter 2022 | 0.857 | 105 | 1444 |
| all but winter 2023 | 0.878 | 88 | 1444 |
| all but winter 2024 | 0.837 | 103 | 1446 |
| all but winter 2025 | 0.898 | 110 | 1444 |
| all but winter 2026 | 0.837 | 108 | 1447 |
| all but winter 2027 | 0.837 | 113 | 1595 |

## 2. Reproduction (before any new winter)

`s0_reproduce.py`, `s1_check.py` (`out_s0_reproduce.txt`, `out_s1_check.txt`):

- `results/exam_ecmwf_all.json` and `exam_ecmwf_all_lowscale.json` reproduce row for row (168 of 168) **only with the
  truth as it was when they were written**. With today's `chase.py` (the 2-14 Jan 2024 valley rows left out since commit
  `bb6961c1`) the same command gives scale 0.791 instead of 0.907, 8 prize episodes instead of 9, and no row matches.
  The stored files are stale, not wrong at the time. The check restores the old rows in memory only.
- **What scale the European precipitation gets and why:** (1) runs before 29 Feb 2024 are divided by 0.89 (the 0.4-degree
  grid point gave 0.89 of the 0.25-degree point's water in 5 wet runs); (2) the snow of every version is multiplied by
  0.907, the wet-bias scale fitted on the stored winters so that the middle version calls 3 in+ two days ahead as often
  as the station had it. `lowscale` is the same exam with the scale forced to 0.857 (`SCALE_ecmwf=0.857`). No reason for
  0.857 is recorded anywhere in the repo, and no fit tried here on the stored files gives it (all days 0.907 old truth /
  0.791 today; without the grid correction 0.907 / 0.844; one winter left out 0.70, 0.91, 1.72).
- The travel rule on the stored European set: 2 trips, 2 prizes at 6 in 10 (27 Feb 2024, 13 Feb 2026), none at 9 in 10,
  as `docs/tests/yose_storm_arrive_2026-12-23.md` says. This folder's loader with the stored part alone builds the same
  object as `arrive.load('ecmwf')`, value for value, and the two-forecast simulator fed one forecast gives the stored
  trips: American strong 8 / 8, American 6 in 10 15 / 12, European 2 / 2.

## 3. The European rule alone, 2016-2026

Same travel logic (`arrive.simulate`, policy `last`; `arrive.stay`), target 3-8 days ahead, 5 in. "American level" is
what the live watcher's fly reading would print for the American forecast on that same target day.

**At 9 in 10:**

**1 trips, 1 strict prizes on paper, 1 with the park open, 0 wasted (0 nothing), 1 in before the snow, 6 days on site (under 10 trips); winters to 2021: 1/1, 2022 on: 0/0.**

| Decided | European count (aimed clear day) | Fly | On site | Days | Outcome | Strict prize days | Park open on a prize day | American count, same day | American level, same day | American best count that morning |
|---|---|---|---|---|---|---|---|---|---|---|
| 26 Feb 2018 | 48 of 50 for 4 Mar | 27 Feb | 28 Feb to 5 Mar | 6 | prize | 4 Mar | yes | 21 of 21 | FLY TOMORROW | 21 of 21 for 5 days ahead, FLY TOMORROW |

**At 6 in 10:**

**14 trips, 9 strict prizes on paper, 7 with the park open, 5 wasted (0 nothing), 14 in before the snow, 96 days on site; winters to 2021: 5/6, 2022 on: 4/8.** Mornings the rule fired but the truth cannot grade: 2025-12-22.

| Decided | European count (aimed clear day) | Fly | On site | Days | Outcome | Strict prize days | Park open on a prize day | American count, same day | American level, same day | American best count that morning |
|---|---|---|---|---|---|---|---|---|---|---|
| 26 Feb 2018 | 48 of 50 for 4 Mar | 27 Feb | 28 Feb to 5 Mar | 6 | prize | 4 Mar | yes | 21 of 21 | FLY TOMORROW | 21 of 21 for 5 days ahead, FLY TOMORROW |
| 11 Mar 2018 | 30 of 50 for 17 Mar | 12 Mar | 13 Mar to 18 Mar | 6 | prize | 17 Mar | yes | 13 of 21 | POSSIBLE | 13 of 21 for 6 days ahead, POSSIBLE |
| 30 Jan 2019 | 39 of 50 for 11 Feb (+later call) | 31 Jan | 1 Feb to 12 Feb | 12 | prize | 6 Feb, 11 Feb | yes | 4 of 21 | none | 10 of 21 for 4 days ahead, none |
| 24 Nov 2019 | 41 of 50 for 29 Nov | 25 Nov | 26 Nov to 3 Dec | 8 | snow, no view | - | - | 17 of 21 | POSSIBLE | 17 of 21 for 4 days ahead, POSSIBLE |
| 10 Jan 2020 | 38 of 50 for 17 Jan | 11 Jan | 12 Jan to 18 Jan | 7 | prize | 17 Jan | yes | 4 of 21 | none | 11 of 21 for 8 days ahead, HEADS-UP |
| 22 Jan 2021 | 34 of 50 for 29 Jan | 23 Jan | 24 Jan to 30 Jan | 7 | prize | 30 Jan | NO | 18 of 31 | UNDER THE BAR | 19 of 31 for 8 days ahead, POSSIBLE |
| 10 Dec 2021 | 39 of 50 for 15 Dec | 11 Dec | 12 Dec to 16 Dec | 5 | prize | 15 Dec | yes | 30 of 31 | FLY TOMORROW | 30 of 31 for 5 days ahead, FLY TOMORROW |
| 4 Nov 2022 | 42 of 50 for 9 Nov | 5 Nov | 6 Nov to 10 Nov | 5 | prize | 9 Nov | yes | 17 of 31 | UNDER THE BAR | 17 of 31 for 5 days ahead, UNDER THE BAR |
| 29 Nov 2022 | 37 of 50 for 2 Dec | 30 Nov | 1 Dec to 6 Dec | 6 | part (1 in+ and clear, under 3 in) | - | - | 9 of 31 | none | 9 of 31 for 3 days ahead, none |
| 2 Feb 2023 | 36 of 50 for 5 Feb | 3 Feb | 4 Feb to 9 Feb | 6 | part (1 in+ and clear, under 3 in) | - | - | 1 of 31 | none | 1 of 31 for 3 days ahead, none |
| 19 Feb 2023 | 31 of 50 for 25 Feb | 20 Feb | 21 Feb to 1 Mar | 9 | snow, no view | - | - | 23 of 31 | POSSIBLE | 23 of 31 for 6 days ahead, POSSIBLE |
| 26 Mar 2023 | 32 of 50 for 30 Mar | 27 Mar | 28 Mar to 3 Apr | 7 | part (1 in+ and clear, under 3 in) | - | - | 20 of 31 | POSSIBLE | 20 of 31 for 4 days ahead, POSSIBLE |
| 27 Feb 2024 | 45 of 51 for 4 Mar | 28 Feb | 29 Feb to 5 Mar | 6 | prize | 4 Mar | yes | 28 of 31 | FLY TOMORROW | 28 of 31 for 5 days ahead, FLY TOMORROW |
| 13 Feb 2026 | 45 of 51 for 19 Feb | 14 Feb | 15 Feb to 20 Feb | 6 | prize | 20 Feb | NO | 29 of 31 | FLY TOMORROW | 29 of 31 for 6 days ahead, FLY TOMORROW |

Jan - Mar 2016 (no American forecast stored) gave no European trip at either level, so the lists for "all European
mornings" and "mornings both forecasts exist" are the same.

For comparison, the American trips with the European reading of the same morning.

Strong (9 in 10): **8 trips, 8 prizes on paper, 7 with the park open.**

| Decided | American count (aimed clear day) | Fly | On site | Outcome | Park open on a prize day | European count, same day | European level, same day | European best count that morning |
|---|---|---|---|---|---|---|---|---|
| 16 Jan 2017 | 19 of 21 for 24 Jan | 17 Jan | 18 Jan to 25 Jan | prize | yes | not judged | not judged | 12 of 50 for 4 days ahead, none |
| 2 Mar 2017 | 21 of 21 for 6 Mar | 3 Mar | 4 Mar to 7 Mar | prize | yes | 28 of 50 | UNDER THE BAR | 28 of 50 for 4 days ahead, UNDER THE BAR |
| 26 Feb 2018 | 21 of 21 for 3 Mar | 27 Feb | 28 Feb to 4 Mar | prize | yes | 36 of 50 | POSSIBLE | 48 of 50 for 6 days ahead, FLY TOMORROW |
| 13 Jan 2020 | 19 of 21 for 16 Jan | 14 Jan | 15 Jan to 17 Jan | prize | yes | 37 of 50 | HEADS-UP | 37 of 50 for 3 days ahead, HEADS-UP |
| 10 Dec 2021 | 30 of 31 for 15 Dec | 11 Dec | 12 Dec to 16 Dec | prize | yes | 39 of 50 | POSSIBLE | 39 of 50 for 5 days ahead, POSSIBLE |
| 27 Feb 2024 | 28 of 31 for 3 Mar | 28 Feb | 29 Feb to 4 Mar | prize | yes | 37 of 51 | POSSIBLE | 45 of 51 for 6 days ahead, POSSIBLE |
| 10 Mar 2025 | 29 of 31 for 14 Mar | 11 Mar | 12 Mar to 15 Mar | prize | yes | 11 of 51 | none | 11 of 51 for 4 days ahead, none |
| 13 Feb 2026 | 29 of 31 for 19 Feb | 14 Feb | 15 Feb to 20 Feb | prize | NO | 45 of 51 | POSSIBLE | 45 of 51 for 6 days ahead, POSSIBLE |

Strong + possible (6 in 10): **15 trips, 12 prizes on paper, 9 with the park open.**

| Decided | American count (aimed clear day) | Fly | On site | Outcome | Park open on a prize day | European count, same day | European level, same day | European best count that morning |
|---|---|---|---|---|---|---|---|---|
| 16 Jan 2017 | 19 of 21 for 24 Jan | 17 Jan | 18 Jan to 25 Jan | prize | yes | not judged | not judged | 12 of 50 for 4 days ahead, none |
| 2 Mar 2017 | 21 of 21 for 6 Mar | 3 Mar | 4 Mar to 7 Mar | prize | yes | 28 of 50 | UNDER THE BAR | 28 of 50 for 4 days ahead, UNDER THE BAR |
| 26 Feb 2018 | 21 of 21 for 3 Mar | 27 Feb | 28 Feb to 4 Mar | prize | yes | 36 of 50 | POSSIBLE | 48 of 50 for 6 days ahead, FLY TOMORROW |
| 11 Mar 2018 | 13 of 21 for 17 Mar | 12 Mar | 13 Mar to 18 Mar | prize | yes | 30 of 50 | POSSIBLE | 30 of 50 for 6 days ahead, POSSIBLE |
| 24 Nov 2019 | 17 of 21 for 28 Nov | 25 Nov | 26 Nov to 2 Dec | snow, no view | - | 38 of 50 | POSSIBLE | 41 of 50 for 5 days ahead, POSSIBLE |
| 13 Jan 2020 | 19 of 21 for 16 Jan | 14 Jan | 15 Jan to 17 Jan | prize | yes | 37 of 50 | HEADS-UP | 37 of 50 for 3 days ahead, HEADS-UP |
| 22 Jan 2021 | 19 of 31 for 30 Jan | 23 Jan | 24 Jan to 31 Jan | prize | NO | 22 of 50 | none | 34 of 50 for 7 days ahead, POSSIBLE |
| 10 Dec 2021 | 30 of 31 for 15 Dec | 11 Dec | 12 Dec to 16 Dec | prize | yes | 39 of 50 | POSSIBLE | 39 of 50 for 5 days ahead, POSSIBLE |
| 6 Dec 2022 | 21 of 31 for 12 Dec | 7 Dec | 8 Dec to 13 Dec | prize | yes | 40 of 50 | HEADS-UP | 40 of 50 for 6 days ahead, HEADS-UP |
| 19 Feb 2023 | 23 of 31 for 25 Feb | 20 Feb | 21 Feb to 1 Mar | snow, no view | - | 31 of 50 | POSSIBLE | 31 of 50 for 6 days ahead, POSSIBLE |
| 2 Mar 2023 | 19 of 31 for 6 Mar | 3 Mar | 4 Mar to 7 Mar | prize | NO | 30 of 50 | LATE | 30 of 50 for 4 days ahead, LATE |
| 26 Mar 2023 | 20 of 31 for 30 Mar | 27 Mar | 28 Mar to 3 Apr | part (1 in+ and clear, under 3 in) | - | 32 of 50 | POSSIBLE | 32 of 50 for 4 days ahead, POSSIBLE |
| 27 Feb 2024 | 28 of 31 for 3 Mar | 28 Feb | 29 Feb to 4 Mar | prize | yes | 37 of 51 | POSSIBLE | 45 of 51 for 6 days ahead, POSSIBLE |
| 9 Mar 2025 | 26 of 31 for 14 Mar | 10 Mar | 11 Mar to 15 Mar | prize | yes | 21 of 51 | none | 21 of 51 for 5 days ahead, none |
| 13 Feb 2026 | 29 of 31 for 19 Feb | 14 Feb | 15 Feb to 20 Feb | prize | NO | 45 of 51 | POSSIBLE | 45 of 51 for 6 days ahead, POSSIBLE |

## 4. The four cells, morning by morning

A fly-eligible morning = a forecast has tomorrow dry, its storm starting the day after, and a target clear day 3-8 days
ahead (each forecast on its own timing; 208 such mornings where either forecast says so). A forecast is "at 9 in 10"
when its best such target is. The trip is graded on the target of the forecast that calls (the American one when both).

Both at 9 in 10:

| Morning | Aimed clear day | Target taken from | American count, that day | American level | European count, that day | European level | On site | Outcome | Strict prize days | Park open |
|---|---|---|---|---|---|---|---|---|---|---|
| 26 Feb 2018 | 3 Mar | American | 21 of 21 | FLY TOMORROW | 36 of 50 | POSSIBLE | 28 Feb to 4 Mar | prize | 4 Mar | yes |

American only at 9 in 10:

| Morning | Aimed clear day | Target taken from | American count, that day | American level | European count, that day | European level | On site | Outcome | Strict prize days | Park open |
|---|---|---|---|---|---|---|---|---|---|---|
| 16 Jan 2017 | 24 Jan | American | 19 of 21 | FLY TOMORROW | - | not judged | 18 Jan to 25 Jan | prize | 24 Jan | yes |
| 2 Mar 2017 | 6 Mar | American | 21 of 21 | FLY TOMORROW | 28 of 50 | UNDER THE BAR | 4 Mar to 7 Mar | prize | 7 Mar | yes |
| 13 Jan 2020 | 16 Jan | American | 19 of 21 | FLY TOMORROW | 37 of 50 | HEADS-UP | 15 Jan to 17 Jan | prize | 17 Jan | yes |
| 10 Dec 2021 | 15 Dec | American | 30 of 31 | FLY TOMORROW | 39 of 50 | POSSIBLE | 12 Dec to 16 Dec | prize | 15 Dec | yes |
| 27 Feb 2024 | 3 Mar | American | 28 of 31 | FLY TOMORROW | 37 of 51 | POSSIBLE | 29 Feb to 4 Mar | prize | 4 Mar | yes |
| 10 Mar 2025 | 14 Mar | American | 29 of 31 | FLY TOMORROW | 11 of 51 | none | 12 Mar to 15 Mar | prize | 15 Mar | yes |
| 13 Feb 2026 | 19 Feb | American | 29 of 31 | FLY TOMORROW | 45 of 51 | POSSIBLE | 15 Feb to 20 Feb | prize | 20 Feb | NO |

European only at 9 in 10: none.

- European at 9 in 10 with the American forecast at POSSIBLE for the same day (6 to 9 in 10, its own timing working; the live message treats this as close to the tested case and does NOT downgrade it): 0 mornings, 0 strict prizes on paper, 0 with the park open.
- European at 9 in 10 with the American forecast under 6 in 10 for that day, or its timing not working (the case the live message downgrades to "possible storm, not a fly call"): 0 mornings, 0 strict prizes on paper, 0 with the park open.

Neither at 9 in 10 but one or both at 6 to 9 in 10 (the POSSIBLE grade), 15 mornings:

| Morning | Aimed clear day | Target taken from | American count, that day | American level | European count, that day | European level | On site | Outcome | Strict prize days | Park open |
|---|---|---|---|---|---|---|---|---|---|---|
| 11 Mar 2018 | 17 Mar | American | 13 of 21 | POSSIBLE | 30 of 50 | POSSIBLE | 13 Mar to 18 Mar | prize | 17 Mar | yes |
| 30 Jan 2019 | 5 Feb | European | 4 of 21 | none | 39 of 50 | POSSIBLE | 1 Feb to 6 Feb | prize | 6 Feb | yes |
| 6 Feb 2019 | 11 Feb | European | 12 of 21 | UNDER THE BAR | 42 of 50 | POSSIBLE | 8 Feb to 12 Feb | prize | 11 Feb | yes |
| 24 Nov 2019 | 29 Nov | European | 17 of 21 | POSSIBLE | 41 of 50 | POSSIBLE | 26 Nov to 3 Dec | snow, no view | - | - |
| 10 Jan 2020 | 17 Jan | European | 4 of 21 | none | 38 of 50 | POSSIBLE | 12 Jan to 18 Jan | prize | 17 Jan | yes |
| 14 Jan 2020 | 17 Jan | European | 15 of 21 | POSSIBLE | 43 of 50 | POSSIBLE | 16 Jan to 18 Jan | prize | 17 Jan | yes |
| 22 Jan 2021 | 29 Jan | European | 18 of 31 | UNDER THE BAR | 34 of 50 | POSSIBLE | 24 Jan to 30 Jan | prize | 30 Jan | NO |
| 4 Nov 2022 | 9 Nov | European | 17 of 31 | UNDER THE BAR | 42 of 50 | POSSIBLE | 6 Nov to 10 Nov | prize | 9 Nov | yes |
| 29 Nov 2022 | 2 Dec | European | 9 of 31 | none | 37 of 50 | POSSIBLE | 1 Dec to 6 Dec | part (1 in+ and clear, under 3 in) | - | - |
| 6 Dec 2022 | 12 Dec | American | 21 of 31 | POSSIBLE | 40 of 50 | HEADS-UP | 8 Dec to 13 Dec | prize | 12 Dec | yes |
| 2 Feb 2023 | 5 Feb | European | 1 of 31 | none | 36 of 50 | POSSIBLE | 4 Feb to 9 Feb | part (1 in+ and clear, under 3 in) | - | - |
| 19 Feb 2023 | 25 Feb | American | 23 of 31 | POSSIBLE | 31 of 50 | POSSIBLE | 21 Feb to 1 Mar | snow, no view | - | - |
| 2 Mar 2023 | 6 Mar | American | 19 of 31 | POSSIBLE | 30 of 50 | LATE | 4 Mar to 7 Mar | prize | 7 Mar | NO |
| 26 Mar 2023 | 30 Mar | American | 20 of 31 | POSSIBLE | 32 of 50 | POSSIBLE | 28 Mar to 3 Apr | part (1 in+ and clear, under 3 in) | - | - |
| 9 Mar 2025 | 14 Mar | American | 26 of 31 | POSSIBLE | 21 of 51 | none | 11 Mar to 15 Mar | prize | 15 Mar | yes |

**The American strong mornings by the European count** (does a European "no" predict a miss?):

European count read on the same target day:

| European count | Mornings | Strict prize on paper | Park open | Mornings (American count / European count: outcome) |
|---|---|---|---|---|
| 6 to 9 in 10 | 5 | 5 | 4 | 26 Feb 2018 (21 of 21 / 36 of 50: prize); 13 Jan 2020 (19 of 21 / 37 of 50: prize); 10 Dec 2021 (30 of 31 / 39 of 50: prize); 27 Feb 2024 (28 of 31 / 37 of 51: prize); 13 Feb 2026 (29 of 31 / 45 of 51: prize) |
| 3 to 6 in 10 | 1 | 1 | 1 | 2 Mar 2017 (21 of 21 / 28 of 50: prize) |
| under 3 in 10 | 1 | 1 | 1 | 10 Mar 2025 (29 of 31 / 11 of 51: prize) |
| not judged | 1 | 1 | 1 | 16 Jan 2017 (19 of 21 / -: prize) |

European count read on a target within a day of it:

| European count | Mornings | Strict prize on paper | Park open | Mornings (American count / European count: outcome) |
|---|---|---|---|---|
| 9 in 10+ | 1 | 1 | 1 | 26 Feb 2018 (21 of 21 / 48 of 50: prize) |
| 6 to 9 in 10 | 4 | 4 | 3 | 13 Jan 2020 (19 of 21 / 37 of 50: prize); 10 Dec 2021 (30 of 31 / 39 of 50: prize); 27 Feb 2024 (28 of 31 / 45 of 51: prize); 13 Feb 2026 (29 of 31 / 45 of 51: prize) |
| 3 to 6 in 10 | 1 | 1 | 1 | 2 Mar 2017 (21 of 21 / 28 of 50: prize) |
| under 3 in 10 | 1 | 1 | 1 | 10 Mar 2025 (29 of 31 / 11 of 51: prize) |
| not judged | 1 | 1 | 1 | 16 Jan 2017 (19 of 21 / -: prize) |

European count read on its best count for any target 3-8 days ahead:

| European count | Mornings | Strict prize on paper | Park open | Mornings (American count / European count: outcome) |
|---|---|---|---|---|
| 9 in 10+ | 1 | 1 | 1 | 26 Feb 2018 (21 of 21 / 48 of 50: prize) |
| 6 to 9 in 10 | 4 | 4 | 3 | 13 Jan 2020 (19 of 21 / 37 of 50: prize); 10 Dec 2021 (30 of 31 / 39 of 50: prize); 27 Feb 2024 (28 of 31 / 45 of 51: prize); 13 Feb 2026 (29 of 31 / 45 of 51: prize) |
| 3 to 6 in 10 | 1 | 1 | 1 | 2 Mar 2017 (21 of 21 / 28 of 50: prize) |
| under 3 in 10 | 2 | 2 | 2 | 16 Jan 2017 (19 of 21 / 12 of 50: prize); 10 Mar 2025 (29 of 31 / 11 of 51: prize) |

**The American possible mornings by the European count:**

European count read on the same target day:

| European count | Mornings | Strict prize on paper | Park open | Mornings (American count / European count: outcome) |
|---|---|---|---|---|
| 6 to 9 in 10 | 7 | 4 | 3 | 11 Mar 2018 (13 of 21 / 30 of 50: prize); 24 Nov 2019 (17 of 21 / 38 of 50: snow, no view); 14 Jan 2020 (15 of 21 / 43 of 50: prize); 6 Dec 2022 (21 of 31 / 40 of 50: prize); 19 Feb 2023 (23 of 31 / 31 of 50: snow, no view); 2 Mar 2023 (19 of 31 / 30 of 50: prize); 26 Mar 2023 (20 of 31 / 32 of 50: part) |
| 3 to 6 in 10 | 2 | 2 | 1 | 22 Jan 2021 (19 of 31 / 22 of 50: prize); 9 Mar 2025 (26 of 31 / 21 of 51: prize) |

European count read on a target within a day of it:

| European count | Mornings | Strict prize on paper | Park open | Mornings (American count / European count: outcome) |
|---|---|---|---|---|
| 6 to 9 in 10 | 8 | 5 | 3 | 11 Mar 2018 (13 of 21 / 30 of 50: prize); 24 Nov 2019 (17 of 21 / 41 of 50: snow, no view); 14 Jan 2020 (15 of 21 / 43 of 50: prize); 22 Jan 2021 (19 of 31 / 34 of 50: prize); 6 Dec 2022 (21 of 31 / 40 of 50: prize); 19 Feb 2023 (23 of 31 / 31 of 50: snow, no view); 2 Mar 2023 (19 of 31 / 30 of 50: prize); 26 Mar 2023 (20 of 31 / 32 of 50: part) |
| 3 to 6 in 10 | 1 | 1 | 1 | 9 Mar 2025 (26 of 31 / 21 of 51: prize) |

European count read on its best count for any target 3-8 days ahead:

| European count | Mornings | Strict prize on paper | Park open | Mornings (American count / European count: outcome) |
|---|---|---|---|---|
| 6 to 9 in 10 | 8 | 5 | 3 | 11 Mar 2018 (13 of 21 / 30 of 50: prize); 24 Nov 2019 (17 of 21 / 41 of 50: snow, no view); 14 Jan 2020 (15 of 21 / 43 of 50: prize); 22 Jan 2021 (19 of 31 / 34 of 50: prize); 6 Dec 2022 (21 of 31 / 40 of 50: prize); 19 Feb 2023 (23 of 31 / 31 of 50: snow, no view); 2 Mar 2023 (19 of 31 / 30 of 50: prize); 26 Mar 2023 (20 of 31 / 32 of 50: part) |
| 3 to 6 in 10 | 1 | 1 | 1 | 9 Mar 2025 (26 of 31 / 21 of 51: prize) |

**The European possible mornings (6 to 9 in 10, own timing) by the American count:**

American count read on the same target day:

| American count | Mornings | Strict prize on paper | Park open | Mornings (European count / American count: outcome) |
|---|---|---|---|---|
| 9 in 10+ | 3 | 3 | 2 | 10 Dec 2021 (39 of 50 / 30 of 31: prize); 27 Feb 2024 (45 of 51 / 28 of 31: prize); 13 Feb 2026 (45 of 51 / 29 of 31: prize) |
| 6 to 9 in 10 | 5 | 2 | 2 | 11 Mar 2018 (30 of 50 / 13 of 21: prize); 24 Nov 2019 (41 of 50 / 17 of 21: snow, no view); 14 Jan 2020 (43 of 50 / 15 of 21: prize); 19 Feb 2023 (31 of 50 / 23 of 31: snow, no view); 26 Mar 2023 (32 of 50 / 20 of 31: part) |
| 3 to 6 in 10 | 3 | 3 | 2 | 6 Feb 2019 (42 of 50 / 12 of 21: prize); 22 Jan 2021 (34 of 50 / 18 of 31: prize); 4 Nov 2022 (42 of 50 / 17 of 31: prize) |
| under 3 in 10 | 4 | 2 | 2 | 30 Jan 2019 (39 of 50 / 4 of 21: prize); 10 Jan 2020 (38 of 50 / 4 of 21: prize); 29 Nov 2022 (37 of 50 / 9 of 31: part); 2 Feb 2023 (36 of 50 / 1 of 31: part) |

American count read on a target within a day of it:

| American count | Mornings | Strict prize on paper | Park open | Mornings (European count / American count: outcome) |
|---|---|---|---|---|
| 9 in 10+ | 3 | 3 | 2 | 10 Dec 2021 (39 of 50 / 30 of 31: prize); 27 Feb 2024 (45 of 51 / 28 of 31: prize); 13 Feb 2026 (45 of 51 / 29 of 31: prize) |
| 6 to 9 in 10 | 6 | 3 | 2 | 11 Mar 2018 (30 of 50 / 13 of 21: prize); 24 Nov 2019 (41 of 50 / 17 of 21: snow, no view); 14 Jan 2020 (43 of 50 / 15 of 21: prize); 22 Jan 2021 (34 of 50 / 19 of 31: prize); 19 Feb 2023 (31 of 50 / 23 of 31: snow, no view); 26 Mar 2023 (32 of 50 / 20 of 31: part) |
| 3 to 6 in 10 | 4 | 4 | 4 | 30 Jan 2019 (39 of 50 / 10 of 21: prize); 6 Feb 2019 (42 of 50 / 12 of 21: prize); 10 Jan 2020 (38 of 50 / 11 of 21: prize); 4 Nov 2022 (42 of 50 / 17 of 31: prize) |
| under 3 in 10 | 2 | 0 | 0 | 29 Nov 2022 (37 of 50 / 9 of 31: part); 2 Feb 2023 (36 of 50 / 1 of 31: part) |

American count read on its best count for any target 3-8 days ahead:

| American count | Mornings | Strict prize on paper | Park open | Mornings (European count / American count: outcome) |
|---|---|---|---|---|
| 9 in 10+ | 3 | 3 | 2 | 10 Dec 2021 (39 of 50 / 30 of 31: prize); 27 Feb 2024 (45 of 51 / 28 of 31: prize); 13 Feb 2026 (45 of 51 / 29 of 31: prize) |
| 6 to 9 in 10 | 6 | 3 | 2 | 11 Mar 2018 (30 of 50 / 13 of 21: prize); 24 Nov 2019 (41 of 50 / 17 of 21: snow, no view); 14 Jan 2020 (43 of 50 / 15 of 21: prize); 22 Jan 2021 (34 of 50 / 19 of 31: prize); 19 Feb 2023 (31 of 50 / 23 of 31: snow, no view); 26 Mar 2023 (32 of 50 / 20 of 31: part) |
| 3 to 6 in 10 | 4 | 4 | 4 | 30 Jan 2019 (39 of 50 / 10 of 21: prize); 6 Feb 2019 (42 of 50 / 12 of 21: prize); 10 Jan 2020 (38 of 50 / 11 of 21: prize); 4 Nov 2022 (42 of 50 / 17 of 31: prize) |
| under 3 in 10 | 2 | 0 | 0 | 29 Nov 2022 (37 of 50 / 9 of 31: part); 2 Feb 2023 (36 of 50 / 1 of 31: part) |

**The two counts for the same day, every morning-target both can judge (3-8 days ahead, timing ignored):** strict prize
on the target day or the day after, of morning-targets. Morning-targets of one storm are not independent (the top-left
cell is 17 storms).

| American count for the day (rows) / European count for the same day (columns) | European 9 in 10+ | European 6 to 9 in 10 | European 3 to 6 in 10 | European under 3 in 10 |
|---|---|---|---|---|
| 9 in 10+ | 37 of 47 (79%) | 25 of 32 (78%) | 9 of 12 (75%) | 3 of 4 (75%) |
| 6 to 9 in 10 | 11 of 17 (65%) | 28 of 53 (53%) | 16 of 37 (43%) | 6 of 9 (67%) |
| 3 to 6 in 10 | 2 of 4 (50%) | 21 of 47 (45%) | 23 of 82 (28%) | 16 of 103 (16%) |
| under 3 in 10 | 0 of 2 (0%) | 6 of 20 (30%) | 46 of 159 (29%) | 159 of 7430 (2%) |

- European count at 9 in 10 for a day (70 morning-targets): the American share for the same day was 94% in the middle case, 65% at the low tenth, 23% at the lowest.
- American count at 9 in 10 for a day (95 morning-targets): the European share for the same day was 88% in the middle case, 54% at the low tenth, 18% at the lowest.
- European at 9 in 10 with the American under 6 in 10 for the same day: 6 morning-targets on 4 mornings, strict prize on 2: 12 Dec 2021 for 16 Dec (American 23%, European 94%: part); 12 Dec 2021 for 17 Dec (American 23%, European 96%: part); 31 Jan 2019 for 6 Feb (American 38%, European 94%: prize); 1 Mar 2018 for 5 Mar (American 57%, European 90%: part); 31 Jan 2019 for 5 Feb (American 57%, European 100%: prize); 18 Feb 2026 for 21 Feb (American 58%, European 96%: part).
- American at 9 in 10 with the European under 6 in 10 for the same day: 16 morning-targets on 11 mornings, strict prize on 12.

Mornings on which a forecast's best count for a target 3-8 days ahead was at 9 in 10, whatever the timing: 72 (American only 22, both 42, European only 8).
The level the American forecast would print on its 64 such mornings: LATE 52, FLY TOMORROW 8, HEADS-UP 4. The European on its 50: LATE 46, HEADS-UP 3, FLY TOMORROW 1.

The 8 mornings the European best count was at 9 in 10 and the American best count was not:

| Morning | European count | European level | Its storm start, days from that morning | American count, same day | American best count | Aimed clear day | Strict prize on that day or the next |
|---|---|---|---|---|---|---|---|
| 31 Jan 2019 | 50 of 50 | LATE | 1 | 12 of 21 | 12 of 21 | 5 Feb | prize |
| 7 Feb 2019 | 45 of 50 | LATE | 1 | 18 of 21 | 18 of 21 | 11 Feb | prize |
| 13 Feb 2019 | 45 of 50 | LATE | 0 | 18 of 21 | 18 of 21 | 17 Feb | prize |
| 14 Feb 2019 | 50 of 50 | LATE | 0 | 16 of 21 | 18 of 21 | 18 Feb | prize |
| 5 Nov 2022 | 47 of 50 | LATE | 1 | 21 of 31 | 21 of 31 | 9 Nov | prize |
| 25 Feb 2024 | 49 of 51 | HEADS-UP | 4 | 21 of 31 | 25 of 31 | 3 Mar | prize |
| 29 Feb 2024 | 50 of 51 | LATE | 0 | 25 of 31 | 25 of 31 | 4 Mar | prize |
| 18 Feb 2026 | 49 of 51 | LATE | 0 | 18 of 31 | 18 of 31 | 21 Feb | part |

## 5. Variants

All on the mornings both forecasts exist (Jan 2017 - Mar 2026), same travel logic, 5 in, target 3-8 days ahead.
"New trips" = trips whose time on site overlaps no trip of the live American strong rule. Halves: winters to 2021 /
2022 on. Every variant that was run is in the table, including the ones that did nothing.

| Variant | Trips | Prize on paper | Park open | Wasted (nothing) | In first | Days on site | Days a trip | New trips vs the live American strong rule | Live strong trips lost | Winters to 2021: prize/trips | 2022 on: prize/trips | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| live: American at 9 in 10 (the tested strong call) | 8 | 8 | 7 | 0 (0) | 8 | 40 | 5.0 | 0 (0 prizes) | 0 | 4/4 | 4/4 | under 10 trips |
| American at 6 in 10 (strong + possible) | 15 | 12 | 9 | 3 (0) | 15 | 88 | 5.9 | 7 (4 prizes) | 0 | 6/7 | 6/8 |  |
| European at 9 in 10 alone | 1 | 1 | 1 | 0 (0) | 1 | 6 | 6.0 | 0 (0 prizes) | 7 | 1/1 | 0/0 | under 10 trips |
| European at 6 in 10 alone | 14 | 9 | 7 | 5 (0) | 14 | 96 | 6.9 | 9 (4 prizes) | 3 | 5/6 | 4/8 | ; ungraded: 2025-12-22 |
| (a) EITHER at 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 40 | 5.0 | 0 (0 prizes) | 0 | 4/4 | 4/4 | under 10 trips |
| (a2) EITHER at 6 in 10 | 19 | 14 | 11 | 5 (0) | 19 | 121 | 6.4 | 11 (6 prizes) | 0 | 7/8 | 7/11 | ; ungraded: 2025-12-22 |
| (b) BOTH at 9 in 10, each on its own timing, targets within a day | 1 | 1 | 1 | 0 (0) | 1 | 5 | 5.0 | 0 (0 prizes) | 7 | 1/1 | 0/0 | under 10 trips |
| (b2) American fires at 9 in 10 and the European count for that day is 9 in 10 too | 1 | 1 | 1 | 0 (0) | 1 | 6 | 6.0 | 0 (0 prizes) | 7 | 1/1 | 0/0 | under 10 trips |
| (b3) BOTH at 6 in 10, each on its own timing, targets within a day | 10 | 7 | 5 | 3 (0) | 10 | 60 | 6.0 | 5 (2 prizes) | 3 | 4/5 | 3/5 |  |
| (c) pooled count of all versions at 9 in 10, pooled timing | 2 | 2 | 1 | 0 (0) | 2 | 12 | 6.0 | 0 (0 prizes) | 6 | 1/1 | 1/1 | under 10 trips |
| (c) pooled count of all versions at 8 in 10, pooled timing | 6 | 5 | 4 | 1 (0) | 6 | 34 | 5.7 | 1 (0 prizes) | 3 | 2/3 | 3/3 | under 10 trips |
| (c2) pooled count at 9 in 10, either forecast's timing | 2 | 2 | 1 | 0 (0) | 2 | 12 | 6.0 | 0 (0 prizes) | 6 | 1/1 | 1/1 | under 10 trips |
| (c2) pooled count at 8 in 10, either forecast's timing | 6 | 5 | 4 | 1 (0) | 6 | 34 | 5.7 | 1 (0 prizes) | 3 | 2/3 | 3/3 | under 10 trips |
| (c3) pooled count at 6 in 10, pooled timing | 15 | 12 | 10 | 3 (0) | 15 | 89 | 5.9 | 9 (6 prizes) | 2 | 7/8 | 5/7 |  |
| (d) American strong, or American possible confirmed by European 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 40 | 5.0 | 0 (0 prizes) | 0 | 4/4 | 4/4 | under 10 trips |
| (d2) American strong, or American possible confirmed by European 6 in 10 | 14 | 11 | 9 | 3 (0) | 14 | 79 | 5.6 | 6 (3 prizes) | 0 | 5/6 | 6/8 |  |
| (d3) American strong, or American 5 to 9 in 10 confirmed by European 9 in 10 | 8 | 8 | 7 | 0 (0) | 8 | 40 | 5.0 | 0 (0 prizes) | 0 | 4/4 | 4/4 | under 10 trips |
| (e) American strong, or European strong backed by American at 6 in 10 (the live "close to tested" case) | 8 | 8 | 7 | 0 (0) | 8 | 40 | 5.0 | 0 (0 prizes) | 0 | 4/4 | 4/4 | under 10 trips |

- **(a) either at 9 in 10** is the live rule exactly: the same 8 trips. The downgrade has never had anything to act on.
- **(b) both at 9 in 10:** 1 trip. It would lose 7 strong calls, all prizes.
- **(c) pooled count:** at 9 in 10, 2 trips (6 strong calls lost); at 8 in 10, 6 trips, 5 prizes, 3 strong calls lost and
  one new trip, a miss (24 Nov 2019). Pooling pulls the count toward the European one, which runs lower.
- **(d) the POSSIBLE band confirmed by the European forecast at 9 in 10:** confirms none of the 8 (table below), so the
  rule is the live rule. Confirmed at 6 in 10 it keeps 6 of the 8 (3 prizes, 3 misses): no better than the band itself.

| Decided | American count | European count, same day | European level, same day | European best within a day | European best that morning | Outcome | Park open |
|---|---|---|---|---|---|---|---|
| 11 Mar 2018 | 13 of 21 | 30 of 50 | POSSIBLE | 30 of 50 | 30 of 50 for 6 days ahead | prize | yes |
| 24 Nov 2019 | 17 of 21 | 38 of 50 | POSSIBLE | 41 of 50 | 41 of 50 for 5 days ahead | snow, no view | - |
| 22 Jan 2021 | 19 of 31 | 22 of 50 | none | 34 of 50 | 34 of 50 for 7 days ahead | prize | NO |
| 6 Dec 2022 | 21 of 31 | 40 of 50 | HEADS-UP | 40 of 50 | 40 of 50 for 6 days ahead | prize | yes |
| 19 Feb 2023 | 23 of 31 | 31 of 50 | POSSIBLE | 31 of 50 | 31 of 50 for 6 days ahead | snow, no view | - |
| 2 Mar 2023 | 19 of 31 | 30 of 50 | LATE | 30 of 50 | 30 of 50 for 4 days ahead | prize | NO |
| 26 Mar 2023 | 20 of 31 | 32 of 50 | POSSIBLE | 32 of 50 | 32 of 50 for 4 days ahead | part (1 in+ and clear, under 3 in) | - |
| 9 Mar 2025 | 26 of 31 | 21 of 51 | none | 21 of 51 | 21 of 51 for 5 days ahead | prize | yes |

The trips of each variant, with both readings of the decision morning, are in `results_main.json` (`q5`).

## 6. Lead: who called it first

Storms = clear days on which a forecast's count reached 9 in 10 at some lead 2-8 days, whatever the timing; first
morning each forecast reached 9 in 10, 5 in 10, and 5 in 10 with its own storm start 3 or more days off (the usable
heads-up).

- Storms (clear days) on which a forecast reached 9 in 10 at any lead 2-8 days: 24; both forecasts: 18; American only: 5; European only: 1.
- Of the 18 both reached: first to 9 in 10: European earlier 5, same morning 5, American earlier 8 (of 18; mean -0.3 mornings, positive = European earlier).
- First to 5 in 10: European earlier 3, same morning 7, American earlier 8 (of 18; mean -0.4 mornings, positive = European earlier).
- First usable heads-up (5 in 10 with the forecast snow start 3 or more days off): European earlier 0, same morning 4, American earlier 3 (of 7; mean -0.6 mornings, positive = European earlier); storms with no such morning at all: American 7, European 8.

- American count at 9 in 10 at some lead 2-8 days: 23 storms, a strict prize on the clear day called or the day after on 21 (none on: 28 Nov 2019, 30 Mar 2023).
- European count at 9 in 10 at some lead 2-8 days: 19 storms, a strict prize on the clear day called or the day after on 17 (none on: 30 Mar 2023, 12 Jan 2024).

On the 5 storms only the American forecast took to 9 in 10, the European one had reached 5 in 10 two to five mornings
earlier on four of them; on the storms both called, the American was as often first. No steady European lead.

| Storm (first clear day called) | Reached 9 in 10 in | Strict prize days | American first at 9 in 10 | European first at 9 in 10 | First to 9 in 10 | American first at 5 in 10 | European first at 5 in 10 | First to 5 in 10 | American heads-up (5 in 10, snow 3+ days off) | European heads-up | Earlier usable heads-up |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 Jan 2017 | American + European | 13 Jan | 8 Jan | 9 Jan | American 1 earlier | 6 Jan | 7 Jan | American 1 earlier | - | - | - |
| 23 Jan 2017 | American + European | 24 Jan | 16 Jan | 17 Jan | American 1 earlier | 14 Jan | 15 Jan | American 1 earlier | 14 Jan | 15 Jan | American 1 earlier |
| 5 Mar 2017 | American + European | 7 Mar | 1 Mar | 3 Mar | American 2 earlier | 1 Mar | 2 Mar | American 1 earlier | 1 Mar | - | - |
| 3 Mar 2018 | American + European | 4 Mar | 25 Feb | 25 Feb | same morning | 24 Feb | 24 Feb | same morning | 24 Feb | 24 Feb | same morning |
| 17 Mar 2018 | American + European | 17 Mar | 15 Mar | 15 Mar | same morning | 11 Mar | 10 Mar | European 1 earlier | - | 10 Mar | - |
| 5 Feb 2019 | American + European | 6 Feb | 1 Feb | 31 Jan | European 1 earlier | 31 Jan | 30 Jan | European 1 earlier | - | - | - |
| 10 Feb 2019 | American + European | 11 Feb | 8 Feb | 7 Feb | European 1 earlier | 6 Feb | 5 Feb | European 1 earlier | - | 5 Feb | - |
| 17 Feb 2019 | American + European | 18 Feb | 15 Feb | 13 Feb | European 2 earlier | 12 Feb | 12 Feb | same morning | - | - | - |
| 28 Nov 2019 | American | none | 25 Nov | - | - | 22 Nov | 22 Nov | same morning | 22 Nov | 22 Nov | same morning |
| 16 Jan 2020 | American | 17 Jan | 12 Jan | - | - | 10 Jan | 7 Jan | European 3 earlier | 10 Jan | 11 Jan | American 1 earlier |
| 17 Mar 2020 | American | 18 Mar | 14 Mar | - | - | 14 Mar | 10 Mar | European 4 earlier | - | 10 Mar | - |
| 29 Jan 2021 | American + European | 30 Jan | 26 Jan | 26 Jan | same morning | 21 Jan | 22 Jan | American 1 earlier | 21 Jan | - | - |
| 14 Dec 2021 | American + European | 15 Dec | 10 Dec | 12 Dec | American 2 earlier | 7 Dec | 7 Dec | same morning | 7 Dec | 7 Dec | same morning |
| 27 Dec 2021 | American + European | 30 Dec | 25 Dec | 25 Dec | same morning | 20 Dec | 22 Dec | American 2 earlier | - | - | - |
| 9 Nov 2022 | American + European | 9 Nov | 6 Nov | 5 Nov | European 1 earlier | 2 Nov | 2 Nov | same morning | 2 Nov | 2 Nov | same morning |
| 12 Dec 2022 | American + European | 12 Dec | 7 Dec | 7 Dec | same morning | 6 Dec | 6 Dec | same morning | - | 6 Dec | - |
| 16 Jan 2023 | American | 17 Jan | 14 Jan | - | - | 14 Jan | 9 Jan | European 5 earlier | - | 9 Jan | - |
| 1 Mar 2023 | American + European | 2 Mar | 22 Feb | 23 Feb | American 1 earlier | 21 Feb | 21 Feb | same morning | 21 Feb | - | - |
| 6 Mar 2023 | American | 7 Mar | 3 Mar | - | - | 2 Mar | 28 Feb | European 2 earlier | - | 28 Feb | - |
| 30 Mar 2023 | American + European | none | 27 Mar | 28 Mar | American 1 earlier | 23 Mar | 23 Mar | same morning | 23 Mar | 23 Mar | same morning |
| 12 Jan 2024 | European | none | - | 10 Jan | - | - | 9 Jan | - | - | - | - |
| 3 Mar 2024 | American + European | 4 Mar | 26 Feb | 25 Feb | European 1 earlier | 24 Feb | 25 Feb | American 1 earlier | 24 Feb | 25 Feb | American 1 earlier |
| 14 Mar 2025 | American + European | 15 Mar | 10 Mar | 11 Mar | American 1 earlier | 5 Mar | 7 Mar | American 2 earlier | 5 Mar | 7 Mar | American 2 earlier |
| 19 Feb 2026 | American + European | 20 Feb | 13 Feb | 15 Feb | American 2 earlier | 11 Feb | 13 Feb | American 2 earlier | 11 Feb | - | - |

Trips of the either-at-6-in-10 list (19): days before the decision morning on which half the versions first called the clear day (0 = no heads-up). American none: 9, European none: 8; European earlier on 4, American earlier on 5, same on 10.

| Decided | Aimed clear day | Called by | Outcome | American heads-up, days before | European heads-up, days before |
|---|---|---|---|---|---|
| 16 Jan 2017 | 24 Jan | A | prize | 0 | 1 |
| 2 Mar 2017 | 6 Mar | A | prize | 1 | 0 |
| 26 Feb 2018 | 3 Mar | A+E | prize | 2 | 2 |
| 11 Mar 2018 | 17 Mar | A+E | prize | 0 | 1 |
| 30 Jan 2019 | 11 Feb | E | prize | 0 | 0 |
| 24 Nov 2019 | 29 Nov | E+A | snow, no view | 2 | 2 |
| 10 Jan 2020 | 17 Jan | E | prize | 0 | 0 |
| 22 Jan 2021 | 29 Jan | E | prize | 1 | 0 |
| 10 Dec 2021 | 15 Dec | A+E | prize | 3 | 3 |
| 4 Nov 2022 | 9 Nov | E | prize | 2 | 2 |
| 29 Nov 2022 | 2 Dec | E | part (1 in+ and clear, under 3 in) | 0 | 0 |
| 6 Dec 2022 | 12 Dec | A | prize | 0 | 0 |
| 2 Feb 2023 | 5 Feb | E | part (1 in+ and clear, under 3 in) | 0 | 0 |
| 19 Feb 2023 | 25 Feb | A+E | snow, no view | 0 | 2 |
| 2 Mar 2023 | 6 Mar | A | prize | 0 | 2 |
| 26 Mar 2023 | 30 Mar | A+E | part (1 in+ and clear, under 3 in) | 3 | 3 |
| 27 Feb 2024 | 3 Mar | A+E | prize | 3 | 2 |
| 9 Mar 2025 | 14 Mar | A | prize | 4 | 2 |
| 13 Feb 2026 | 19 Feb | A+E | prize | 2 | 0 |

## 7. Calibration of the count

Share of versions calling a prize on a target day or the day after (the stored two-day count) against how often the
strict prize came on one of those two days; the same morning-targets for both forecasts. Morning-targets of one storm
are not independent, so read the top rows as about 20 storms, not 70 to 95 cases.

**target day 3 to 8 days ahead (the fly window)**: 8058 morning-targets both forecasts could judge, strict prize on the target day or the day after on 408 (5.1%). Brier score (lower is better; always saying the base rate = 0.0480): American 0.0376, European 0.037, pooled 0.0354.

| Share of versions calling it | American: morning-targets | American: prize came | European: morning-targets | European: prize came | Pooled: morning-targets | Pooled: prize came |
|---|---|---|---|---|---|---|
| 0 | 6124 | 58 (1%) | 5815 | 47 (1%) | 5447 | 24 (0%) |
| under 1 in 10 | 949 | 85 (9%) | 1169 | 65 (6%) | 1569 | 86 (6%) |
| 1 to 3 in 10 | 538 | 68 (13%) | 562 | 72 (13%) | 576 | 82 (14%) |
| 3 to 5 in 10 | 185 | 49 (26%) | 225 | 68 (30%) | 196 | 63 (32%) |
| 5 to 7 in 10 | 99 | 38 (38%) | 129 | 58 (45%) | 129 | 52 (40%) |
| 7 to 9 in 10 | 68 | 36 (53%) | 88 | 48 (55%) | 83 | 56 (68%) |
| 9 in 10+ | 95 | 74 (78%) | 70 | 50 (71%) | 58 | 45 (78%) |

**3 to 4 days ahead**: 2837 morning-targets both forecasts could judge, strict prize on the target day or the day after on 137 (4.8%). Brier score (lower is better; always saying the base rate = 0.0460): American 0.0331, European 0.0337, pooled 0.0317.

| Share of versions calling it | American: morning-targets | American: prize came | European: morning-targets | European: prize came | Pooled: morning-targets | Pooled: prize came |
|---|---|---|---|---|---|---|
| 0 | 2343 | 23 (1%) | 2343 | 18 (1%) | 2216 | 11 (0%) |
| under 1 in 10 | 200 | 13 (6%) | 218 | 21 (10%) | 337 | 24 (7%) |
| 1 to 3 in 10 | 119 | 15 (13%) | 101 | 16 (16%) | 115 | 19 (16%) |
| 3 to 5 in 10 | 42 | 11 (26%) | 42 | 5 (12%) | 39 | 7 (18%) |
| 5 to 7 in 10 | 37 | 13 (35%) | 43 | 20 (46%) | 44 | 16 (36%) |
| 7 to 9 in 10 | 32 | 14 (44%) | 43 | 23 (54%) | 43 | 27 (63%) |
| 9 in 10+ | 64 | 48 (75%) | 47 | 34 (72%) | 43 | 33 (77%) |

**5 to 6 days ahead**: 2840 morning-targets both forecasts could judge, strict prize on the target day or the day after on 143 (5.0%). Brier score (lower is better; always saying the base rate = 0.0479): American 0.037, European 0.0372, pooled 0.0353.

| Share of versions calling it | American: morning-targets | American: prize came | European: morning-targets | European: prize came | Pooled: morning-targets | Pooled: prize came |
|---|---|---|---|---|---|---|
| 0 | 2137 | 17 (1%) | 2051 | 17 (1%) | 1915 | 7 (0%) |
| under 1 in 10 | 346 | 27 (8%) | 412 | 20 (5%) | 553 | 29 (5%) |
| 1 to 3 in 10 | 191 | 27 (14%) | 190 | 26 (14%) | 196 | 27 (14%) |
| 3 to 5 in 10 | 76 | 21 (28%) | 84 | 27 (32%) | 80 | 29 (36%) |
| 5 to 7 in 10 | 39 | 18 (46%) | 51 | 24 (47%) | 54 | 22 (41%) |
| 7 to 9 in 10 | 25 | 12 (48%) | 34 | 17 (50%) | 30 | 20 (67%) |
| 9 in 10+ | 26 | 21 (81%) | 18 | 12 (67%) | 12 | 9 (75%) |

**7 to 8 days ahead**: 2381 morning-targets both forecasts could judge, strict prize on the target day or the day after on 128 (5.4%). Brier score (lower is better; always saying the base rate = 0.0509): American 0.0438, European 0.0409, pooled 0.0401.

| Share of versions calling it | American: morning-targets | American: prize came | European: morning-targets | European: prize came | Pooled: morning-targets | Pooled: prize came |
|---|---|---|---|---|---|---|
| 0 | 1644 | 18 (1%) | 1421 | 12 (1%) | 1316 | 6 (0%) |
| under 1 in 10 | 403 | 45 (11%) | 539 | 24 (4%) | 679 | 33 (5%) |
| 1 to 3 in 10 | 228 | 26 (11%) | 271 | 30 (11%) | 265 | 36 (14%) |
| 3 to 5 in 10 | 67 | 17 (25%) | 99 | 36 (36%) | 77 | 27 (35%) |
| 5 to 7 in 10 | 23 | 7 (30%) | 35 | 14 (40%) | 31 | 14 (45%) |
| 7 to 9 in 10 | 11 | 10 (91%) | 11 | 8 (73%) | 10 | 9 (90%) |
| 9 in 10+ | 5 | 5 (100%) | 5 | 4 (80%) | 3 | 3 (100%) |

**1 to 2 days ahead**: 2849 morning-targets both forecasts could judge, strict prize on the target day or the day after on 138 (4.8%). Brier score (lower is better; always saying the base rate = 0.0461): American 0.0342, European 0.0353, pooled 0.0335.

| Share of versions calling it | American: morning-targets | American: prize came | European: morning-targets | European: prize came | Pooled: morning-targets | Pooled: prize came |
|---|---|---|---|---|---|---|
| 0 | 2641 | 61 (2%) | 2649 | 59 (2%) | 2589 | 52 (2%) |
| under 1 in 10 | 84 | 13 (16%) | 77 | 13 (17%) | 125 | 15 (12%) |
| 1 to 3 in 10 | 35 | 8 (23%) | 37 | 13 (35%) | 51 | 20 (39%) |
| 3 to 5 in 10 | 19 | 7 (37%) | 22 | 8 (36%) | 20 | 7 (35%) |
| 5 to 7 in 10 | 18 | 9 (50%) | 15 | 10 (67%) | 20 | 8 (40%) |
| 7 to 9 in 10 | 18 | 10 (56%) | 18 | 8 (44%) | 18 | 11 (61%) |
| 9 in 10+ | 34 | 30 (88%) | 31 | 27 (87%) | 26 | 25 (96%) |

European alone over its whole record (2016 on):

| Share of European versions | Morning-targets (all European mornings, 2016 on, 3-8 days ahead) | Prize came |
|---|---|---|
| 0 | 6405 | 50 (1%) |
| under 1 in 10 | 1288 | 72 (6%) |
| 1 to 3 in 10 | 620 | 74 (12%) |
| 3 to 5 in 10 | 250 | 70 (28%) |
| 5 to 7 in 10 | 136 | 59 (43%) |
| 7 to 9 in 10 | 89 | 48 (54%) |
| 9 in 10+ | 70 | 50 (71%) |

The two counts are about equally sharp and equally honest (Brier 0.0376 American, 0.0370 European, 3-8 days ahead); the
pooled count is a little better than either (0.0354), which is what two correlated forecasts of the same weather give.
At 9 in 10 both pay about 3 times in 4 on this day-or-the-next reading; a trip's stay is longer than two days, which is
why the 8 strong trips are 8 of 8.

## 8. Camera cross-check

`studies/camera_truth/merged.csv` (majority of three labellers), for every day of every trip of questions 3 to 5.

23 separate decision mornings across every list of questions 3 to 5. A camera-yes morning during the stay on 19; none on 4 (2 Mar 2017 (prize, 0 days not in the file), 29 Nov 2022 (part, 5 days not in the file), 2 Feb 2023 (part, 6 days not in the file), 26 Mar 2023 (part, 0 days not in the file)).

The four European-led 6-in-10 trips the test scored as prizes each have a camera-yes morning (30 Jan 2019: four;
10 Jan 2020, 22 Jan 2021, 4 Nov 2022). The two it scored "part" (29 Nov 2022, 2 Feb 2023) are almost wholly outside
the camera file: those 11 days are the ones worth fetching pictures for.

| Decided | Test outcome | Camera yes days | Camera near days | Days not in the file | Each day of the longest stay any list gives this morning (camera verdict; * = the test's strict prize day; ? = not in the file) |
|---|---|---|---|---|---|
| 16 Jan 2017 | prize | 3 | 2 | 0 | 18 Jan:no 19 Jan:near 20 Jan:no 21 Jan:YES 22 Jan:no 23 Jan:near 24 Jan:YES* 25 Jan:YES |
| 2 Mar 2017 | prize | 0 | 2 | 0 | 4 Mar:no 5 Mar:no 6 Mar:near 7 Mar:near* |
| 26 Feb 2018 | prize | 1 | 2 | 0 | 28 Feb:no 1 Mar:no 2 Mar:no 3 Mar:YES 4 Mar:near* 5 Mar:near |
| 11 Mar 2018 | prize | 1 | 2 | 0 | 13 Mar:no 14 Mar:near 15 Mar:near 16 Mar:no 17 Mar:YES* 18 Mar:no |
| 30 Jan 2019 | prize | 4 | 4 | 0 | 1 Feb:no 2 Feb:no 3 Feb:no 4 Feb:no 5 Feb:near 6 Feb:YES* 7 Feb:YES 8 Feb:near 9 Feb:YES 10 Feb:near 11 Feb:YES* 12 Feb:near |
| 6 Feb 2019 | prize | 2 | 3 | 0 | 8 Feb:near 9 Feb:YES 10 Feb:near 11 Feb:YES* 12 Feb:near |
| 24 Nov 2019 | snow, no view | 2 | 3 | 0 | 26 Nov:no 27 Nov:near 28 Nov:YES 29 Nov:YES 30 Nov:near 1 Dec:near 2 Dec:no 3 Dec:no |
| 10 Jan 2020 | prize | 1 | 1 | 1 | 12 Jan:? 13 Jan:no 14 Jan:no 15 Jan:no 16 Jan:no 17 Jan:YES* 18 Jan:near |
| 13 Jan 2020 | prize | 1 | 0 | 0 | 15 Jan:no 16 Jan:no 17 Jan:YES* |
| 14 Jan 2020 | prize | 1 | 1 | 0 | 16 Jan:no 17 Jan:YES* 18 Jan:near |
| 22 Jan 2021 | prize | 2 | 3 | 0 | 24 Jan:no 25 Jan:YES 26 Jan:near 27 Jan:no 28 Jan:no 29 Jan:YES 30 Jan:near* 31 Jan:near |
| 10 Dec 2021 | prize | 2 | 1 | 0 | 12 Dec:no 13 Dec:no 14 Dec:near 15 Dec:YES* 16 Dec:YES |
| 4 Nov 2022 | prize | 1 | 1 | 3 | 6 Nov:? 7 Nov:? 8 Nov:? 9 Nov:YES* 10 Nov:near |
| 29 Nov 2022 | part | 0 | 0 | 5 | 1 Dec:? 2 Dec:? 3 Dec:? 4 Dec:? 5 Dec:? 6 Dec:no |
| 6 Dec 2022 | prize | 2 | 1 | 0 | 8 Dec:no 9 Dec:no 10 Dec:no 11 Dec:near 12 Dec:YES* 13 Dec:YES |
| 2 Feb 2023 | part | 0 | 0 | 6 | 4 Feb:? 5 Feb:? 6 Feb:? 7 Feb:? 8 Feb:? 9 Feb:? |
| 19 Feb 2023 | snow, no view | 3 | 5 | 0 | 21 Feb:no 22 Feb:YES 23 Feb:near 24 Feb:near 25 Feb:near 26 Feb:YES 27 Feb:near 28 Feb:near 1 Mar:YES |
| 2 Mar 2023 | prize | 1 | 1 | 0 | 4 Mar:no 5 Mar:no 6 Mar:YES 7 Mar:near* |
| 26 Mar 2023 | part | 0 | 1 | 0 | 28 Mar:no 29 Mar:near 30 Mar:no 31 Mar:no 1 Apr:no picture 2 Apr:no picture 3 Apr:no picture |
| 27 Feb 2024 | prize | 1 | 0 | 0 | 29 Feb:no 1 Mar:no 2 Mar:no 3 Mar:YES 4 Mar:no* 5 Mar:no |
| 9 Mar 2025 | prize | 1 | 1 | 0 | 11 Mar:no 12 Mar:no 13 Mar:near 14 Mar:no 15 Mar:YES* |
| 10 Mar 2025 | prize | 1 | 1 | 0 | 12 Mar:no 13 Mar:near 14 Mar:no 15 Mar:YES* |
| 13 Feb 2026 | prize | 2 | 2 | 0 | 15 Feb:no 16 Feb:no 17 Feb:near 18 Feb:YES 19 Feb:near 20 Feb:YES* |

**15 trip days are not in the camera file**:

2020-01-12, 2022-11-06 to 2022-11-08, 2022-12-01 to 2022-12-05, 2023-02-04 to 2023-02-09

One per line with the lists that need it: `results_main.json` -> `q8.missing_days_rules`; plain list: `camera_days_missing.txt`.

## Why the European count runs lower (diagnostic, nothing tuned)

For the American target day or the day after, on the 15 American call mornings: versions that call it, versions short
of the 5 in, versions with the 5 in that fail the dry test (10 AM - 4 PM over 0.3 mm, or 4 - 10 AM over 2 mm).

| American call morning | Grade | Outcome | American versions calling | American silent: short of snow | American silent: 5 in+ but not dry | European versions calling | European silent: short of snow | European silent: 5 in+ but not dry | Middle version, 3-day snow: American (in) | European (in) |
|---|---|---|---|---|---|---|---|---|---|---|
| 16 Jan 2017 | strong | prize | 19 of 21 | 2 | 0 | not judged | 0 | 0 | 10.5 | 6.4 |
| 2 Mar 2017 | strong | prize | 21 of 21 | 0 | 0 | 28 of 50 | 20 | 2 | 8.7 | 5.3 |
| 26 Feb 2018 | strong | prize | 21 of 21 | 0 | 0 | 36 of 50 | 0 | 14 | 11.5 | 14.9 |
| 11 Mar 2018 | possible | prize | 13 of 21 | 4 | 4 | 30 of 50 | 7 | 13 | 6.1 | 5.9 |
| 24 Nov 2019 | possible | snow, no view | 17 of 21 | 2 | 2 | 38 of 50 | 0 | 12 | 8.6 | 9.8 |
| 13 Jan 2020 | strong | prize | 19 of 21 | 2 | 0 | 37 of 50 | 13 | 0 | 6.4 | 6.0 |
| 22 Jan 2021 | possible | prize | 19 of 31 | 5 | 7 | 22 of 50 | 10 | 18 | 5.0 | 2.3 |
| 10 Dec 2021 | strong | prize | 30 of 31 | 0 | 1 | 39 of 50 | 1 | 10 | 8.4 | 11.4 |
| 6 Dec 2022 | possible | prize | 21 of 31 | 9 | 1 | 40 of 50 | 9 | 1 | 4.7 | 7.3 |
| 19 Feb 2023 | possible | snow, no view | 23 of 31 | 7 | 1 | 31 of 50 | 13 | 6 | 3.8 | 6.2 |
| 2 Mar 2023 | possible | prize | 19 of 31 | 7 | 5 | 30 of 50 | 0 | 20 | 6.9 | 11.9 |
| 26 Mar 2023 | possible | part | 20 of 31 | 0 | 11 | 32 of 50 | 1 | 17 | 7.0 | 9.3 |
| 27 Feb 2024 | strong | prize | 28 of 31 | 0 | 3 | 37 of 51 | 0 | 14 | 12.1 | 18.7 |
| 9 Mar 2025 | possible | prize | 26 of 31 | 0 | 5 | 21 of 51 | 0 | 30 | 8.7 | 10.1 |
| 13 Feb 2026 | strong | prize | 29 of 31 | 0 | 2 | 45 of 51 | 0 | 6 | 11.2 | 7.9 |

All 15 mornings: American silent versions 38 short of snow, 42 with the snow but not dry. European silent versions 74 short of snow, 163 with the snow but not dry.

The European middle version carries more snow than the American one on 9 of the 14 judged mornings; what its silent
versions lack is the dry afternoon. So a European 9 in 10 is a harder bar than an American 9 in 10, and the two
counts are not the same measure. Testing a different dry test for the European model would need its own plan written
first; it was not tried here.

## The mornings of Nov-Dec 2026 (not gradable: the station record ends 31 Oct 2026)

| Morning | European best count (3-8 days ahead) | European level | American count, same day | American best count | American level |
|---|---|---|---|---|---|
| 18 Nov 2026 | 20 of 50 | none | 20 of 31 | 20 of 31 | LATE |
| 19 Dec 2026 | 32 of 50 | LATE | 2 of 31 | 2 of 31 | none |
| 20 Dec 2026 | 47 of 50 | LATE | 3 of 31 | 12 of 31 | none |

On 20 Dec 2026 the European count was 47 of 50 with the American at 3 of 31 for the same day. In ten winters, whenever
the European count was at 9 in 10 for a day, the American share for that day was never under 23%, and under 6 in 10 on
only 4 mornings. That morning was wider apart than anything in the record, and it was a LATE morning, not a fly call.

## Sensitivity (every configuration that was run)

Prize / trips. Main = scale 0.907, 6-hour temperature neighbours, stored runs as the project reads them.

| Configuration | European snow scale | European 9 in 10 alone (2016 on): prize/trips | European 6 in 10 alone: prize/trips | Cell both | Cell American only | Cell European only | (a) either | (b) both | (c) pooled 9 | (c) pooled 8 | (d) confirmed possible |
|---|---|---|---|---|---|---|---|---|---|---|---|
| as fetched no temperature fill | 0.907 | 1/1 | 9/11 | 1/1 | 7/7 | 0/0 | 8/8 | 1/1 | 2/2 | 5/6 | 8/8 |
| remaining temperature gaps filled from 12h away | 0.907 | 1/1 | 10/15 | 1/1 | 7/7 | 0/0 | 8/8 | 1/1 | 2/2 | 6/7 | 8/8 |
| scale 0.725 | 0.725 | 1/1 | 8/10 | 1/1 | 7/7 | 0/0 | 8/8 | 1/1 | 2/2 | 4/4 | 8/8 |
| scale 0.791 | 0.791 | 1/1 | 8/11 | 1/1 | 7/7 | 0/0 | 8/8 | 1/1 | 2/2 | 4/5 | 8/8 |
| scale 0.857 | 0.857 | 1/1 | 9/14 | 1/1 | 7/7 | 0/0 | 8/8 | 1/1 | 2/2 | 4/5 | 8/8 |
| scale 1.0 | 1.0 | 2/2 | 11/16 | 1/1 | 7/7 | 1/1 | 8/8 | 1/1 | 2/2 | 5/6 | 8/8 |
| stored runs without the control member | 0.907 | 1/1 | 9/14 | 1/1 | 7/7 | 0/0 | 8/8 | 1/1 | 2/2 | 5/6 | 8/8 |
| wb2 cut at hour 234 like the stored files | 0.907 | 1/1 | 9/14 | 1/1 | 7/7 | 0/0 | 8/8 | 1/1 | 2/2 | 5/6 | 8/8 |
| main | 0.907 | 1/1 | 9/14 | 1/1 | 7/7 | 0/0 | 8/8 | 1/1 | 2/2 | 5/6 | 8/8 |

Nothing moves the answer. At scale 1.0 a second European strong call appears (14 Jan 2020, 47 of 50, a prize): the
morning after the American strong call for the same storm, with the American at 15 of 21. With the remaining
temperature gaps filled from 12 hours away, 16 Jan 2017 becomes judged: European 44 of 50, one version short of 9 in 10.

## Where the two forecasts are not independent evidence

- They forecast the same weather from largely the same observations. When the American count is at 9 in 10 the
  European count adds nothing (75-79% in every European band); "both agree" is not two votes.
- The rule itself (5 in, the dry test, 9 in 10, 3-8 days, the travel timing) was set on the American forecasts of
  these same winters and storms. The European results before Nov 2023 are new data for the European scale (0.907 was
  fitted on 2024-2026), but not a held-out test of the rule: the storms are the ones the rule was shaped on.
- The European and American 6-in-10 lists share 8 storms; the variants' gains overlap and must not be added up.
- The camera file was built from the test's own day lists.

## What looked wrong (existing code and data)

1. **Stale stored results.** `results/exam_ecmwf_all.json` and `exam_ecmwf_all_lowscale.json` were written before the
   Jan 2024 truth fix and no longer come out of the code (scale 0.791, not 0.907). The other result files of that
   commit (`policy_ecmwf_all*`, `exam_both_all`, `policy_both_all`) were not checked here and are probably the same.
2. **`lowscale` has no recorded reason** (0.857 is not in `run_all.sh`, the docs or any fit).
3. **The stored European files stop at hour 234.** A target 8 days ahead needs the dry test of day 9 (hours 234 and
   240), so no stored European run can be judged for it: every stored European test, and the replay of the live
   watcher on stored days, has in effect read 3 to 7 days ahead. The live fetch reads to 240 since 23 Dec 2026; the
   WB2 months have hour 240. (Cutting WB2 at 234 changes no trip here.)
4. **The brief's "stored files from Jan 2023"**: they start in Nov 2023. No overlap with WB2 exists.
5. **WB2 temperature gaps.** `wb2_fetch.py` says of a missing lead "the reader fills from neighbours" and the README "a
   temperature 6 hours away was always there". The reader fills only from 6 hours away and the fetch writes every 12,
   so as fetched 29% of the WB2 target days cannot be judged (winter 2016-17: 4 of 151 runs fully judged); and 519 of
   the 2,585 six-hour neighbours are missing from the store too. Mended in this folder only (`tfill/`).
6. **The dry test fits the European model poorly** (section above): the European count is not the same measure as the
   American count, yet the live rule holds both to the same 9 in 10.
7. `arrive.A0` is still 9 in 10 at 2-7 days; the live strong rule is 3-8 (known from the window-count study).
8. `watch.py`'s bar has a second clause (the calling versions must also reach the bar less 0.1 over the full set) that
   `arrive.fires` does not have. It can only bind when versions are missing, so no backtest exercises it.
9. The Jan 2024 European-only 9 in 10 with no prize (clear day 12 Jan 2024) falls inside 2-14 Jan 2024, where the
   valley station's rows are another site's and Hetch Hetchy stands in: that grade is doubtful.
10. 19, 21 and 22 Dec 2025 fire at 6 in 10 and cannot be graded (station reports missing; known).

## Limits

- **One European strong fly call.** Nothing here measures a European-only strong call; the indirect readings rest on
  4 to 23 morning-targets from a handful of storms.
- The WB2 values are close to the open data, not identical (README: 0.9% of threshold answers differ), 50 versions
  against 51, and the stored runs before 29 Feb 2024 are a different grid point corrected by one factor.
- After the fill, 4% of the WB2 target days are still unjudged (16 Jan 2017 among them).
- 00 UTC runs only; park closures as listed in `truth/closures.csv` (not a complete record); the strict prize as the
  test defines it; Nov-Dec 2026 cannot be graded yet.
- 18 variants and 9 configurations were run on winters every earlier test has used. None is put forward as a rule.

## Files

`eulib.py` loader (`european()`), the two-forecast rules and simulator (arrive.simulate with the trigger and timing
swapped in) · `s0_reproduce.py`, `s1_check.py` reproduction · `s1_load.py` coverage, sanity, scale fits ·
`s2_analysis.py` questions 3-8 for one configuration (`--tag`) · `s3_diag.py` diagnostics · `tfill_fetch.py` +
`tfill/` the 6-hour temperature neighbours · `s9_report.py` + `RESULTS.tmpl.md` -> this file · `run_all.sh` ·
`wb2data/` the data branch's `tools/yose_storm/wb2` at `2a465c7a` · `camera_days_missing.txt`.
