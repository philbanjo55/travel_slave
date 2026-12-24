# Snow start instead of rain start, and the temperature margin: results (24 Dec 2026)

Plan and pass marks, written first: `PLAN_prereg.md`. Nothing in the source was edited. Baseline check: my
simulator gives the audited harness's trips exactly (big 8 / 8 and 15 / 12; R5 5 / 5 and 38 / 30).

Terms. P = the present timing (tomorrow dry, first wet day the day after). S = snow timing alone: no real
snow today or tomorrow, first real-snow day the day after; real snow = 1 in+ in the next morning's report in
half the versions. E = either. Big = American 31 + 21 versions, 9.6 winters. R5 = 5 versions, 20 winters.

## 0. The rainy travel day (done before any trip was looked at): `out_t1_rainday.txt`, `out_t13_rainonly.txt`

What fell on the valley floor on a day the forecast (made the morning before) put in each class:

| Forecast for tomorrow | American 31 | European | American 21 | 5 versions |
|---|---|---|---|---|
| dry | 1 in+ on 0 of 677 | 0 of 345 | 2 of 393 | 9 of 2,096 |
| rain only (under half the versions with any snow) | 0 of 37 | 0 of 31 | 0 of 18 | 0 of 153 |
| a dusting (0.1 to 1 in by half) | 5 of 109 (4.6%) | 4 of 51 (7.8%) | 9 of 76 (11.8%) | 36 of 408 (8.8%) |
| real snow (1 in+ by half) | 54 of 80 | 16 of 23 | 27 of 56 | 157 of 293 |

- Rain-only and dusting together ("wet but not real snow"): 3.4%, 4.9%, 9.6%, 6.4%. My bar was 1 in 20 in
  every set: **it fails on two of the four sets.**
- A forecast of rain alone never came with an inch on the floor (0 of 239). A forecast dusting did about
  1 time in 12 (54 of 644), up to 15 in.

## A. The timing rule at 9 in 10 (FLY TOMORROW): `out_t2_table.txt`, `out_t3_lists.txt`, `out_t4_boot.txt`

| | Trips (a winter) | Prize | Miss (nothing) | Prize with park open | In before the first inch | 1 in+ on the travel day / day before | Days on site |
|---|---|---|---|---|---|---|---|
| Big, P | 8 (0.83) | 8 | 0 | 7 | 8 | 0 / 0 | 5.0 |
| Big, S alone | 6 (0.62) | 6 | 0 | 6 | 6 | 0 / 0 | 4.7 |
| Big, E | 9 (0.94) | 9 | 0 | 8 | 9 | 0 / 0 | 4.9 |
| R5, P | 5 (0.25) | 5 | 0 | 5 | 3 | 0 / 1 | 5.2 |
| R5, S alone | 6 (0.30) | 4 | 2 (1) | 4 | 3 | 0 / 0 | 5.5 |
| R5, E | 9 (0.45) | 7 | 2 (1) | 7 | 5 | 0 / 1 | 5.3 |

(R5 closures: the list only reaches back to 2011; none of these trips met a listed closure.)

Trips E adds:
- Big: **8 Dec 2022** (30 of 31), fly 9 Dec, prize 12 Dec, park open, 4 days. Nothing fell on 8 or 9 Dec.
- R5: 17 Feb 2005 (nothing; 9 mm of rain on the travel day), 11 Mar 2006 (prize; 9 in had fallen in the
  3 days before), 25 Jan 2008 (snow, no view; 4.5 in in the 3 days before), 31 Jan 2019 (prize).
  2 prizes, 2 misses. None had an inch on the travel day or the day before; two arrived on days-old snow.
- E loses no trip on either set.

Trips S alone loses (big): 26 Feb 2018, 27 Feb 2024, 13 Feb 2026, all prizes (`out_t8_lost.txt`): real snow
was already forecast for the call day itself (2018), the real-snow start read day 3 then day 1 on the next
morning (2024), or the count fell to 25 of 31 on the later morning (2026). R5: loses 3 prizes.

Other readings of "real snow" (E, 9 in 10): big 8 to 10 trips, all prizes, at every reading. R5: 0.5 in by
half 7 trips 6 prizes; 2 in by half 11 trips 8 prizes with 2 trips driven in on 2 to 3.5 in.

Winters resampled, E against P: big +0.10 prizes a winter (90% 0 to +0.31), misses equal. R5 +0.10 prizes a
winter (0 to +0.20) and +0.10 misses a winter (0 to +0.20); E has more misses than P in 87% of draws.
Leave one winter out (reading picked without the winter): big 9 trips 9 prizes; R5 9 trips, 5 prizes,
4 misses (P: 5 trips, 5 prizes).

Why Dec 2022 was LATE (`out_t10_dec2022.txt`): not rain. On 7 Dec most versions had 1 in+ for the 8th. On
8 Dec, 87% of versions still had a dusting for the 8th and 81% for the 9th (middle version 0.5 in each
day), and none fell. The two R5 trips that drove into 4.0 and 5.6 in (section B) looked the same or drier on
their forecast mornings (dusting in 80 to 100% of versions, 1 in+ in none).

### Pass marks at 9 in 10
1. Big, more prizes: 9 against 8. Met.
2. R5, more prizes: 7 against 5. Met.
3. Added trips miss no more often than P: big 0 of 1, met. **R5 2 of 4 against 0 of 5: not met.**
4. No added trip with 1 in+ on the travel day or the day before: met (all 0.0 in).
5. Resampling: prizes never lower; misses higher on R5 in 87% of draws.
6. Leave one winter out: no fewer prizes, but no gain on R5 and 4 more misses.
Verdict by the plan: **information only.**

## B. POSSIBLE (6 in 10 and up) and the LATE class: same files, `out_t5_late.txt`

| | Trips (a winter) | Prize | Miss (nothing) | Prize with park open | In before the first inch | 1 in+ on the travel day | Days on site |
|---|---|---|---|---|---|---|---|
| Big, P | 15 (1.56) | 12 | 3 (0) | 9 | 15 | 0 | 5.9 |
| Big, S alone | 13 (1.35) | 10 | 3 (0) | 8 | 13 | 0 | 5.3 |
| Big, E | 17 (1.77) | 14 | 3 (0) | 11 | 17 | 0 | 5.7 |
| R5, P | 38 (1.90) | 30 | 8 (3) | 30 | 37 | 0 | 6.2 |
| R5, S alone | 40 (2.00) | 30 | 10 (3) | 30 | 35 | 2 | 5.5 |
| R5, E | 52 (2.60) | 39 | 13 (4) | 39 | 47 | 2 | 6.2 |

- Big, added: 27 Nov 2018 (13 of 21; prize 2 Dec; 6 mm of rain on the travel day, no snow) and
  22 Dec 2021 (19 of 31; prize 26 Dec; 22 mm of rain on the travel day, no snow).
- R5, added 14: 9 prizes, 5 misses (36%; P misses 21%). **Two drove in during snow: 6 Jan 2005 (4.0 in on
  the travel day) and 13 Dec 2008 (5.6 in).** Both got the prize.
- Marks: 1 and 2 met (14 against 12; 39 against 30). 3 not met on R5. 4 not met. Verdict: **do not adopt**
  as a change of level.
- Supplementary, not in the plan (`out_t11_r5_4of5.txt`): R5 at 4 of 5 and up: P 18 trips 17 prizes;
  E adds 11: 8 prizes, 3 misses, 1 driven in on 4 in. Snow-timed calls behave like POSSIBLE calls
  (about 7 in 10), not like strong calls.

LATE at 9 in 10, by storm:
- Big: 23 storms carried a LATE label at 9 in 10. 8 also had a FLY TOMORROW. Of the 15 that were LATE
  only (13 with a prize day), **1 becomes timely under the snow timing: Dec 2022.** The other 14 stay late:
  real snow was forecast for the call day or the next (storm trains, or the versions agreed too late).
- R5 (5 of 5): 37 LATE-only storms; 4 become timely (2 with a prize, 2 without).
- At 6 in 10: big 15 LATE-only storms, 2 become timely (both prizes); R5 37, 15 become timely (10 prizes).

## C. The temperature margin: `out_t6_temp.txt`

Every call of the present rule recounted with all temperatures 1 C warmer / colder. The big-forecast counts
match the reviewer's table line for line.

| Calls | Still over their bar at +1 C | Fall under their bar at +1 C |
|---|---|---|
| Big, all 15 (seen before) | 5 prizes of 7 | 7 of 8 |
| Big, FLY TOMORROW | 4 of 4 | 3 of 3 |
| R5, all 38 (new) | 16 of 18 (89%) | 14 of 20 (70%) |
| R5, FLY TOMORROW (5 of 5) | 2 of 2 | 2 of 2 |

- R5 difference +19 points; winters resampled, 90% range -6 to +42. Pass mark (20 points and a range above
  zero): **not met.** Big goes the other way (-16 points).
- No strong call that falls under its bar at +1 C missed (5 of 5 across both sets).
- Supplementary, not in the plan (the old plan's calls, no travel rule): big +35 points, R5 0 points. Mixed.
- So: show the numbers, no label. Proposed wording: "29 of 31 versions (27 if the storm runs 1 C warmer,
  30 if 1 C colder)". A label such as "fails if warmer" would have marked 3 of the 8 strong calls, all prizes.

## D. The patch and the replay: `watch_snow_start.patch`, `rule_json.patch`, `out_t7_replay.txt`

- `watch_snow_start.patch` (75 lines) adds `real_snow`, `snow_start` and `at_temp` beside `storm_start`,
  and the snow timing in the level test in `main`. Three settings of `fly.snow_timing` in rule.json:
  `off` (no change), `info` (levels unchanged; new fields on each call), `either` (snow timing can make a
  FLY TOMORROW or POSSIBLE). `rule_json.patch` sets `info`, 1 in, half.
- New fields: `real_snow_starts`, `real_snow_starts_in_days`, `in_before_real_snow_if_fly_tomorrow`,
  `late_only_by_rain_or_dusting`, `would_be_if_rain_did_not_count`, `calling_if_1c_warmer`,
  `calling_if_1c_colder`; with `either` also `timing_by` and `travel_day_note`.
- The patch applies cleanly to the source copy and gives the file that was replayed.
- Replay, original against patched, every stored morning (American 21 alone 544, American 31 alone 959,
  European alone 506, both as live since Nov 2023 506):
  - `off`: identical output on all 2,515.
  - `info`: same level in every cell and same verdict on all 2,515.
  - `either`: verdict changes on these mornings only:

| Morning | Forecast | Now | With "either" | Fly day: floor snow | What followed |
|---|---|---|---|---|---|
| 27 Nov 2018 | American 13 of 21 | LATE | POSSIBLE | 0 in (6 mm rain) | prize 2 Dec |
| 22 Dec 2021 | American 19 of 31 | LATE | POSSIBLE | 0 in (22 mm rain) | prize 26 Dec |
| 23 Dec 2021 | American 24 of 31 | LATE | POSSIBLE | 1.0 in | prize 26 Dec |
| 8 Dec 2022 | American 30 of 31 | LATE | FLY TOMORROW | 0 in | prize 12 Dec |
| 28 Feb 2024 | European 48 of 51 | LATE | FLY TOMORROW | 0 in | prize 4 Mar (park closed 1-3 Mar) |
| 14 Feb 2026 | American 25 of 31, European 37 of 51 | LATE | POSSIBLE | 0 in | prize 20 Feb (park closed that day) |

  28 Feb 2024 and 14 Feb 2026 are the mornings after a FLY TOMORROW call: a second workable morning.
- The existing tests pass on the patched copy in `info`: 12 of 12 and 33 of 33.

## What would have to be true to adopt the level change, and whether it is

- Snow-timed calls would have to be as good as the present strong calls, on both sets, with none driven in
  on snow. On the big forecasts they are (1 of 1 at 9 in 10; 3 storms, 3 prizes, no snow on the way in at
  6 in 10 and up). On the 20-winter set they are not (2 of 4 at 5 of 5; 8 of 11 at 4 of 5 and up; 2 of 14
  driven in on 4 in+ at 3 of 5 and up).
- The strong-call gain rests on one storm, and that storm's forecast could not be told from the ones that
  went wrong.
- The 5-version set is a cruder stand-in (half = 3 of 5). The first live cases will say more than it can.

## Also measured (6 in 10, winters resampled, E against P)

Big: +0.21 prizes a winter (90% 0 to +0.42), misses equal. R5: +0.45 prizes a winter (+0.20 to +0.70) and
+0.25 misses a winter (+0.10 to +0.40).

## Post hoc, not in the plan: `out_t9_posthoc.txt`

Rain allowed on the travel day but a dusting not (the present wet test without its rain clause): no trip
added at 9 in 10 on either set; 3 added on R5 at 6 in 10 (2 prizes, 1 nothing), none driven in on snow.
Safe, and it does not reach Dec 2022.
