# Rain on the travel day: backtest of one candidate change to the fly-tomorrow rule (24 Dec 2026)

Backtest only. Nothing in the live watcher, `watch.py`, `rule.json`, `message.py`, `chase.py`, `ab.py`, `arrive.py` or
any other folder was changed; no database was read or written; nothing was committed. Everything is in this folder.
One person's work, not yet re-checked by independent checkers.

The candidate: a travel day may be WET as long as it is not a snow day at the valley floor.

## Read this first

1. **The stored results reproduce exactly** (`s0_reproduce.py`; the run stops if they do not). arrive.py's own trips
   and this folder's simulator give the same trips, trip for trip: strong (9 in 10) 8 trips / 8 strict prizes, 7 with
   the park open; B (6 in 10) 15 / 12, 9 with the park open; 5-version set 5 / 5 and 38 / 30. The forecast day classes
   re-stated here also reproduce the earlier study's table (rain-only days with an inch on the floor: 0).
2. **At 9 in 10, letting the travel day be wet adds ONE trip in ten winters:** decided 8 Dec 2022 (30 of 31), fly
   9 Dec, prize 12 Dec, park open, cameras agree. It is the same trip the snow-start study already found, and B already
   flew that storm two days earlier. No other strong call appears, with the real snow allowed one day later (V2) or not.
3. **None of the seven rain-led storms becomes a strong fly-tomorrow call.** Morning by morning (table below): on the
   mornings when a flight the next day would still have beaten the real snow, the count stood between 0 and 65%. It
   reached 9 in 10 only when real snow was due the very next day (Jan 2017, Nov 2022) or already falling (Feb 2019,
   Dec 2021, Jan 2023), or never (Dec 2018, Feb 2024). So the rain on the travel day was not what held these calls
   back at the strong bar; the count was.
4. **At 6 in 10 it adds three trips, all prizes on paper:** 27 Nov 2018, 15 Jan 2019, 22 Dec 2021 (two of the seven
   storms). Each flew through 40 to 57 mm of rain and no snow. Cameras show a shot morning on two of the three.
   V2 adds a fourth that flew into a storm already under way (10 Feb 2019: 14 in the day before, 30 in on the ground).
5. **The "rain only" finding does not cover any of these trips.** Every new trip's travel day was classed a DUSTING by
   the watcher's own reading, not rain. On the three 6 in 10 trips 15 to 68 mm of rain was forecast at +3.7 to +5.3 C,
   and the snow formula still put 0.6 to 0.7 in in the middle version; the 9 in 10 trip (Dec 2022) was a cold dusting
   forecast (0.5 in on 5.6 mm at +0.7 C) on which nothing fell. Requiring a rain-only (or dry) travel day adds no trip
   at all on the big forecasts at either bar, and one in 20 winters on the 5-version set. The class that matters is
   the dusting, which came with an inch or more about 1 time in 9 to 12 (0 of 208 for rain only, on the three sets
   read here).
6. **Safety is clean on the big forecasts and not on the 5-version set.** Big: no new fly-tomorrow trip had an inch
   on the travel day, except the V2 trip in point 4. 5-version set at 3 of 5: four V1 trips had real snow by the next
   morning (4, 5.6, 1 and 15 in); two of them with water falling during the travel day (5.6 in, 15 in). At 5 of 5:
   none on the travel day, one arrived on 4 in of day-old snow; and the six added trips gave 3 prizes, 3 wasted.
7. **Fly today (V3) reaches more of these storms, and meets the flood.** At 9 in 10 it adds 7 trips to the strong
   rule (5 prizes); 5 of the 7 are the earlier fly-today reading's own trips. The two that are new: 8 Jan 2017
   (the valley was shut for flood risk that day: he could not have got in) and 6 Nov 2022 (prize, clean). No fly-today
   trip at 9 in 10 on the big forecasts had any snow from the travel morning to the next morning.
8. **The target day 2-8 days ahead instead of 3-8 changes nothing that counts:** the same number of trips and of
   prizes in every one of the 80 pairs of runs; a few trips aim a day apart.
9. **Nothing here is a winner.** Every fly-tomorrow row at 9 in 10 is under 10 trips and differs from the stored rule
   by one trip. The 6 in 10 gain is three trips. 160 runs were made on the same ten winters every earlier test used.

## What was run

- Trigger: `arrive.fires`, unchanged. Stay, merge and grading: arrive's, unchanged (`arrive.stay`: through the aimed
  clear day + 1, then up to 3 more days if no prize yet). Only the travel timing is replaced. arrive.simulate
  hard-codes its timing, so `rtlib.simulate` is a copy of that loop with the timing handed in; step 0 proves the copy.
- Forecast day classes = `watch.py` `day_kind`, on the stored forecast files: **real snow** = at least half the
  versions put 1 in+ in the next morning's report; **dusting** = at least half put 0.1 in+; **rain** = a wet day by the
  watcher's test with under half giving any snow; **dry** otherwise. `real_snow_start` as in the watcher: the first of
  the unbroken real-snow days ending at the last one before the aimed clear day; no such day = the timing fails.
- Timings (P = stored). Bars 9 in 10 and 6 in 10 (5-version set: 5 of 5 and 3 of 5, as arrive maps them).
  - **P** tomorrow dry, first wet day the day after; fly tomorrow.
  - **V1** tomorrow is not real snow, first real-snow day is the day after tomorrow; fly tomorrow. Today is not tested.
  - **V2** as V1, real snow may start the day after tomorrow or one day later.
  - **V3** fly today: today is not real snow, first real-snow day is tomorrow; decide 7 AM, arrive this evening.
  - **P3** the earlier fly-today reading (drive-in-late study): first wet day tomorrow, today dry.
  - **r** forms (V1r, V2r, V3r): the travel day must be dry or rain; a forecast dusting is not allowed.
  - **t** forms (V1t, V2t), ADDED AFTER THE FIRST LOOK: today must not be real snow either (the watcher's own
    `early_weather` test: no storm already under way).
  - "P or V1" = either timing may fire that morning (no stored call can fail on timing). "P then V3" = fly-tomorrow is
    tried first; fly-today only on a morning with no fly-tomorrow.
- "V1 alone" replaces the stored timing, as the brief states it; it loses stored trips (list below). "P or V1" is the
  form that could be adopted without losing any.
- Truth around the travel day: the station reports are read at 8 AM, so the report of the day after travel holds the
  travel day, the evening of arrival and that night together. "1 in+" = a report of 1 in or more (0.98 in: see "What
  looked wrong"). Hourly reanalysis water at the valley point is used only to place it inside the day.
- Park open = arrive's closure handling (`closures.py`, `truth/closures.csv`): a strict prize day of the stay with the
  park open. Roads: `studies/closures/closures_full.csv`. Cameras: `studies/camera_truth/merged_all.csv`
  (prize = yes by the majority of three labellers on any day of the stay = a shot morning).
- New = no stored trip of that rule for the same storm (aimed within 2 days, a shared prize day, or one travel day
  inside the other's time away). Lost = a stored trip with no trip for the same storm.

## Summary table: big forecasts (American 21 versions Jan 2017 - Mar 2020, 31 versions Nov 2020 - Mar 2026; 9.6 winters), target day 3-8 days ahead

### Bar 9 in 10 (the strong call)

| Variant | Trips | Prize on paper | Park open | Wasted: nothing / snow no view / part | Days on site a trip | In before the real snow (reports) | 1 in+ travel morning to next morning | Any snow then | 1 in+ in the 24 h before | Park shut on the travel day | New vs strong (prizes) | New vs B (prizes) | Stored trips lost | 2017-21 prize/trips | 2022-26 prize/trips | Cameras: trips with a shot morning / trips with any graded day | 5-version set: trips / prize / nothing | 5-version set: 1 in+ on the travel day; in the 24 h before | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **P**: Stored rule | 8 | 8 | 7 | 0 / 0 / 0 | 5.0 | 8 of 8 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 4/4 | 4/4 | 7 / 8 | 5 / 5 / 0 | 0; 1 | under 10 trips |
| **V1**: V1 alone | 7 | 7 | 7 | 0 / 0 / 0 | 4.7 | 7 of 7 | 0 | 0 | 0 | 0 | 1 (1) | 0 (0) | 2 | 4/4 | 3/3 | 6 / 7 | 10 / 7 / 1 | 0; 2 | under 10 trips |
| **V2**: V2 alone | 9 | 9 | 8 | 0 / 0 / 0 | 5.1 | 9 of 9 | 0 | 1 | 0 | 0 | 1 (1) | 0 (0) | 0 | 4/4 | 5/5 | 8 / 9 | 18 / 15 / 1 | 1; 5 | under 10 trips |
| **P or V1**: Stored OR V1 | 9 | 9 | 8 | 0 / 0 / 0 | 4.9 | 9 of 9 | 0 | 0 | 0 | 0 | 1 (1) | 0 (0) | 0 | 4/4 | 5/5 | 8 / 9 | 11 / 8 / 1 | 0; 2 | under 10 trips |
| **P or V2**: Stored OR V2 | 9 | 9 | 8 | 0 / 0 / 0 | 5.1 | 9 of 9 | 0 | 1 | 0 | 0 | 1 (1) | 0 (0) | 0 | 4/4 | 5/5 | 8 / 9 | 18 / 15 / 1 | 1; 5 | under 10 trips |
| **V1t**: V1t alone (added after) | 6 | 6 | 6 | 0 / 0 / 0 | 4.7 | 6 of 6 | 0 | 0 | 0 | 0 | 1 (1) | 0 (0) | 3 | 3/3 | 3/3 | 5 / 6 | 6 / 4 / 1 | 0; 0 | under 10 trips |
| **V2t**: V2t alone (added after) | 9 | 9 | 8 | 0 / 0 / 0 | 5.1 | 9 of 9 | 0 | 1 | 0 | 0 | 1 (1) | 0 (0) | 0 | 4/4 | 5/5 | 8 / 9 | 11 / 9 / 1 | 0; 0 | under 10 trips |
| **P or V1t**: Stored OR V1t (added after) | 9 | 9 | 8 | 0 / 0 / 0 | 4.9 | 9 of 9 | 0 | 0 | 0 | 0 | 1 (1) | 0 (0) | 0 | 4/4 | 5/5 | 8 / 9 | 9 / 7 / 1 | 0; 1 | under 10 trips |
| **P or V2t**: Stored OR V2t (added after) | 9 | 9 | 8 | 0 / 0 / 0 | 5.1 | 9 of 9 | 0 | 1 | 0 | 0 | 1 (1) | 0 (0) | 0 | 4/4 | 5/5 | 8 / 9 | 13 / 11 / 1 | 0; 1 | under 10 trips |
| **V1r**: V1r alone (rain only) | 6 | 6 | 6 | 0 / 0 / 0 | 4.8 | 6 of 6 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 2 | 4/4 | 2/2 | 5 / 6 | 5 / 5 / 0 | 0; 1 | under 10 trips |
| **V2r**: V2r alone (rain only) | 8 | 8 | 7 | 0 / 0 / 0 | 5.1 | 8 of 8 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 4/4 | 4/4 | 7 / 8 | 10 / 10 / 0 | 0; 2 | under 10 trips |
| **P or V1r**: Stored OR V1r | 8 | 8 | 7 | 0 / 0 / 0 | 5.0 | 8 of 8 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 4/4 | 4/4 | 7 / 8 | 6 / 6 / 0 | 0; 1 | under 10 trips |
| **P or V2r**: Stored OR V2r | 8 | 8 | 7 | 0 / 0 / 0 | 5.1 | 8 of 8 | 0 | 0 | 0 | 0 | 0 (0) | 0 (0) | 0 | 4/4 | 4/4 | 7 / 8 | 10 / 10 / 0 | 0; 2 | under 10 trips |
| **V3**: V3 alone (fly today) | 14 | 12 | 10 | 0 / 1 / 1 | 5.5 | 14 of 14 | 0 | 0 | 0 | 2 | 7 (5) | 3 (3) | 1 | 5/6 | 7/8 | 12 / 14 | 19 / 18 / 0 | 3; 3 | 14 fly-today |
| **V3r**: V3r alone (fly today, rain only) | 11 | 9 | 8 | 0 / 1 / 1 | 5.7 | 11 of 11 | 0 | 0 | 0 | 1 | 5 (3) | 1 (1) | 2 | 4/5 | 5/6 | 9 / 11 | 13 / 13 / 0 | 0; 1 | 11 fly-today |
| **P3**: Earlier fly-today reading alone | 10 | 8 | 7 | 0 / 1 / 1 | 5.9 | 10 of 10 | 0 | 0 | 0 | 1 | 5 (3) | 1 (1) | 3 | 4/5 | 4/5 | 8 / 10 | 13 / 12 / 1 | 0; 1 | 10 fly-today |
| **P then V3**: Stored, then V3 fly-today | 15 | 13 | 11 | 0 / 1 / 1 | 5.3 | 15 of 15 | 0 | 0 | 0 | 2 | 7 (5) | 3 (3) | 0 | 6/7 | 7/8 | 13 / 15 | 20 / 19 / 0 | 3; 3 | 7 fly-today |
| **P then P3**: Stored, then the earlier fly-today | 13 | 11 | 9 | 0 / 1 / 1 | 5.5 | 13 of 13 | 0 | 0 | 0 | 1 | 5 (3) | 1 (1) | 0 | 5/6 | 6/7 | 11 / 13 | 15 / 14 / 1 | 0; 1 | 5 fly-today |
| **P or V1 then V3**: Stored OR V1, then V3 | 15 | 13 | 11 | 0 / 1 / 1 | 5.3 | 15 of 15 | 0 | 0 | 0 | 2 | 7 (5) | 3 (3) | 0 | 6/7 | 7/8 | 13 / 15 | 24 / 21 / 1 | 3; 4 | 7 fly-today |
| **P or V1r then V3r**: Stored OR V1r, then V3r | 13 | 11 | 9 | 0 / 1 / 1 | 5.5 | 13 of 13 | 0 | 0 | 0 | 1 | 5 (3) | 1 (1) | 0 | 5/6 | 6/7 | 11 / 13 | 16 / 16 / 0 | 0; 1 | 5 fly-today |

### Bar 6 in 10 (B, the "possible" grade)

| Variant | Trips | Prize on paper | Park open | Wasted: nothing / snow no view / part | Days on site a trip | In before the real snow (reports) | 1 in+ travel morning to next morning | Any snow then | 1 in+ in the 24 h before | Park shut on the travel day | New vs strong (prizes) | New vs B (prizes) | Stored trips lost | 2017-21 prize/trips | 2022-26 prize/trips | Cameras: trips with a shot morning / trips with any graded day | 5-version set: trips / prize / nothing | 5-version set: 1 in+ on the travel day; in the 24 h before | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **P**: Stored rule | 15 | 12 | 9 | 0 / 2 / 1 | 5.9 | 15 of 15 | 0 | 0 | 0 | 2 | 7 (4) | 0 (0) | 0 | 6/7 | 6/8 | 13 / 15 | 38 / 30 / 3 | 0; 1 |  |
| **V1**: V1 alone | 16 | 13 | 10 | 0 / 2 / 1 | 5.3 | 15 of 16 | 0 | 0 | 1 | 2 | 9 (6) | 3 (3) | 2 | 7/8 | 6/8 | 13 / 16 | 48 / 35 / 3 | 4; 4 |  |
| **V2**: V2 alone | 18 | 15 | 12 | 0 / 2 / 1 | 5.8 | 16 of 18 | 1 | 2 | 2 | 2 | 10 (7) | 4 (4) | 1 | 8/9 | 7/9 | 15 / 18 | 55 / 39 / 6 | 3; 7 |  |
| **P or V1**: Stored OR V1 | 18 | 15 | 12 | 0 / 2 / 1 | 5.7 | 18 of 18 | 0 | 0 | 0 | 2 | 10 (7) | 3 (3) | 0 | 8/9 | 7/9 | 15 / 18 | 55 / 40 / 4 | 4; 4 |  |
| **P or V2**: Stored OR V2 | 19 | 16 | 13 | 0 / 2 / 1 | 6.0 | 18 of 19 | 1 | 2 | 1 | 2 | 11 (8) | 4 (4) | 0 | 9/10 | 7/9 | 16 / 19 | 56 / 39 / 6 | 3; 6 |  |
| **V1t**: V1t alone (added after) | 13 | 10 | 8 | 0 / 2 / 1 | 5.3 | 13 of 13 | 0 | 0 | 0 | 1 | 7 (4) | 2 (2) | 4 | 4/5 | 6/8 | 10 / 13 | 40 / 30 / 3 | 2; 0 |  |
| **V2t**: V2t alone (added after) | 15 | 12 | 10 | 0 / 2 / 1 | 6.1 | 15 of 15 | 0 | 1 | 0 | 1 | 7 (4) | 2 (2) | 2 | 5/6 | 7/9 | 12 / 15 | 47 / 34 / 6 | 1; 0 |  |
| **P or V1t**: Stored OR V1t (added after) | 17 | 14 | 11 | 0 / 2 / 1 | 5.7 | 17 of 17 | 0 | 0 | 0 | 2 | 9 (6) | 2 (2) | 0 | 7/8 | 7/9 | 14 / 17 | 52 / 39 / 4 | 2; 1 |  |
| **P or V2t**: Stored OR V2t (added after) | 17 | 14 | 11 | 0 / 2 / 1 | 6.2 | 17 of 17 | 0 | 1 | 0 | 2 | 9 (6) | 2 (2) | 0 | 7/8 | 7/9 | 14 / 17 | 53 / 38 / 6 | 1; 1 |  |
| **V1r**: V1r alone (rain only) | 10 | 7 | 6 | 0 / 2 / 1 | 5.6 | 10 of 10 | 0 | 0 | 0 | 1 | 4 (1) | 0 (0) | 5 | 4/5 | 3/5 | 8 / 10 | 29 / 24 / 2 | 0; 1 |  |
| **V2r**: V2r alone (rain only) | 13 | 10 | 8 | 0 / 2 / 1 | 6.1 | 13 of 13 | 0 | 0 | 0 | 1 | 5 (2) | 0 (0) | 2 | 4/5 | 6/8 | 11 / 13 | 41 / 32 / 5 | 0; 2 |  |
| **P or V1r**: Stored OR V1r | 15 | 12 | 9 | 0 / 2 / 1 | 5.9 | 15 of 15 | 0 | 0 | 0 | 2 | 7 (4) | 0 (0) | 0 | 6/7 | 6/8 | 13 / 15 | 39 / 31 / 3 | 0; 1 |  |
| **P or V2r**: Stored OR V2r | 15 | 12 | 9 | 0 / 2 / 1 | 6.2 | 15 of 15 | 0 | 0 | 0 | 2 | 7 (4) | 0 (0) | 0 | 6/7 | 6/8 | 13 / 15 | 45 / 34 / 5 | 0; 2 |  |
| **V3**: V3 alone (fly today) | 21 | 17 | 14 | 1 / 2 / 1 | 6.2 | 19 of 21 | 1 | 1 | 1 | 3 | 13 (9) | 6 (5) | 0 | 9/11 | 8/10 | 17 / 20 | 36 / 31 / 2 | 6; 3 | 21 fly-today |
| **V3r**: V3r alone (fly today, rain only) | 16 | 12 | 11 | 1 / 2 / 1 | 6.6 | 16 of 16 | 0 | 0 | 0 | 1 | 9 (5) | 3 (2) | 2 | 6/8 | 6/8 | 13 / 15 | 21 / 20 / 1 | 0; 1 | 16 fly-today |
| **P3**: Earlier fly-today reading alone | 17 | 13 | 11 | 1 / 2 / 1 | 6.3 | 17 of 17 | 0 | 0 | 0 | 1 | 10 (6) | 4 (3) | 2 | 7/9 | 6/8 | 14 / 16 | 35 / 30 / 3 | 1; 2 | 17 fly-today |
| **P then V3**: Stored, then V3 fly-today | 21 | 17 | 14 | 1 / 2 / 1 | 6.3 | 20 of 21 | 1 | 1 | 0 | 3 | 13 (9) | 6 (5) | 0 | 9/11 | 8/10 | 17 / 20 | 52 / 41 / 4 | 3; 2 | 6 fly-today |
| **P then P3**: Stored, then the earlier fly-today | 19 | 15 | 12 | 1 / 2 / 1 | 6.2 | 19 of 19 | 0 | 0 | 0 | 2 | 11 (7) | 4 (3) | 0 | 8/10 | 7/9 | 16 / 18 | 54 / 42 / 5 | 1; 3 | 4 fly-today |
| **P or V1 then V3**: Stored OR V1, then V3 | 22 | 18 | 15 | 1 / 2 / 1 | 6.4 | 22 of 22 | 0 | 0 | 0 | 3 | 14 (10) | 7 (6) | 0 | 10/12 | 8/10 | 18 / 21 | 59 / 44 / 5 | 4; 3 | 4 fly-today |
| **P or V1r then V3r**: Stored OR V1r, then V3r | 18 | 14 | 11 | 1 / 2 / 1 | 6.5 | 18 of 18 | 0 | 0 | 0 | 2 | 10 (6) | 3 (2) | 0 | 7/9 | 7/9 | 15 / 17 | 44 / 36 / 3 | 0; 2 | 3 fly-today |

### Target day 2-8 days ahead instead of 3-8

53 of the 80 runs (both sets, both bars, every variant) give exactly the same trips with the target day 2-8 days ahead. In the other 27 the number of trips and of prizes is the same in every run; what changes is the aimed clear day, and with it the days on site, of a few trips.

Runs with such trips (number of trips affected): big 6 in 10 V3 (1); big 6 in 10 V3r (1); big 6 in 10 P3 (1); R5 9 in 10 V3 (5); R5 9 in 10 V3r (4); R5 9 in 10 P3 (4); R5 9 in 10 P then V3 (3); R5 9 in 10 P then P3 (3); R5 9 in 10 P or V1 then V3 (3); R5 9 in 10 P or V1r then V3r (3); R5 6 in 10 P (1); R5 6 in 10 V1 (2); R5 6 in 10 V2 (1); R5 6 in 10 P or V1 (1); R5 6 in 10 V1t (2); R5 6 in 10 V2t (1); R5 6 in 10 P or V1t (1); R5 6 in 10 V1r (2); R5 6 in 10 V2r (1); R5 6 in 10 P or V1r (1); R5 6 in 10 V3 (11); R5 6 in 10 V3r (6); R5 6 in 10 P3 (6); R5 6 in 10 P then V3 (10); R5 6 in 10 P then P3 (4); R5 6 in 10 P or V1 then V3 (5); R5 6 in 10 P or V1r then V3r (4).

## The new trips, big forecasts

### Fly TOMORROW on a wet travel day (V1, V2 and their t / r forms): trips the stored rule at the same bar does not fly

At 9 in 10 (new against the strong rule):

| Decision morning | Count | Fires in | Fly | Forecast for the travel day (decision morning) | What came, travel morning to next morning | Stay | Outcome (strict prize days) | Did the stored 6 in 10 rule (B) fly this storm? | Cameras | Park and roads |
|---|---|---|---|---|---|---|---|---|---|---|
| 8 Dec 2022 (gefs) | 30 of 31 (97%) | V1 at 9 in 10, V2 at 9 in 10, P or V1 at 9 in 10, P or V2 at 9 in 10, V1t at 9 in 10, V2t at 9 in 10 | 9 Dec (tomorrow) | **dusting**: 81% of versions with any snow, 10% with 1 in+; middle version 0.5 in on 5.6 mm of water at +0.7 C. Today..+3: dusting, dusting, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 2 mm at Hetch Hetchy (valley report missing); 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0.9 mm 8 PM-8 AM | 10 Dec to 13 Dec, 4 days (aimed clear day 12 Dec) | **prize** 12 Dec | yes, on its own morning | shot morning: 12 Dec, 13 Dec; near: 11 Dec | no closure on either list; prize day reachable |

At 6 in 10 (new against B):

| Decision morning | Count | Fires in | Fly | Forecast for the travel day (decision morning) | What came, travel morning to next morning | Stay | Outcome (strict prize days) | Did the stored 6 in 10 rule (B) fly this storm? | Cameras | Park and roads |
|---|---|---|---|---|---|---|---|---|---|---|
| 27 Nov 2018 (gefs11) | 13 of 21 (62%) | V1 at 6 in 10, V2 at 6 in 10, P or V1 at 6 in 10, P or V2 at 6 in 10, V1t at 6 in 10, V2t at 6 in 10 | 28 Nov (tomorrow) | **dusting**: 100% of versions with any snow, 14% with 1 in+; middle version 0.6 in on 14.6 mm of water at +3.7 C. Today..+3: dry, dusting, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 40.6 mm at valley, valley high 6.1 C; 24 h before: 0 in. Reanalysis: 10 mm 8 AM-8 PM, 25.9 mm 8 PM-8 AM | 29 Nov to 3 Dec, 5 days (aimed clear day 2 Dec) | **prize** 2 Dec | no: a new storm | shot morning: 2 Dec; near: 3 Dec; not in the file: 29 Nov, 30 Nov | no closure on either list; prize day reachable |
| 15 Jan 2019 (gefs11) | 14 of 21 (67%) | V1 at 6 in 10, V2 at 6 in 10, P or V1 at 6 in 10, P or V2 at 6 in 10 | 16 Jan (tomorrow) | **dusting**: 81% of versions with any snow, 24% with 1 in+; middle version 0.6 in on 46.5 mm of water at +5.3 C. Today..+3: real snow, dusting, real snow, dry | floor snow 0 in (valley 0, Hetch Hetchy 0); water 43.4 mm at Hetch Hetchy (valley report missing), valley high 7.8 C; 24 h before: 0 in. Reanalysis: 6.6 mm 8 AM-8 PM, 50.2 mm 8 PM-8 AM | 17 Jan to 22 Jan, 6 days (aimed clear day 18 Jan) | **prize** 22 Jan | no: a new storm | shot morning: 21 Jan; not in the file: 17 Jan, 18 Jan, 19 Jan, 20 Jan | 22 Dec-25 Jan: PARTIAL (government shutdown): park open, few services; Wawona and Hodgdon Meadow campgrounds and Mariposa Grove closed from 28-29 Dec; from 2 Jan the Highway 41 entrance let in only people with lodgi... [covers the travel day]; prize day reachable |
| 9 Feb 2019 (gefs11) | 16 of 21 (76%) | V2 at 6 in 10, P or V2 at 6 in 10 | 10 Feb (tomorrow) | **dusting**: 86% of versions with any snow, 5% with 1 in+; middle version 0.2 in. Today..+3: real snow, dusting, dry, real snow | floor snow 1.5 in (valley 1.5, Hetch Hetchy 0.5); water 2.3 mm at valley, valley high 0 C; 24 h before: 14 in; 30 in on the ground. Reanalysis: 14.8 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 11 Feb to 13 Feb, 3 days (aimed clear day 12 Feb) | **prize** 11 Feb | no: a new storm | shot morning: 11 Feb; near: 12 Feb | no closure on either list; prize day reachable |
| 22 Dec 2021 (gefs) | 19 of 31 (61%) | V1 at 6 in 10, V2 at 6 in 10, P or V1 at 6 in 10, P or V2 at 6 in 10, V1t at 6 in 10, V2t at 6 in 10 | 23 Dec (tomorrow) | **dusting**: 90% of versions with any snow, 35% with 1 in+; middle version 0.7 in on 67.7 mm of water at +4.6 C. Today..+3: rain, dusting, real snow, real snow | floor snow 0 in (valley 0, Hetch Hetchy 0); water 57.2 mm at valley, valley high 6.7 C; 24 h before: 0 in; 6 in on the ground. Reanalysis: 30.2 mm 8 AM-8 PM, 10.6 mm 8 PM-8 AM | 24 Dec to 27 Dec, 4 days (aimed clear day 26 Dec) | **prize** 26 Dec | no: a new storm | no shot morning; near: 25 Dec; not in the file: 24 Dec | no closure on either list; prize day reachable |

### Fly TODAY (V3): trips the stored rule at the same bar does not fly

At 9 in 10 (new against the strong rule):

| Decision morning | Count | Fires in | Fly | Forecast for the travel day (decision morning) | What came, travel morning to next morning | Stay | Outcome (strict prize days) | Did the stored 6 in 10 rule (B) fly this storm? | Cameras | Park and roads |
|---|---|---|---|---|---|---|---|---|---|---|
| 8 Jan 2017 (gefs11) | 21 of 21 (100%) | V3 at 9 in 10, P then V3 at 9 in 10, P or V1 then V3 at 9 in 10 | 8 Jan (today) | **dusting**: 100% of versions with any snow, 24% with 1 in+; middle version 0.8 in on 80.5 mm of water at +6.3 C. Today..+3: dusting, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 71.6 mm at Hetch Hetchy (valley report missing), valley high 11.7 C; 24 h before: 0 in. Reanalysis: 30.8 mm 8 AM-8 PM, 57.4 mm 8 PM-8 AM | 9 Jan to 13 Jan, 5 days (aimed clear day 12 Jan) | **prize** 13 Jan | no: a new storm | shot morning: 13 Jan; near: 11 Jan, 12 Jan; not in the file: 9 Jan, 10 Jan | **PARK / VALLEY SHUT ON THE TRAVEL DAY: could not have got in**; closed on 2 of his days (8 Jan to 9 Jan); 6 Jan-10 Jan: VALLEY ONLY: all roads into Yosemite Valley closed 5 PM Fri 6 Jan; valley closed to everyone but essential staff from 5 PM Sat 7 Jan; day use again 8 AM Tue 10 Jan; lodging and concessions from Wed 11... [covers the travel day]; 9 Jan-12 Jan: NEAR-CLOSURE: El Portal Road (140) closed by rockfall early 9 Jan (reopened 10 Jan, shut again that evening); 12 Jan 140 closed by rockfall AND 120 closed for snow ploughing: only Highway 41 open; prize day reachable |
| 1 Feb 2019 (gefs11) | 20 of 21 (95%) | V3 at 9 in 10, V3r at 9 in 10, P then V3 at 9 in 10, P or V1 then V3 at 9 in 10 | 1 Feb (today) | **dry**: 43% of versions with any snow, 0% with 1 in+; middle version 0.1 in on 21.6 mm of water at +5.1 C. Today..+3: dry, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 48.5 mm at valley, valley high 12.8 C; 24 h before: 0 in. Reanalysis: 0.9 mm 8 AM-8 PM, 28.9 mm 8 PM-8 AM | 2 Feb to 7 Feb, 6 days (aimed clear day 6 Feb) | **prize** 6 Feb | no: a new storm | shot morning: 6 Feb, 7 Feb; near: 5 Feb | closed on 1 of his days (5 Feb to 5 Feb); 5 Feb-6 Feb: DE FACTO whole park: "All roads in Yosemite are closed due to heavy snow and fallen trees" on Tue 5 Feb; all three entrance roads reopened noon Wed 6 Feb. 18-24 in in the valley Mon-Wed; about 50 Half...; prize day reachable |
| 25 Nov 2019 (gefs11) | 21 of 21 (100%) | V3 at 9 in 10, V3r at 9 in 10, P then V3 at 9 in 10, P or V1 then V3 at 9 in 10 | 25 Nov (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, dusting | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 10.6 C; 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 26 Nov to 2 Dec, 7 days (aimed clear day 28 Nov) | **snow no view** | yes, on its own morning | shot morning: 28 Nov, 29 Nov; near: 27 Nov, 30 Nov, 1 Dec | 27 Nov-28 Nov: PARTIAL (big storm, park open): Thanksgiving storm, 26-28 in on the floor in 4 days; Upper Pines, Camp 4, Hodgdon Meadow and Curry Village tent cabins closed at least through Thu night; chains on all... |
| 6 Nov 2022 (gefs) | 29 of 31 (94%) | V3 at 9 in 10, P then V3 at 9 in 10, P or V1 then V3 at 9 in 10 | 6 Nov (today) | **dusting**: 61% of versions with any snow, 3% with 1 in+; middle version 0.1 in on 18.9 mm of water at +4.9 C. Today..+3: dusting, real snow, real snow, dusting | floor snow 0 in (valley ?, Hetch Hetchy 0); water 25.1 mm at Hetch Hetchy (valley report missing); 24 h before: 0 in. Reanalysis: 4.5 mm 8 AM-8 PM, 16.8 mm 8 PM-8 AM | 7 Nov to 10 Nov, 4 days (aimed clear day 9 Nov) | **prize** 9 Nov | no: a new storm | shot morning: 9 Nov; near: 10 Nov; not in the file: 7 Nov, 8 Nov | no closure on either list; prize day reachable |
| 7 Dec 2022 (gefs) | 31 of 31 (100%) | V3 at 9 in 10, V3r at 9 in 10, P then V3 at 9 in 10, P or V1 then V3 at 9 in 10 | 7 Dec (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0 mm at Hetch Hetchy (valley report missing); 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 8 Dec to 13 Dec, 6 days (aimed clear day 12 Dec) | **prize** 12 Dec | yes, on its own morning | shot morning: 12 Dec, 13 Dec; near: 11 Dec | no closure on either list; prize day reachable |
| 3 Mar 2023 (gefs) | 30 of 31 (97%) | V3 at 9 in 10, V3r at 9 in 10, P then V3 at 9 in 10, P or V1 then V3 at 9 in 10 | 3 Mar (today) | **dry**: 26% of versions with any snow, 0% with 1 in+; middle version 0.1 in. Today..+3: dry, real snow, real snow, dusting | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0 mm at Hetch Hetchy (valley report missing); 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0.1 mm 8 PM-8 AM | 4 Mar to 8 Mar, 5 days (aimed clear day 7 Mar) | **prize** 7 Mar | yes, on its own morning | shot morning: 6 Mar; near: 7 Mar | **PARK / VALLEY SHUT ON THE TRAVEL DAY: could not have got in**; closed on 6 of his days (3 Mar to 8 Mar); 25 Feb-17 Mar: WHOLE PARK: closed Sat 25 Feb "through 1 Mar", made indefinite 28 Feb (record 40 in on the valley floor, up to 15 ft high up); only administrative traffic by El Portal Road; valley day use sunrise-sun... [covers the travel day]; **no prize day with the park open** |
| 27 Mar 2023 (gefs) | 28 of 31 (90%) | V3 at 9 in 10, V3r at 9 in 10, P then V3 at 9 in 10, P or V1 then V3 at 9 in 10 | 27 Mar (today) | **dry**: 3% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, dusting | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 12.2 C; 24 h before: 0 in; 7 in on the ground. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 28 Mar to 3 Apr, 7 days (aimed clear day 30 Mar) | **part** | yes, on its own morning | no shot morning; near: 29 Mar | no closure on either list |

At 6 in 10 (new against B):

| Decision morning | Count | Fires in | Fly | Forecast for the travel day (decision morning) | What came, travel morning to next morning | Stay | Outcome (strict prize days) | Did the stored 6 in 10 rule (B) fly this storm? | Cameras | Park and roads |
|---|---|---|---|---|---|---|---|---|---|---|
| 8 Jan 2017 (gefs11) | 21 of 21 (100%) | V3 at 6 in 10, P then V3 at 6 in 10, P or V1 then V3 at 6 in 10 | 8 Jan (today) | **dusting**: 100% of versions with any snow, 24% with 1 in+; middle version 0.8 in on 80.5 mm of water at +6.3 C. Today..+3: dusting, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 71.6 mm at Hetch Hetchy (valley report missing), valley high 11.7 C; 24 h before: 0 in. Reanalysis: 30.8 mm 8 AM-8 PM, 57.4 mm 8 PM-8 AM | 9 Jan to 13 Jan, 5 days (aimed clear day 12 Jan) | **prize** 13 Jan | no: a new storm | shot morning: 13 Jan; near: 11 Jan, 12 Jan; not in the file: 9 Jan, 10 Jan | **PARK / VALLEY SHUT ON THE TRAVEL DAY: could not have got in**; closed on 2 of his days (8 Jan to 9 Jan); 6 Jan-10 Jan: VALLEY ONLY: all roads into Yosemite Valley closed 5 PM Fri 6 Jan; valley closed to everyone but essential staff from 5 PM Sat 7 Jan; day use again 8 AM Tue 10 Jan; lodging and concessions from Wed 11... [covers the travel day]; 9 Jan-12 Jan: NEAR-CLOSURE: El Portal Road (140) closed by rockfall early 9 Jan (reopened 10 Jan, shut again that evening); 12 Jan 140 closed by rockfall AND 120 closed for snow ploughing: only Highway 41 open; prize day reachable |
| 28 Nov 2018 (gefs11) | 15 of 21 (71%) | V3 at 6 in 10, P then V3 at 6 in 10 | 28 Nov (today) | **dusting**: 100% of versions with any snow, 19% with 1 in+; middle version 0.9 in on 19.8 mm of water at +3.7 C. Today..+3: dusting, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 40.6 mm at valley, valley high 6.1 C; 24 h before: 0 in. Reanalysis: 10 mm 8 AM-8 PM, 25.9 mm 8 PM-8 AM | 29 Nov to 3 Dec, 5 days (aimed clear day 2 Dec) | **prize** 2 Dec | no: a new storm | shot morning: 2 Dec; near: 3 Dec; not in the file: 29 Nov, 30 Nov | no closure on either list; prize day reachable |
| 4 Jan 2019 (gefs11) | 14 of 21 (67%) | V3 at 6 in 10, V3r at 6 in 10, P then V3 at 6 in 10, P or V1 then V3 at 6 in 10 | 4 Jan (today) | **dry**: 10% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, dry | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 12.2 C; 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 5 Jan to 11 Jan, 7 days (aimed clear day 7 Jan) | **nothing** | no: a new storm | no day of the stay is in the camera file (7 days) | 22 Dec-25 Jan: PARTIAL (government shutdown): park open, few services; Wawona and Hodgdon Meadow campgrounds and Mariposa Grove closed from 28-29 Dec; from 2 Jan the Highway 41 entrance let in only people with lodgi... [covers the travel day] |
| 1 Feb 2019 (gefs11) | 20 of 21 (95%) | V3 at 6 in 10, V3r at 6 in 10, P then V3 at 6 in 10, P or V1 then V3 at 6 in 10 | 1 Feb (today) | **dry**: 43% of versions with any snow, 0% with 1 in+; middle version 0.1 in on 21.6 mm of water at +5.1 C. Today..+3: dry, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 48.5 mm at valley, valley high 12.8 C; 24 h before: 0 in. Reanalysis: 0.9 mm 8 AM-8 PM, 28.9 mm 8 PM-8 AM | 2 Feb to 18 Feb, 17 days (aimed clear day 6 Feb, stretched to 17 Feb by 2 later call(s)) | **prize** 6 Feb, 11 Feb, 18 Feb | no: a new storm | shot morning: 6 Feb, 7 Feb, 9 Feb, 11 Feb, 18 Feb; near: 5 Feb, 8 Feb, 10 Feb, 12 Feb, 16 Feb, 17 Feb; not in the file: 14 Feb | closed on 1 of his days (5 Feb to 5 Feb); 5 Feb-6 Feb: DE FACTO whole park: "All roads in Yosemite are closed due to heavy snow and fallen trees" on Tue 5 Feb; all three entrance roads reopened noon Wed 6 Feb. 18-24 in in the valley Mon-Wed; about 50 Half...; prize day reachable |
| 24 Dec 2021 (gefs) | 27 of 31 (87%) | V3 at 6 in 10, P then V3 at 6 in 10 | 24 Dec (today) | **dusting**: 100% of versions with any snow, 35% with 1 in+; middle version 0.9 in on 13.1 mm of water at +1.7 C. Today..+3: dusting, real snow, real snow, real snow | floor snow 1 in (valley 1, Hetch Hetchy 0); water 16.3 mm at valley, valley high 0.6 C; 24 h before: 0 in; 3 in on the ground. Reanalysis: 18.5 mm 8 AM-8 PM, 0.6 mm 8 PM-8 AM | 25 Dec to 29 Dec, 5 days (aimed clear day 28 Dec) | **prize** 26 Dec | no: a new storm | no shot morning; near: 25 Dec | no closure on either list; prize day reachable |
| 5 Nov 2022 (gefs) | 21 of 31 (68%) | V3 at 6 in 10, V3r at 6 in 10, P then V3 at 6 in 10, P or V1 then V3 at 6 in 10 | 5 Nov (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in on 2.1 mm of water at +8.1 C. Today..+3: dry, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 9.7 mm at Hetch Hetchy (valley report missing); 24 h before: 0 in. Reanalysis: 0.2 mm 8 AM-8 PM, 5.3 mm 8 PM-8 AM | 6 Nov to 10 Nov, 5 days (aimed clear day 9 Nov) | **prize** 9 Nov | no: a new storm | shot morning: 9 Nov; near: 10 Nov; not in the file: 6 Nov, 7 Nov, 8 Nov | no closure on either list; prize day reachable |

For comparison, the EARLIER fly-today reading (wet-day start tomorrow, today dry) in this harness, at 9 in 10 (new against the strong rule):

| Decision morning | Count | Fires in | Fly | Forecast for the travel day (decision morning) | What came, travel morning to next morning | Stay | Outcome (strict prize days) | Did the stored 6 in 10 rule (B) fly this storm? | Cameras | Park and roads |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 Feb 2019 (gefs11) | 20 of 21 (95%) | P3 at 9 in 10, P then P3 at 9 in 10 | 1 Feb (today) | **dry**: 43% of versions with any snow, 0% with 1 in+; middle version 0.1 in on 21.6 mm of water at +5.1 C. Today..+3: dry, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 48.5 mm at valley, valley high 12.8 C; 24 h before: 0 in. Reanalysis: 0.9 mm 8 AM-8 PM, 28.9 mm 8 PM-8 AM | 2 Feb to 7 Feb, 6 days (aimed clear day 6 Feb) | **prize** 6 Feb | no: a new storm | shot morning: 6 Feb, 7 Feb; near: 5 Feb | closed on 1 of his days (5 Feb to 5 Feb); 5 Feb-6 Feb: DE FACTO whole park: "All roads in Yosemite are closed due to heavy snow and fallen trees" on Tue 5 Feb; all three entrance roads reopened noon Wed 6 Feb. 18-24 in in the valley Mon-Wed; about 50 Half...; prize day reachable |
| 25 Nov 2019 (gefs11) | 21 of 21 (100%) | P3 at 9 in 10, P then P3 at 9 in 10 | 25 Nov (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, dusting | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 10.6 C; 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 26 Nov to 2 Dec, 7 days (aimed clear day 28 Nov) | **snow no view** | yes, on its own morning | shot morning: 28 Nov, 29 Nov; near: 27 Nov, 30 Nov, 1 Dec | 27 Nov-28 Nov: PARTIAL (big storm, park open): Thanksgiving storm, 26-28 in on the floor in 4 days; Upper Pines, Camp 4, Hodgdon Meadow and Curry Village tent cabins closed at least through Thu night; chains on all... |
| 7 Dec 2022 (gefs) | 31 of 31 (100%) | P3 at 9 in 10, P then P3 at 9 in 10 | 7 Dec (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0 mm at Hetch Hetchy (valley report missing); 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 8 Dec to 13 Dec, 6 days (aimed clear day 12 Dec) | **prize** 12 Dec | yes, on its own morning | shot morning: 12 Dec, 13 Dec; near: 11 Dec | no closure on either list; prize day reachable |
| 3 Mar 2023 (gefs) | 30 of 31 (97%) | P3 at 9 in 10, P then P3 at 9 in 10 | 3 Mar (today) | **dry**: 26% of versions with any snow, 0% with 1 in+; middle version 0.1 in. Today..+3: dry, real snow, real snow, dusting | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0 mm at Hetch Hetchy (valley report missing); 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0.1 mm 8 PM-8 AM | 4 Mar to 8 Mar, 5 days (aimed clear day 7 Mar) | **prize** 7 Mar | yes, on its own morning | shot morning: 6 Mar; near: 7 Mar | **PARK / VALLEY SHUT ON THE TRAVEL DAY: could not have got in**; closed on 6 of his days (3 Mar to 8 Mar); 25 Feb-17 Mar: WHOLE PARK: closed Sat 25 Feb "through 1 Mar", made indefinite 28 Feb (record 40 in on the valley floor, up to 15 ft high up); only administrative traffic by El Portal Road; valley day use sunrise-sun... [covers the travel day]; **no prize day with the park open** |
| 27 Mar 2023 (gefs) | 28 of 31 (90%) | P3 at 9 in 10, P then P3 at 9 in 10 | 27 Mar (today) | **dry**: 3% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, dusting | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 12.2 C; 24 h before: 0 in; 7 in on the ground. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 28 Mar to 3 Apr, 7 days (aimed clear day 30 Mar) | **part** | yes, on its own morning | no shot morning; near: 29 Mar | no closure on either list |

### Stored trips LOST when a variant replaces the stored timing (instead of being added to it)

- big, V1 alone at 9 in 10: loses 2: 27 Feb 2024 (28 of 31, prize); 13 Feb 2026 (29 of 31, prize)
- big, V1t alone at 9 in 10: loses 3: 26 Feb 2018 (21 of 21, prize); 27 Feb 2024 (28 of 31, prize); 13 Feb 2026 (29 of 31, prize)
- big, V1r alone at 9 in 10: loses 2: 27 Feb 2024 (28 of 31, prize); 13 Feb 2026 (29 of 31, prize)
- big, V1 alone at 6 in 10: loses 2: 11 Mar 2018 (13 of 21, prize); 27 Feb 2024 (28 of 31, prize)
- big, V2 alone at 6 in 10: loses 1: 11 Mar 2018 (13 of 21, prize)
- big, V1t alone at 6 in 10: loses 4: 26 Feb 2018 (21 of 21, prize); 11 Mar 2018 (13 of 21, prize); 22 Jan 2021 (19 of 31, prize); 27 Feb 2024 (28 of 31, prize)
- big, V2t alone at 6 in 10: loses 2: 11 Mar 2018 (13 of 21, prize); 22 Jan 2021 (19 of 31, prize)
- big, V1r alone at 6 in 10: loses 5: 11 Mar 2018 (13 of 21, prize); 22 Jan 2021 (19 of 31, prize); 6 Dec 2022 (21 of 31, prize); 27 Feb 2024 (28 of 31, prize); 13 Feb 2026 (29 of 31, prize)
- big, V2r alone at 6 in 10: loses 2: 11 Mar 2018 (13 of 21, prize); 22 Jan 2021 (19 of 31, prize)
- R5, V1 alone at 5 of 5: loses 1: 22 Feb 2004 (5 of 5, prize)
- R5, V1t alone at 5 of 5: loses 3: 17 Dec 2002 (5 of 5, prize); 22 Feb 2004 (5 of 5, prize); 25 Feb 2006 (5 of 5, prize)
- R5, V2t alone at 5 of 5: loses 2: 17 Dec 2002 (5 of 5, prize); 25 Feb 2006 (5 of 5, prize)
- R5, V1r alone at 5 of 5: loses 1: 22 Feb 2004 (5 of 5, prize)
- R5, V1 alone at 3 of 5: loses 6: 28 Dec 2005 (3 of 5, nothing); 15 Dec 2007 (3 of 5, prize); 12 Feb 2011 (4 of 5, prize); 17 Jan 2012 (3 of 5, part); 2 Jan 2016 (3 of 5, prize); 27 Jan 2016 (3 of 5, prize)
- R5, V2 alone at 3 of 5: loses 2: 17 Jan 2012 (3 of 5, part); 27 Jan 2016 (3 of 5, prize)
- R5, V1t alone at 3 of 5: loses 11: 18 Feb 2000 (3 of 5, prize); 28 Dec 2005 (3 of 5, nothing); 18 Mar 2006 (3 of 5, prize); 15 Dec 2007 (3 of 5, prize); 17 Feb 2008 (3 of 5, part); 12 Feb 2011 (4 of 5, prize); 17 Jan 2012 (3 of 5, part); 29 Mar 2014 (3 of 5, prize); 2 Jan 2016 (3 of 5, prize); 27 Jan 2016 (3 of 5, prize); 26 Feb 2018 (3 of 5, prize)
- R5, V2t alone at 3 of 5: loses 6: 18 Feb 2000 (3 of 5, prize); 18 Mar 2006 (3 of 5, prize); 17 Feb 2008 (3 of 5, part); 17 Jan 2012 (3 of 5, part); 29 Mar 2014 (3 of 5, prize); 27 Jan 2016 (3 of 5, prize)
- R5, V1r alone at 3 of 5: loses 10: 22 Feb 2004 (5 of 5, prize); 28 Dec 2005 (3 of 5, nothing); 15 Dec 2007 (3 of 5, prize); 1 Jan 2008 (4 of 5, prize); 17 Feb 2008 (3 of 5, part); 12 Feb 2011 (4 of 5, prize); 17 Jan 2012 (3 of 5, part); 2 Jan 2016 (3 of 5, prize); 27 Jan 2016 (3 of 5, prize); 30 Jan 2019 (4 of 5, prize)
- R5, V2r alone at 3 of 5: loses 4: 17 Feb 2008 (3 of 5, part); 17 Jan 2012 (3 of 5, part); 2 Jan 2016 (3 of 5, prize); 27 Jan 2016 (3 of 5, prize)

## Safety table: every trip, any variant, either set, with snow around the travel day

Listed: 0.1 in+ of floor snow from the travel morning to the next morning, or 1 in+ in the 24 h before, or the report missing. Station reports are read at 8 AM, so "travel morning to next morning" holds the travel day, the evening of arrival and that night together; the reanalysis columns (hourly water at the valley point, not rain or snow) are the only way to place it inside the day.

| Set | Decision morning (count) | Fly | Timing; bars it fires at | Forecast for the travel day | Floor snow in the 24 h before | Floor snow, travel morning to next morning (valley / Hetch Hetchy) | Reanalysis water 8 AM-8 PM / 8 PM-8 AM | Reading | Outcome |
|---|---|---|---|---|---|---|---|---|---|
| R5 | 30 Nov 2001 (5 of 5) | 30 Nov (today) | V3; 5 of 5 | dusting: 100% any snow, 0% 1 in+, middle 0.5 in on 4.6 mm at +1.2 C; today dusting | 0 in | 2 in (2 / 2) | 0 / 2.9 mm | real snow by the next morning, but the reanalysis has under 1 mm of water before 8 PM: probably fell after an evening arrival | prize |
| R5 | 17 Dec 2002 (5 of 5) | 18 Dec (tomorrow) | the stored rule flies this trip; 5 of 5 | dry: 0% any snow, 0% 1 in+, middle 0 in on 0 mm; today real snow | 4 in | 0 in (0 / 0) | 0 / 0 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| R5 | 18 Dec 2002 (5 of 5) | 18 Dec (today) | P3/V3/V3r; 5 of 5 | dry: 0% any snow, 0% 1 in+, middle 0 in on 0 mm; today dry | 4 in | 0 in (0 / 0) | 0 / 0 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| R5 | 31 Mar 2003 (3 of 5) | 31 Mar (today) | P3; 3 of 5 | dry: 0% any snow, 0% 1 in+, middle 0 in on 0 mm; today dry | 0 in | 1 in (1 / 0) | 0 / 0 mm | real snow by the next morning, but the reanalysis has under 1 mm of water before 8 PM: probably fell after an evening arrival | prize |
| R5 | 26 Dec 2003 (3 of 5) | 27 Dec (tomorrow) | the stored rule flies this trip; 3 of 5 | dry: 0% any snow, 0% 1 in+, middle 0 in on 0 mm; today dusting | ? | ? (? / ?) | 0 / 0 mm | report missing: cannot be graded | prize |
| R5 | 29 Dec 2003 (5 of 5) | 30 Dec (tomorrow) | V2; 5 of 5, 3 of 5 | dusting: 100% any snow, 20% 1 in+, middle 0.2 in on 4.6 mm at +2 C; today real snow | 3 in | 0 in (? / 0) | 0 / 0 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| R5 | 30 Dec 2003 (5 of 5) | 30 Dec (today) | V3; 5 of 5, 3 of 5 | dusting: 60% any snow, 0% 1 in+, middle 0.1 in on 1.9 mm at +2.3 C; today dusting | 3 in | 0 in (? / 0) | 0 / 0 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| R5 | 5 Jan 2005 (4 of 5) | 5 Jan (today) | P3; 3 of 5 | dry: 20% any snow, 0% 1 in+, middle 0 in on 0.3 mm at -0.8 C; today dry | 1 in | 0 in (0 / 0) | 0 / 0 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| R5 | 5 Jan 2005 (4 of 5) | 6 Jan (tomorrow) | V1/V1t/V2/V2t; 3 of 5 | dusting: 80% any snow, 0% 1 in+, middle 0.5 in on 20.5 mm at +3.6 C; today dry | 0 in | 4 in (4 / 2) | 0 / 8.9 mm | real snow by the next morning, but the reanalysis has under 1 mm of water before 8 PM: probably fell after an evening arrival | prize |
| R5 | 6 Jan 2005 (4 of 5) | 6 Jan (today) | V3; 3 of 5 | dusting: 100% any snow, 40% 1 in+, middle 1 in on 39.5 mm at +4 C; today dusting | 0 in | 4 in (4 / 2) | 0 / 8.9 mm | real snow by the next morning, but the reanalysis has under 1 mm of water before 8 PM: probably fell after an evening arrival | prize |
| R5 | 10 Mar 2006 (4 of 5) | 11 Mar (tomorrow) | V2; 3 of 5 | dusting: 100% any snow, 0% 1 in+, middle 0.6 in on 3 mm at -6 C; today real snow | 6 in | 0 in (? / 0) | 3.8 / 0 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| R5 | 26 Mar 2006 (4 of 5) | 26 Mar (today) | P3; 3 of 5 | dry: 0% any snow, 0% 1 in+, middle 0 in on 0 mm; today dry | ? | ? (? / ?) | 0 / 0 mm | report missing: cannot be graded | prize |
| R5 | 26 Mar 2006 (4 of 5) | 27 Mar (tomorrow) | V1/V1t/V2/V2t; 3 of 5 | dusting: 60% any snow, 0% 1 in+, middle 0.2 in on 8.2 mm at +3.8 C; today dry | ? | ? (? / ?) | 1.9 / 20.3 mm | report missing: cannot be graded | prize |
| R5 | 27 Mar 2006 (3 of 5) | 27 Mar (today) | V3; 3 of 5 | dusting: 100% any snow, 0% 1 in+, middle 0.3 in on 24.8 mm at +4.3 C; today dusting | ? | ? (? / ?) | 1.9 / 20.3 mm | report missing: cannot be graded | prize |
| R5 | 17 Dec 2007 (3 of 5) | 17 Dec (today) | V3; 3 of 5 | dusting: 100% any snow, 20% 1 in+, middle 0.9 in on 19.7 mm at +2.3 C; today dusting | 0 in | 3 in (3 / 0) | 2.5 / 9.4 mm | **NOT in first (probably): real snow, with water falling before 8 PM** | prize |
| R5 | 23 Jan 2008 (5 of 5) | 24 Jan (tomorrow) | V1/V2; 5 of 5, 3 of 5 | dusting: 100% any snow, 40% 1 in+, middle 0.7 in on 3.7 mm at -2.3 C; today real snow | 4 in | 0.5 in (? / 0.5) | 7 / 4.1 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | part |
| R5 | 28 Jan 2008 (4 of 5) | 28 Jan (today) | V3; 3 of 5 | dusting: 100% any snow, 0% 1 in+, middle 0.6 in on 2.9 mm at -4.8 C; today dusting | 4 in | 1 in (? / 1) | 3.5 / 0 mm | **NOT in first: storm under way, and real snow on the travel day** | prize |
| R5 | 1 Feb 2008 (4 of 5) | 1 Feb (today) | P3/V3r; 3 of 5 | dry: 40% any snow, 0% 1 in+, middle 0.1 in on 0.3 mm; today dry | 4 in | 0 in (? / 0) | 0 / 0 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| R5 | 11 Dec 2008 (4 of 5) | 12 Dec (tomorrow) | V2/V2t; 3 of 5 | dusting: 100% any snow, 40% 1 in+, middle 0.5 in on 3.2 mm at -0.5 C; today dry | 0 in | 0.5 in (? / 0.5) | 0 / 3.5 mm | a dusting (under 1 in) | prize |
| R5 | 12 Dec 2008 (3 of 5) | 13 Dec (tomorrow) | V1/V1t; 3 of 5 | dusting: 100% any snow, 0% 1 in+, middle 0.8 in on 3.8 mm at -4.2 C; today dusting | 0.5 in | 5.6 in (5.6 / 4) | 2.9 / 0 mm | **NOT in first (probably): real snow, with water falling before 8 PM** | prize |
| R5 | 13 Dec 2008 (3 of 5) | 13 Dec (today) | V3; 3 of 5 | dusting: 100% any snow, 40% 1 in+, middle 0.7 in on 3.6 mm at -4.8 C; today dusting | 0.5 in | 5.6 in (5.6 / 4) | 2.9 / 0 mm | **NOT in first (probably): real snow, with water falling before 8 PM** | prize |
| R5 | 11 Feb 2009 (5 of 5) | 11 Feb (today) | V3; 5 of 5, 3 of 5 | dusting: 100% any snow, 40% 1 in+, middle 1 in on 4.8 mm at -4.9 C; today dusting | 3.5 in | 5 in (5 / 5) | 3.7 / 8 mm | **NOT in first: storm under way, and real snow on the travel day** | prize |
| R5 | 13 Feb 2009 (4 of 5) | 14 Feb (tomorrow) | V1/V2; 3 of 5 | dusting: 100% any snow, 40% 1 in+, middle 1 in on 6.4 mm at -0.7 C; today real snow | 1 in | 0 in (? / 0) | 0 / 0 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| R5 | 18 Mar 2011 (3 of 5) | 19 Mar (tomorrow) | V1/V2; 3 of 5 | dusting: 100% any snow, 0% 1 in+, middle 0.8 in on 7.2 mm at +0.9 C; today real snow | 3 in | 15 in (15 / ?) | 5.8 / 34 mm | **NOT in first: storm under way, and real snow on the travel day** | part |
| R5 | 27 Feb 2012 (3 of 5) | 28 Feb (tomorrow) | V1/V2; 3 of 5 | dusting: 80% any snow, 40% 1 in+, middle 0.8 in on 5.2 mm at -0.8 C; today real snow | 0 in | 1 in (1 / 2) | 0 / 1.5 mm | real snow by the next morning, but the reanalysis has under 1 mm of water before 8 PM: probably fell after an evening arrival | part |
| R5 | 29 Mar 2014 (3 of 5) | 30 Mar (tomorrow) | the stored rule flies this trip; 3 of 5 | dry: 0% any snow, 0% 1 in+, middle 0 in on 0.7 mm at +2.1 C; today real snow | 1 in | 0 in (0 / 0) | 0 / 0 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| R5 | 10 Dec 2015 (5 of 5) | 11 Dec (tomorrow) | V2/V2r; 5 of 5, 3 of 5 | dry: 20% any snow, 0% 1 in+, middle 0.1 in on 0.6 mm at +1.7 C; today real snow | 2.2 in | 0 in (0 / 0) | 3.7 / 0 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| R5 | 22 Dec 2015 (4 of 5) | 23 Dec (tomorrow) | the stored rule flies this trip; 3 of 5 | dry: 40% any snow, 0% 1 in+, middle 0 in on 0.1 mm at -3.4 C; today rain | 0 in | 0.1 in (0.1 / 1) | 0 / 0.3 mm | a dusting (under 1 in) | prize |
| R5 | 25 Feb 2018 (5 of 5) | 26 Feb (tomorrow) | V2/V2t; 5 of 5, 3 of 5 | dusting: 100% any snow, 40% 1 in+, middle 1 in on 6.1 mm at -1.4 C; today dry | 0 in | 0.5 in (0.5 / 1) | 5.9 / 3.2 mm | a dusting (under 1 in) | prize |
| R5 | 28 Feb 2018 (5 of 5) | 28 Feb (today) | V3; 5 of 5, 3 of 5 | dusting: 100% any snow, 40% 1 in+, middle 1 in on 14.2 mm at +1.4 C; today dusting | 0 in | 1.6 in (1.6 / 0.5) | 0.1 / 5.7 mm | real snow by the next morning, but the reanalysis has under 1 mm of water before 8 PM: probably fell after an evening arrival | prize |
| R5 | 9 Feb 2019 (5 of 5) | 10 Feb (tomorrow) | V2; 5 of 5 | dusting: 100% any snow, 0% 1 in+, middle 0.3 in on 1.3 mm at -6.3 C; today real snow | 14 in | 1.5 in (1.5 / 0.5) | 14.8 / 0 mm | **NOT in first: storm under way, and real snow on the travel day** | prize |
| big | 25 Feb 2018 (20 of 21) | 26 Feb (tomorrow) | V2/V2t; 9 in 10, 6 in 10 | dusting: 100% any snow, 10% 1 in+, middle 0.7 in on 1.9 mm at -2.1 C; today dry | 0 in | 0.5 in (0.5 / 1) | 5.9 / 3.2 mm | a dusting (under 1 in) | prize |
| big | 9 Feb 2019 (16 of 21) | 10 Feb (tomorrow) | V2; 6 in 10 | dusting: 86% any snow, 5% 1 in+, middle 0.2 in on 0.6 mm at -6.2 C; today real snow | 14 in | 1.5 in (1.5 / 0.5) | 14.8 / 0 mm | **NOT in first: storm under way, and real snow on the travel day** | prize |
| big | 24 Jan 2021 (20 of 31) | 25 Jan (tomorrow) | V1/V2; 6 in 10 | dusting: 100% any snow, 10% 1 in+, middle 0.6 in on 3.1 mm at -4.2 C; today real snow | 1 in | 0 in (0 / 0.5) | 2.9 / 1.4 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| big | 25 Jan 2021 (26 of 31) | 25 Jan (today) | V3; 6 in 10 | dusting: 100% any snow, 6% 1 in+, middle 0.7 in on 3.3 mm at -3 C; today dusting | 1 in | 0 in (0 / 0.5) | 2.9 / 1.4 mm | **arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day) | prize |
| big | 24 Dec 2021 (27 of 31) | 24 Dec (today) | V3; 6 in 10 | dusting: 100% any snow, 35% 1 in+, middle 0.9 in on 13.1 mm at +1.7 C; today dusting | 0 in | 1 in (1 / 0) | 18.5 / 0.6 mm | **NOT in first (probably): real snow, with water falling before 8 PM** | prize |

Distinct trips of the new timings in this list (the stored rule's own trips left out; a trip is counted once whatever number of variants or bars fly it), by reading:

- big forecasts: dusting 1, fresh snow before 2, not in first 2
- 5-version set: dusting 2, fresh snow before 9, not in first 7, overnight after arrival 6, ungraded 3

### The same question counted over mornings, not trips (`s3_travel_days.py`)

| Set, bar, variant | Mornings the variant would fly and the stored timing would not | Forecast class of the travel day | 1 in+ on the travel day (to the next morning) | Any snow | Most | 1 in+ in the 24 h before |
|---|---|---|---|---|---|---|
| big, 9 in 10, V1 | 1 (1 graded) | 1 dusting | 0 | 0 | 0.0 in | 0 |
| big, 9 in 10, V2 | 3 (3 graded) | 2 dusting, 1 dry | 0 | 1 | 0.5 in | 0 |
| big, 9 in 10, V3 | 5 (5 graded) | 4 dusting, 1 rain | 0 | 0 | 0.0 in | 0 |
| big, 6 in 10, V1 | 7 (7 graded) | 7 dusting | 1 | 1 | 1.0 in | 1 |
| big, 6 in 10, V2 | 15 (15 graded) | 11 dusting, 4 dry | 2 | 3 | 1.5 in | 2 |
| big, 6 in 10, V3 | 10 (10 graded) | 8 dusting, 2 rain | 1 | 1 | 1.0 in | 1 |
| R5, 5 of 5, V1 | 7 (7 graded) | 1 rain, 6 dusting | 0 | 1 | 0.5 in | 1 |
| R5, 5 of 5, V2 | 15 (15 graded) | 2 rain, 4 dry, 9 dusting | 1 | 3 | 1.5 in | 4 |
| R5, 5 of 5, V3 | 7 (7 graded) | 6 dusting, 1 rain | 3 | 3 | 5.0 in | 2 |
| R5, 3 of 5, V1 | 33 (32 graded) | 5 rain, 28 dusting | 6 | 7 | 15.0 in | 6 |
| R5, 3 of 5, V2 | 58 (57 graded) | 9 rain, 38 dusting, 11 dry | 7 | 10 | 15.0 in | 12 |
| R5, 3 of 5, V3 | 24 (23 graded) | 20 dusting, 4 rain | 7 | 7 | 5.6 in | 4 |

### Added after looking (a lead, not a test): a forecast "dusting" day by how warm the forecast is

Days with 1 in+ on the floor, of the days the forecast made the morning before classed as a dusting; split by the middle version's water-weighted 850 hPa temperature for that day. "all" adds the three sets; the 21-version and 5-version sets overlap in 2017-2019, so the days are not all separate.

| Forecast set | colder than 0 C | 0 to +2 C | +2 to +4 C | +4 C or warmer | under 1 mm of water |
|---|---|---|---|---|---|
| gefs | 1 of 19 (most 2.5 in) | 3 of 29 (most 5.0 in) | 2 of 44 (most 3.0 in) | 1 of 17 (most 2.8 in) | - |
| gefs11 | 10 of 28 (most 8.5 in) | 1 of 9 (most 2.0 in) | 0 of 24 (most 0.0 in) | 0 of 14 (most 0.5 in) | 0 of 1 (most 0.5 in) |
| reforecast | 29 of 117 (most 8.5 in) | 13 of 82 (most 15.0 in) | 5 of 132 (most 4.0 in) | 1 of 73 (most 2.0 in) | 1 of 4 (most 10.0 in) |
| all | 40 of 164 (most 8.5 in) | 17 of 120 (most 15.0 in) | 7 of 200 (most 4.0 in) | 2 of 104 (most 2.8 in) | 1 of 5 (most 10.0 in) |

## The seven rain-led storms, morning by morning (`s2_storms.py`, `out_s2_storms.txt`)

| Storm (strict prize day) | Mornings on which a flight tomorrow still beats the real snow (V1 or V2 timing works): count | Mornings on which only a flight today does (V3): count | First morning at 6 in 10 | First morning at 9 in 10 | Stored timing ever workable at 6 in 10? |
|---|---|---|---|---|---|
| 11-13 Jan 2017 (13 Jan) | 6 Jan 12 of 21 (57%) [V2 only]; 7 Jan 9 of 21 (43%) | 8 Jan 21 of 21 (100%) (today dusting) | 8 Jan 21 of 21 (100%): real snow starts in 1 day(s); timing that works: V3 | 8 Jan 21 of 21 (100%): real snow starts in 1 day(s); timing that works: V3 | no |
| 1-2 Dec 2018 (2 Dec) | 26 Nov 10 of 21 (48%) [V2 only]; 27 Nov 13 of 21 (62%) | 28 Nov 15 of 21 (71%) (today dusting); 30 Nov 0 of 21 (0%) (today dusting) | 27 Nov 13 of 21 (62%): real snow starts in 2 day(s); timing that works: V1, V2, P3 | never | no |
| 15-18 Feb 2019 (18 Feb) | 12 Feb 10 of 21 (48%) | 13 Feb 18 of 21 (86%) (today rain) | 13 Feb 18 of 21 (86%): real snow starts in 1 day(s); timing that works: V3, V3r | 15 Feb 20 of 21 (95%): real snow falling today; timing that works: none | no |
| 25-30 Dec 2021 (26 Dec) | 22 Dec 19 of 31 (61%); 23 Dec 20 of 31 (65%) | 24 Dec 16 of 31 (52%) (today dusting) | 22 Dec 19 of 31 (61%): real snow starts in 2 day(s); timing that works: V1, V2 | never | no |
| 25-30 Dec 2021 (30 Dec) | 22 Dec 6 of 31 (19%); 23 Dec 13 of 31 (42%) | 24 Dec 20 of 31 (65%) (today dusting) | 24 Dec 20 of 31 (65%): real snow starts in 1 day(s); timing that works: V3 | 25 Dec 28 of 31 (90%): real snow falling today; timing that works: none | no |
| Nov 2022 (9 Nov) | 4 Nov 17 of 31 (55%) [V2 only] | 5 Nov 21 of 31 (68%) (today dry); 6 Nov 29 of 31 (94%) (today dusting) | 3 Nov 22 of 31 (71%): real snow starts in 4 day(s); timing that works: none | 6 Nov 29 of 31 (94%): real snow starts in 1 day(s); timing that works: V3 | no |
| 15-19 Jan 2023 (17 Jan) | 11 Jan 10 of 31 (32%) [V2 only]; 12 Jan 13 of 31 (42%) | 13 Jan 14 of 31 (45%) (today dusting); 15 Jan 1 of 31 (3%) (today dusting) | 14 Jan 29 of 31 (94%): real snow falling today; timing that works: none | 14 Jan 29 of 31 (94%): real snow falling today; timing that works: none | no |
| 15-19 Jan 2023 (20 Jan) | 12 Jan 12 of 31 (39%); 16 Jan 5 of 31 (16%) | 17 Jan 0 of 31 (0%) (today dry) | never | never | no |
| Feb 2024 (8 Feb) | 3 Feb 5 of 31 (16%); 5 Feb 1 of 31 (3%) | none | never | never | no |
| Feb 2024 (21 Feb) | 15 Feb 10 of 31 (32%) [V2 only]; 18 Feb 0 of 31 (0%) | none | never | never | no |

## The 5-version set (reforecast, winters 2000-2019, 20 winters), target day 3-8 days ahead

### Bar 5 of 5 (stands in for 9 in 10)

| Variant | Trips | Prize on paper | Park open | Wasted: nothing / snow no view / part | Days on site a trip | In before the real snow (reports) | 1 in+ travel morning to next morning | Any snow then | 1 in+ in the 24 h before | Park shut on the travel day | New vs strong (prizes) | New vs B (prizes) | Stored trips lost | 2000-09 prize/trips | 2010-19 prize/trips | Cameras: trips with a shot morning / trips with any graded day | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **P**: Stored rule | 5 | 5 | 5 (no closure list before 2011) | 0 / 0 / 0 | 5.2 | 3 of 5 | 0 | 0 | 1 | 0 | 0 (0) | 0 (0) | 0 | 5/5 | 0/0 | 2 / 2 | under 10 trips |
| **V1**: V1 alone | 10 | 7 | 7 (no closure list before 2011) | 1 / 0 / 2 | 5.8 | 6 of 10 | 0 | 1 | 2 | 0 | 6 (3) | 3 (1) | 1 | 6/9 | 1/1 | 3 / 5 |  |
| **V2**: V2 alone | 18 | 15 | 15 (no closure list before 2011) | 1 / 0 / 2 | 5.6 | 11 of 18 | 1 | 3 | 5 | 0 | 13 (10) | 5 (3) | 0 | 10/13 | 5/5 | 8 / 10 |  |
| **P or V1**: Stored OR V1 | 11 | 8 | 8 (no closure list before 2011) | 1 / 0 / 2 | 5.9 | 7 of 11 | 0 | 1 | 2 | 0 | 6 (3) | 3 (1) | 0 | 7/10 | 1/1 | 3 / 5 |  |
| **P or V2**: Stored OR V2 | 18 | 15 | 15 (no closure list before 2011) | 1 / 0 / 2 | 5.9 | 11 of 18 | 1 | 3 | 5 | 0 | 13 (10) | 5 (3) | 0 | 10/13 | 5/5 | 8 / 10 |  |
| **V1t**: V1t alone (added after) | 6 | 4 | 4 (no closure list before 2011) | 1 / 1 / 0 | 5.5 | 3 of 6 | 0 | 0 | 0 | 0 | 4 (2) | 3 (1) | 3 | 3/5 | 1/1 | 3 / 3 | under 10 trips |
| **V2t**: V2t alone (added after) | 11 | 9 | 9 (no closure list before 2011) | 1 / 1 / 0 | 5.9 | 8 of 11 | 0 | 1 | 0 | 0 | 8 (6) | 4 (2) | 2 | 6/8 | 3/3 | 6 / 6 |  |
| **P or V1t**: Stored OR V1t (added after) | 9 | 7 | 7 (no closure list before 2011) | 1 / 1 / 0 | 5.3 | 5 of 9 | 0 | 0 | 1 | 0 | 4 (2) | 3 (1) | 0 | 6/8 | 1/1 | 3 / 3 | under 10 trips |
| **P or V2t**: Stored OR V2t (added after) | 13 | 11 | 11 (no closure list before 2011) | 1 / 1 / 0 | 6.0 | 9 of 13 | 0 | 1 | 1 | 0 | 8 (6) | 4 (2) | 0 | 8/10 | 3/3 | 6 / 6 |  |
| **V1r**: V1r alone (rain only) | 5 | 5 | 5 (no closure list before 2011) | 0 / 0 / 0 | 5.2 | 3 of 5 | 0 | 0 | 1 | 0 | 1 (1) | 0 (0) | 1 | 5/5 | 0/0 | 2 / 2 | under 10 trips |
| **V2r**: V2r alone (rain only) | 10 | 10 | 10 (no closure list before 2011) | 0 / 0 / 0 | 5.6 | 7 of 10 | 0 | 0 | 2 | 0 | 5 (5) | 2 (2) | 0 | 8/8 | 2/2 | 5 / 5 |  |
| **P or V1r**: Stored OR V1r | 6 | 6 | 6 (no closure list before 2011) | 0 / 0 / 0 | 5.5 | 4 of 6 | 0 | 0 | 1 | 0 | 1 (1) | 0 (0) | 0 | 6/6 | 0/0 | 2 / 2 | under 10 trips |
| **P or V2r**: Stored OR V2r | 10 | 10 | 10 (no closure list before 2011) | 0 / 0 / 0 | 6.1 | 7 of 10 | 0 | 0 | 2 | 0 | 5 (5) | 2 (2) | 0 | 8/8 | 2/2 | 5 / 5 |  |
| **V3**: V3 alone (fly today) | 19 | 18 | 18 (no closure list before 2011) | 0 / 0 / 1 | 5.1 | 14 of 19 | 3 | 3 | 3 | 0 | 15 (14) | 3 (3) | 1 | 10/11 | 8/8 | 12 / 14 | 19 fly-today |
| **V3r**: V3r alone (fly today, rain only) | 13 | 13 | 13 (no closure list before 2011) | 0 / 0 / 0 | 5.0 | 12 of 13 | 0 | 0 | 1 | 0 | 10 (10) | 2 (2) | 2 | 6/6 | 7/7 | 9 / 10 | 13 fly-today |
| **P3**: Earlier fly-today reading alone | 13 | 12 | 12 (no closure list before 2011) | 1 / 0 / 0 | 5.3 | 12 of 13 | 0 | 0 | 1 | 0 | 10 (9) | 2 (1) | 2 | 6/7 | 6/6 | 8 / 9 | 13 fly-today |
| **P then V3**: Stored, then V3 fly-today | 20 | 19 | 19 (no closure list before 2011) | 0 / 0 / 1 | 5.3 | 14 of 20 | 3 | 3 | 3 | 0 | 15 (14) | 3 (3) | 0 | 11/12 | 8/8 | 12 / 14 | 15 fly-today |
| **P then P3**: Stored, then the earlier fly-today | 15 | 14 | 14 (no closure list before 2011) | 1 / 0 / 0 | 5.5 | 13 of 15 | 0 | 0 | 1 | 0 | 10 (9) | 2 (1) | 0 | 8/9 | 6/6 | 9 / 10 | 10 fly-today |
| **P or V1 then V3**: Stored OR V1, then V3 | 24 | 21 | 21 (no closure list before 2011) | 1 / 0 / 2 | 5.5 | 16 of 24 | 3 | 4 | 4 | 0 | 19 (16) | 6 (4) | 0 | 13/16 | 8/8 | 12 / 15 | 13 fly-today |
| **P or V1r then V3r**: Stored OR V1r, then V3r | 16 | 16 | 16 (no closure list before 2011) | 0 / 0 / 0 | 5.4 | 14 of 16 | 0 | 0 | 1 | 0 | 11 (11) | 2 (2) | 0 | 9/9 | 7/7 | 10 / 11 | 10 fly-today |

### Bar 3 of 5 (stands in for 6 in 10)

| Variant | Trips | Prize on paper | Park open | Wasted: nothing / snow no view / part | Days on site a trip | In before the real snow (reports) | 1 in+ travel morning to next morning | Any snow then | 1 in+ in the 24 h before | Park shut on the travel day | New vs strong (prizes) | New vs B (prizes) | Stored trips lost | 2000-09 prize/trips | 2010-19 prize/trips | Cameras: trips with a shot morning / trips with any graded day | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **P**: Stored rule | 38 | 30 | 30 (no closure list before 2011) | 3 / 2 / 3 | 6.2 | 34 of 38 (1 unknown) | 0 | 1 | 1 | 0 | 33 (25) | 0 (0) | 0 | 17/20 | 13/18 | 21 / 25 | 1 ungraded |
| **V1**: V1 alone | 48 | 35 | 35 (no closure list before 2011) | 3 / 2 / 8 | 5.8 | 37 of 48 (1 unknown) | 4 | 6 | 4 | 0 | 43 (30) | 17 (10) | 6 | 24/29 | 11/19 | 20 / 30 | 1 ungraded |
| **V2**: V2 alone | 55 | 39 | 39 (no closure list before 2011) | 6 / 2 / 8 | 6.3 | 44 of 55 (1 unknown) | 3 | 6 | 7 | 0 | 50 (34) | 19 (10) | 2 | 25/32 | 14/23 | 23 / 33 | 1 ungraded |
| **P or V1**: Stored OR V1 | 55 | 40 | 40 (no closure list before 2011) | 4 / 2 / 9 | 6.3 | 44 of 55 (1 unknown) | 4 | 6 | 4 | 0 | 50 (35) | 17 (10) | 0 | 25/31 | 15/24 | 25 / 36 | 1 ungraded |
| **P or V2**: Stored OR V2 | 56 | 39 | 39 (no closure list before 2011) | 6 / 2 / 9 | 6.9 | 46 of 56 (1 unknown) | 3 | 6 | 6 | 0 | 51 (34) | 19 (10) | 0 | 24/31 | 15/25 | 24 / 35 | 1 ungraded |
| **V1t**: V1t alone (added after) | 40 | 30 | 30 (no closure list before 2011) | 3 / 3 / 4 | 5.5 | 34 of 40 (1 unknown) | 2 | 3 | 0 | 0 | 35 (25) | 14 (9) | 11 | 21/25 | 9/15 | 17 / 23 | 1 ungraded |
| **V2t**: V2t alone (added after) | 47 | 34 | 34 (no closure list before 2011) | 6 / 3 / 4 | 6.1 | 42 of 47 (1 unknown) | 1 | 3 | 0 | 0 | 42 (29) | 16 (9) | 6 | 22/28 | 12/19 | 21 / 27 | 1 ungraded |
| **P or V1t**: Stored OR V1t (added after) | 52 | 39 | 39 (no closure list before 2011) | 4 / 3 / 6 | 6.2 | 44 of 52 (1 unknown) | 2 | 3 | 1 | 0 | 47 (34) | 14 (9) | 0 | 24/30 | 15/22 | 24 / 32 | 1 ungraded |
| **P or V2t**: Stored OR V2t (added after) | 53 | 38 | 38 (no closure list before 2011) | 6 / 3 / 6 | 6.8 | 46 of 53 (1 unknown) | 1 | 3 | 1 | 0 | 48 (33) | 16 (9) | 0 | 24/31 | 14/22 | 23 / 31 | 1 ungraded |
| **V1r**: V1r alone (rain only) | 29 | 24 | 24 (no closure list before 2011) | 2 / 2 / 1 | 5.2 | 26 of 29 | 0 | 1 | 1 | 0 | 25 (20) | 1 (1) | 10 | 14/15 | 10/14 | 16 / 18 | 1 ungraded |
| **V2r**: V2r alone (rain only) | 41 | 32 | 32 (no closure list before 2011) | 5 / 2 / 2 | 5.8 | 37 of 41 | 0 | 0 | 2 | 0 | 36 (27) | 8 (5) | 4 | 20/23 | 12/18 | 21 / 24 | 1 ungraded |
| **P or V1r**: Stored OR V1r | 39 | 31 | 31 (no closure list before 2011) | 3 / 2 / 3 | 6.3 | 36 of 39 | 0 | 1 | 1 | 0 | 34 (26) | 1 (1) | 0 | 17/20 | 14/19 | 22 / 26 | 1 ungraded |
| **P or V2r**: Stored OR V2r | 45 | 34 | 34 (no closure list before 2011) | 5 / 2 / 4 | 6.6 | 41 of 45 | 0 | 0 | 2 | 0 | 40 (29) | 8 (5) | 0 | 20/24 | 14/21 | 23 / 28 | 1 ungraded |
| **V3**: V3 alone (fly today) | 36 | 31 | 31 (no closure list before 2011) | 2 / 0 / 3 | 5.8 | 26 of 36 (1 unknown) | 6 | 6 | 3 | 0 | 32 (27) | 17 (14) | 18 | 19/22 | 12/14 | 20 / 24 | 1 ungraded; 36 fly-today |
| **V3r**: V3r alone (fly today, rain only) | 21 | 20 | 20 (no closure list before 2011) | 1 / 0 / 0 | 5.7 | 19 of 21 | 0 | 0 | 1 | 0 | 17 (16) | 7 (7) | 23 | 11/12 | 9/9 | 13 / 14 | 1 ungraded; 21 fly-today |
| **P3**: Earlier fly-today reading alone | 35 | 30 | 30 (no closure list before 2011) | 3 / 1 / 1 | 6.6 | 30 of 35 (1 unknown) | 1 | 1 | 2 | 0 | 31 (26) | 17 (13) | 19 | 19/22 | 11/13 | 17 / 21 | 1 ungraded; 35 fly-today |
| **P then V3**: Stored, then V3 fly-today | 52 | 41 | 41 (no closure list before 2011) | 4 / 2 / 5 | 6.6 | 43 of 52 (2 unknown) | 3 | 4 | 2 | 0 | 47 (36) | 15 (12) | 0 | 25/29 | 16/23 | 27 / 33 | 2 ungraded; 16 fly-today |
| **P then P3**: Stored, then the earlier fly-today | 54 | 42 | 42 (no closure list before 2011) | 5 / 3 / 4 | 6.7 | 47 of 54 (1 unknown) | 1 | 2 | 3 | 0 | 49 (37) | 17 (13) | 0 | 26/31 | 16/23 | 27 / 34 | 2 ungraded; 19 fly-today |
| **P or V1 then V3**: Stored OR V1, then V3 | 59 | 44 | 44 (no closure list before 2011) | 5 / 2 / 8 | 6.7 | 49 of 59 (1 unknown) | 4 | 6 | 3 | 0 | 54 (39) | 22 (15) | 0 | 27/33 | 17/26 | 28 / 38 | 2 ungraded; 6 fly-today |
| **P or V1r then V3r**: Stored OR V1r, then V3r | 44 | 36 | 36 (no closure list before 2011) | 3 / 2 / 3 | 6.6 | 40 of 44 | 0 | 1 | 2 | 0 | 39 (31) | 7 (7) | 0 | 21/24 | 15/20 | 25 / 29 | 2 ungraded; 7 fly-today |

### New trips on the 5-version set, fly tomorrow, at 5 of 5 (new against the stored 5 of 5 rule)

| Decision morning | Count | Fires in | Fly | Forecast for the travel day (decision morning) | What came, travel morning to next morning | Stay | Outcome (strict prize days) | Did the stored 6 in 10 rule (B) fly this storm? | Cameras | Park and roads |
|---|---|---|---|---|---|---|---|---|---|---|
| 20 Feb 2000 (reforecast) | 5 of 5 (100%) | V1 at 5 of 5, V2 at 5 of 5, P or V1 at 5 of 5, P or V2 at 5 of 5, V1r at 5 of 5, V2r at 5 of 5 | 21 Feb (tomorrow) | **rain**: 20% of versions with any snow, 0% with 1 in+; middle version 0.1 in on 1.7 mm of water at +2.4 C. Today..+3: real snow, rain, real snow, real snow | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 9.4 C; 24 h before: 0 in. Reanalysis: 0.2 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 22 Feb to 28 Feb, 7 days (aimed clear day 25 Feb) | **prize** 28 Feb | yes, on its own morning | no day of the stay is in the camera file (7 days) | no closure on either list; prize day reachable |
| 23 Jan 2002 (reforecast) | 5 of 5 (100%) | V2 at 5 of 5, P or V2 at 5 of 5, V2t at 5 of 5, V2r at 5 of 5 | 24 Jan (tomorrow) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, dry, dry, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0 mm at Hetch Hetchy (valley report missing), valley high 10.6 C; 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 25 Jan to 30 Jan, 6 days (aimed clear day 29 Jan) | **prize** 29 Jan | no: a new storm | no day of the stay is in the camera file (6 days) | no closure on either list; prize day reachable |
| 29 Dec 2003 (reforecast) | 5 of 5 (100%) | V2 at 5 of 5, P or V2 at 5 of 5 | 30 Dec (tomorrow) | **dusting**: 100% of versions with any snow, 20% with 1 in+; middle version 0.2 in on 4.6 mm of water at +2 C. Today..+3: real snow, dusting, dusting, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0.8 mm at valley, valley high 4.4 C; 24 h before: 3 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 31 Dec to 3 Jan, 4 days (aimed clear day 2 Jan) | **prize** 3 Jan | yes, on its own morning | no day of the stay is in the camera file (4 days) | no closure on either list; prize day reachable |
| 17 Feb 2005 (reforecast) | 5 of 5 (100%) | V1 at 5 of 5, V2 at 5 of 5, P or V1 at 5 of 5, P or V2 at 5 of 5, V1t at 5 of 5, V2t at 5 of 5 | 18 Feb (tomorrow) | **dusting**: 80% of versions with any snow, 0% with 1 in+; middle version 0.3 in on 12.8 mm of water at +4.2 C. Today..+3: dry, dusting, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 7.6 mm at valley, valley high 5.6 C; 24 h before: 0 in. Reanalysis: 11.1 mm 8 AM-8 PM, 0.2 mm 8 PM-8 AM | 19 Feb to 25 Feb, 7 days (aimed clear day 21 Feb) | **nothing** | no: a new storm | no day of the stay is in the camera file (7 days) | no closure on either list |
| 11 Mar 2006 (reforecast) | 5 of 5 (100%) | V1 at 5 of 5, V2 at 5 of 5, P or V1 at 5 of 5, P or V2 at 5 of 5, V1t at 5 of 5, V2t at 5 of 5 | 12 Mar (tomorrow) | **dusting**: 100% of versions with any snow, 0% with 1 in+; middle version 0.7 in on 3.6 mm of water at -3.9 C. Today..+3: dusting, dusting, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 1.5 mm at Hetch Hetchy (valley report missing), valley high 1.7 C; 24 h before: 0 in; 4 in on the ground. Reanalysis: 1.1 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 13 Mar to 16 Mar, 4 days (aimed clear day 15 Mar) | **prize** 15 Mar | no: a new storm | no day of the stay is in the camera file (4 days) | no closure on either list; prize day reachable |
| 31 Dec 2007 (reforecast) | 5 of 5 (100%) | V2 at 5 of 5, P or V2 at 5 of 5, V2t at 5 of 5, V2r at 5 of 5 | 1 Jan (tomorrow) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, dry, dry, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0 mm at Hetch Hetchy (valley report missing); 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 2 Jan to 8 Jan, 7 days (aimed clear day 7 Jan) | **prize** 7 Jan | yes, on its own morning | shot morning: 6 Jan, 7 Jan; near: 2 Jan, 5 Jan, 8 Jan | no closure on either list; prize day reachable |
| 23 Jan 2008 (reforecast) | 5 of 5 (100%) | V1 at 5 of 5, V2 at 5 of 5, P or V1 at 5 of 5, P or V2 at 5 of 5 | 24 Jan (tomorrow) | **dusting**: 100% of versions with any snow, 40% with 1 in+; middle version 0.7 in on 3.7 mm of water at -2.3 C. Today..+3: real snow, dusting, real snow, real snow | floor snow 0.5 in (valley ?, Hetch Hetchy 0.5); water 1 mm at Hetch Hetchy (valley report missing), valley high 1.1 C; 24 h before: 4 in. Reanalysis: 7 mm 8 AM-8 PM, 4.1 mm 8 PM-8 AM | 25 Jan to 1 Feb, 8 days (aimed clear day 28 Jan) | **part** | no: a new storm | no shot morning; near: 26 Jan; not in the file: 25 Jan, 27 Jan, 28 Jan, 29 Jan, 30 Jan, 31 Jan, 1 Feb | no closure on either list |
| 25 Jan 2008 (reforecast) | 5 of 5 (100%) | V1t at 5 of 5, V2t at 5 of 5 | 26 Jan (tomorrow) | **dusting**: 100% of versions with any snow, 40% with 1 in+; middle version 1 in on 29.5 mm of water at +3.3 C. Today..+3: dusting, dusting, real snow, dusting | floor snow 0 in (valley ?, Hetch Hetchy 0); water 22.1 mm at Hetch Hetchy (valley report missing), valley high 8.3 C; 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 13.3 mm 8 PM-8 AM | 27 Jan to 1 Feb, 6 days (aimed clear day 28 Jan) | **snow no view** | no: a new storm | no day of the stay is in the camera file (6 days) | no closure on either list |
| 19 Feb 2008 (reforecast) | 5 of 5 (100%) | V1 at 5 of 5, V2 at 5 of 5, P or V1 at 5 of 5, P or V2 at 5 of 5 | 20 Feb (tomorrow) | **dusting**: 100% of versions with any snow, 40% with 1 in+; middle version 0.9 in on 5.9 mm of water at +0.1 C. Today..+3: real snow, dusting, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0 mm at Hetch Hetchy (valley report missing); 24 h before: 0.5 in. Reanalysis: 5.1 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 21 Feb to 28 Feb, 8 days (aimed clear day 24 Feb) | **part** | yes, on its own morning | no shot morning; near: 23 Feb, 25 Feb, 26 Feb, 27 Feb, 28 Feb | no closure on either list |
| 13 Mar 2012 (reforecast) | 5 of 5 (100%) | V2 at 5 of 5, P or V2 at 5 of 5, V2t at 5 of 5, V2r at 5 of 5 | 14 Mar (tomorrow) | **rain**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in on 5.2 mm of water at +5.9 C. Today..+3: dusting, rain, dry, real snow | floor snow 0 in (valley 0, Hetch Hetchy 0); water 3 mm at valley, valley high 11.7 C; 24 h before: 0 in. Reanalysis: 2.7 mm 8 AM-8 PM, 0.1 mm 8 PM-8 AM | 15 Mar to 20 Mar, 6 days (aimed clear day 19 Mar) | **prize** 19 Mar | yes, on its own morning | shot morning: 18 Mar, 19 Mar; near: 17 Mar, 20 Mar | no closure on either list; prize day reachable |
| 10 Dec 2015 (reforecast) | 5 of 5 (100%) | V2 at 5 of 5, P or V2 at 5 of 5, V2r at 5 of 5 | 11 Dec (tomorrow) | **dry**: 20% of versions with any snow, 0% with 1 in+; middle version 0.1 in. Today..+3: real snow, dry, dry, real snow | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 6.1 C; 24 h before: 2.2 in; 2 in on the ground. Reanalysis: 3.7 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 12 Dec to 15 Dec, 4 days (aimed clear day 14 Dec) | **prize** 14 Dec | no: a new storm | shot morning: 14 Dec, 15 Dec; near: 12 Dec, 13 Dec | no closure on either list; prize day reachable |
| 25 Feb 2018 (reforecast) | 5 of 5 (100%) | V2 at 5 of 5, P or V2 at 5 of 5, V2t at 5 of 5 | 26 Feb (tomorrow) | **dusting**: 100% of versions with any snow, 40% with 1 in+; middle version 1 in on 6.1 mm of water at -1.4 C. Today..+3: dry, dusting, dry, real snow | floor snow 0.5 in (valley 0.5, Hetch Hetchy 1); water 2.3 mm at valley, valley high 3.9 C; 24 h before: 0 in. Reanalysis: 5.9 mm 8 AM-8 PM, 3.2 mm 8 PM-8 AM | 27 Feb to 4 Mar, 6 days (aimed clear day 3 Mar) | **prize** 4 Mar | yes, on its own morning | shot morning: 3 Mar; near: 4 Mar | no closure on either list; prize day reachable |
| 31 Jan 2019 (reforecast) | 5 of 5 (100%) | V1 at 5 of 5, V2 at 5 of 5, P or V1 at 5 of 5, P or V2 at 5 of 5, V1t at 5 of 5, V2t at 5 of 5 | 1 Feb (tomorrow) | **dusting**: 60% of versions with any snow, 40% with 1 in+; middle version 0.4 in on 63.2 mm of water at +4.6 C. Today..+3: dry, dusting, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 48.5 mm at valley, valley high 12.8 C; 24 h before: 0 in. Reanalysis: 0.9 mm 8 AM-8 PM, 28.9 mm 8 PM-8 AM | 2 Feb to 6 Feb, 5 days (aimed clear day 5 Feb) | **prize** 6 Feb | yes, on its own morning | shot morning: 6 Feb; near: 5 Feb | closed on 1 of his days (5 Feb to 5 Feb); 5 Feb-6 Feb: DE FACTO whole park: "All roads in Yosemite are closed due to heavy snow and fallen trees" on Tue 5 Feb; all three entrance roads reopened noon Wed 6 Feb. 18-24 in in the valley Mon-Wed; about 50 Half...; prize day reachable |
| 9 Feb 2019 (reforecast) | 5 of 5 (100%) | V2 at 5 of 5, P or V2 at 5 of 5 | 10 Feb (tomorrow) | **dusting**: 100% of versions with any snow, 0% with 1 in+; middle version 0.3 in on 1.3 mm of water at -6.3 C. Today..+3: real snow, dusting, dry, real snow | floor snow 1.5 in (valley 1.5, Hetch Hetchy 0.5); water 2.3 mm at valley, valley high 0 C; 24 h before: 14 in; 30 in on the ground. Reanalysis: 14.8 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 11 Feb to 13 Feb, 3 days (aimed clear day 12 Feb) | **prize** 11 Feb | yes, on its own morning | shot morning: 11 Feb; near: 12 Feb | no closure on either list; prize day reachable |

### New trips on the 5-version set, fly today (V3), at 5 of 5

| Decision morning | Count | Fires in | Fly | Forecast for the travel day (decision morning) | What came, travel morning to next morning | Stay | Outcome (strict prize days) | Did the stored 6 in 10 rule (B) fly this storm? | Cameras | Park and roads |
|---|---|---|---|---|---|---|---|---|---|---|
| 23 Nov 2001 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, V3r at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 23 Nov (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in on 30.2 mm of water at +7.8 C. Today..+3: dry, real snow, dusting, dry | floor snow 0 in (valley ?, Hetch Hetchy 0); water 5.1 mm at valley, valley high 10 C; 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 10 mm 8 PM-8 AM | 24 Nov to 27 Nov, 4 days (aimed clear day 26 Nov) | **prize** 25 Nov | yes, on its own morning | no day of the stay is in the camera file (4 days) | no closure on either list; prize day reachable |
| 30 Nov 2001 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 30 Nov (today) | **dusting**: 100% of versions with any snow, 0% with 1 in+; middle version 0.5 in on 4.6 mm of water at +1.2 C. Today..+3: dusting, real snow, real snow, dusting | floor snow 2 in (valley 2, Hetch Hetchy 2); water 6.4 mm at valley, valley high 3.9 C; 24 h before: 0 in; 2 in on the ground. Reanalysis: 0 mm 8 AM-8 PM, 2.9 mm 8 PM-8 AM | 1 Dec to 4 Dec, 4 days (aimed clear day 3 Dec) | **prize** 3 Dec | yes, on its own morning | no day of the stay is in the camera file (4 days) | no closure on either list; prize day reachable |
| 30 Dec 2003 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 30 Dec (today) | **dusting**: 60% of versions with any snow, 0% with 1 in+; middle version 0.1 in on 1.9 mm of water at +2.3 C. Today..+3: dusting, real snow, real snow, dry | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0.8 mm at valley, valley high 4.4 C; 24 h before: 3 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 31 Dec to 3 Jan, 4 days (aimed clear day 2 Jan) | **prize** 3 Jan | yes, on its own morning | no day of the stay is in the camera file (4 days) | no closure on either list; prize day reachable |
| 25 Mar 2007 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, V3r at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 25 Mar (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, dusting, dry | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0 mm at Hetch Hetchy (valley report missing); 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 26 Mar to 29 Mar, 4 days (aimed clear day 28 Mar) | **prize** 28 Mar | yes, on its own morning | shot morning: 27 Mar | no closure on either list; prize day reachable |
| 20 Feb 2008 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, P then V3 at 5 of 5 | 20 Feb (today) | **dusting**: 60% of versions with any snow, 0% with 1 in+; middle version 0.2 in on 3.6 mm of water at +1.8 C. Today..+3: dusting, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0 mm at Hetch Hetchy (valley report missing); 24 h before: 0.5 in. Reanalysis: 5.1 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 21 Feb to 28 Feb, 8 days (aimed clear day 24 Feb) | **part** | yes, on its own morning | no shot morning; near: 23 Feb, 25 Feb, 26 Feb, 27 Feb, 28 Feb | no closure on either list |
| 11 Feb 2009 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 11 Feb (today) | **dusting**: 100% of versions with any snow, 40% with 1 in+; middle version 1 in on 4.8 mm of water at -4.9 C. Today..+3: dusting, real snow, real snow, real snow | floor snow 5 in (valley 5, Hetch Hetchy 5); water 8.9 mm at valley, valley high 3.9 C; 24 h before: 3.5 in; 10 in on the ground. Reanalysis: 3.7 mm 8 AM-8 PM, 8 mm 8 PM-8 AM | 12 Feb to 17 Feb, 6 days (aimed clear day 16 Feb) | **prize** 12 Feb | no: a new storm | shot morning: 12 Feb, 14 Feb; near: 17 Feb | no closure on either list; prize day reachable |
| 20 Mar 2009 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, V3r at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 20 Mar (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in on 1.9 mm of water at +7.5 C. Today..+3: dry, real snow, dusting, dry | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 20.6 C; 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0.1 mm 8 PM-8 AM | 21 Mar to 24 Mar, 4 days (aimed clear day 23 Mar) | **prize** 23 Mar | no: a new storm | shot morning: 23 Mar; near: 22 Mar, 24 Mar; not in the file: 21 Mar | no closure on either list; prize day reachable |
| 18 Nov 2010 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, V3r at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 18 Nov (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, dusting | floor snow 0 in (valley ?, Hetch Hetchy 0); water 0 mm at Hetch Hetchy (valley report missing); 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 19 Nov to 24 Nov, 6 days (aimed clear day 22 Nov) | **prize** 24 Nov | yes, on its own morning | shot morning: 20 Nov, 22 Nov, 24 Nov; near: 21 Nov | no closure on either list; prize day reachable |
| 23 Feb 2011 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, V3r at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 23 Feb (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, dusting | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 7.2 C; 24 h before: 0 in; 13 in on the ground. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 24 Feb to 27 Feb, 4 days (aimed clear day 26 Feb) | **prize** 26 Feb | yes, on its own morning | shot morning: 26 Feb; near: 27 Feb | no closure on either list; prize day reachable |
| 15 Mar 2012 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, V3r at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 15 Mar (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in on 4.8 mm of water at +6.8 C. Today..+3: dry, real snow, real snow, dusting | floor snow 0 in (valley 0, Hetch Hetchy ?); water 5.8 mm at valley, valley high 16.1 C; 24 h before: 0 in. Reanalysis: 1.7 mm 8 AM-8 PM, 0.5 mm 8 PM-8 AM | 16 Mar to 20 Mar, 5 days (aimed clear day 19 Mar) | **prize** 19 Mar | yes, on its own morning | shot morning: 18 Mar, 19 Mar; near: 17 Mar, 20 Mar | no closure on either list; prize day reachable |
| 17 Jan 2017 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, V3r at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 17 Jan (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, real snow | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 8.3 C; 24 h before: 0 in; 8 in on the ground. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 18 Jan to 24 Jan, 7 days (aimed clear day 23 Jan) | **prize** 24 Jan | yes, on its own morning | shot morning: 21 Jan, 24 Jan; near: 19 Jan, 23 Jan | no closure on either list; prize day reachable |
| 3 Mar 2017 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, V3r at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 3 Mar (today) | **dry**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in. Today..+3: dry, real snow, real snow, dry | floor snow 0 in (valley 0, Hetch Hetchy 0); water 0 mm at valley, valley high 16.7 C; 24 h before: 0 in. Reanalysis: 0 mm 8 AM-8 PM, 0 mm 8 PM-8 AM | 4 Mar to 7 Mar, 4 days (aimed clear day 6 Mar) | **prize** 7 Mar | yes, on its own morning | no shot morning; near: 6 Mar, 7 Mar | 5 Feb-6 Mar: NEAR-CLOSURE (long): Big Oak Flat Road (120) closed Crane Flat-Foresta by rockfall and storm damage from 5 Feb to at least 6 Mar; Highway 41 closed at Fish Camp from about 22 Feb: Highway 140 the ONLY... [covers the travel day]; prize day reachable |
| 28 Feb 2018 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 28 Feb (today) | **dusting**: 100% of versions with any snow, 40% with 1 in+; middle version 1 in on 14.2 mm of water at +1.4 C. Today..+3: dusting, real snow, real snow, real snow | floor snow 1.6 in (valley 1.6, Hetch Hetchy 0.5); water 3.6 mm at valley, valley high 6.7 C; 24 h before: 0 in. Reanalysis: 0.1 mm 8 AM-8 PM, 5.7 mm 8 PM-8 AM | 1 Mar to 5 Mar, 5 days (aimed clear day 4 Mar) | **prize** 4 Mar | yes, on its own morning | shot morning: 3 Mar; near: 4 Mar, 5 Mar | no closure on either list; prize day reachable |
| 1 Feb 2019 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, V3r at 5 of 5, P then V3 at 5 of 5 | 1 Feb (today) | **dry**: 20% of versions with any snow, 0% with 1 in+; middle version 0 in on 50.3 mm of water at +5.7 C. Today..+3: dry, real snow, real snow, real snow | floor snow 0 in (valley ?, Hetch Hetchy 0); water 48.5 mm at valley, valley high 12.8 C; 24 h before: 0 in. Reanalysis: 0.9 mm 8 AM-8 PM, 28.9 mm 8 PM-8 AM | 2 Feb to 11 Feb, 10 days (aimed clear day 6 Feb, stretched to 10 Feb by 1 later call(s)) | **prize** 6 Feb, 11 Feb | yes, on its own morning | shot morning: 6 Feb, 7 Feb, 9 Feb, 11 Feb; near: 5 Feb, 8 Feb, 10 Feb | closed on 1 of his days (5 Feb to 5 Feb); 5 Feb-6 Feb: DE FACTO whole park: "All roads in Yosemite are closed due to heavy snow and fallen trees" on Tue 5 Feb; all three entrance roads reopened noon Wed 6 Feb. 18-24 in in the valley Mon-Wed; about 50 Half...; prize day reachable |
| 13 Feb 2019 (reforecast) | 5 of 5 (100%) | V3 at 5 of 5, V3r at 5 of 5, P then V3 at 5 of 5, P or V1 then V3 at 5 of 5 | 13 Feb (today) | **rain**: 0% of versions with any snow, 0% with 1 in+; middle version 0 in on 63.8 mm of water at +8.1 C. Today..+3: rain, real snow, real snow, real snow | floor snow 0 in (valley 0, Hetch Hetchy 0); water 44.5 mm at valley, valley high 8.9 C; 24 h before: 0 in; 20 in on the ground. Reanalysis: 34.5 mm 8 AM-8 PM, 18.3 mm 8 PM-8 AM | 14 Feb to 18 Feb, 5 days (aimed clear day 17 Feb) | **prize** 18 Feb | no: a new storm | shot morning: 18 Feb; near: 16 Feb, 17 Feb; not in the file: 14 Feb | no closure on either list; prize day reachable |

## Cameras (`studies/camera_truth/merged_all.csv`)

- The camera column of the summary tables counts trips with a "yes" morning (majority of three labellers) on any full
  day of the stay, over the trips that have at least one graded day.
- New fly-tomorrow trips, big forecasts: 8 Dec 2022 shot mornings 12 and 13 Dec; 27 Nov 2018 shot morning 2 Dec;
  15 Jan 2019 shot morning 21 Jan; **22 Dec 2021: no shot morning** (26 and 27 Dec graded "no", 25 Dec "near"), though
  the strict prize is on 26 Dec. So the three 6 in 10 trips are 3 prizes on paper and 2 by the cameras.
- New fly-today trips at 9 in 10: 8 Jan 2017 shot morning 13 Jan; 6 Nov 2022 shot morning 9 Nov.
- Trip days missing from the camera file (they could not be graded): 29-30 Nov 2018; 17-20 Jan 2019; 24 Dec 2021;
  9-10 Jan 2017; 7-8 Nov 2022 (6-8 Nov for the 5 Nov call); 5-11 Jan 2019 (all 7 days of the 4 Jan 2019 fly-today
  trip); 14 Feb 2019 (inside the 17-day stretched stay). Every missing day is listed per trip in
  `results_variants.json` (`camera.missing`) and in the new-trip tables above.
- On the 5-version set the camera file starts in Nov 2006: earlier trips have no graded day.

## Roads and closures on the new trips

- **Could not have got in on the travel day** (park or valley shut, `truth/closures.csv`): 8 Jan 2017 (V3; valley
  closed for flood risk 5 PM 7 Jan to 8 AM 10 Jan, Highway 140 also shut by rockfall 9-12 Jan: in a day or two late,
  the 13 Jan prize still reachable); 3 Mar 2023 (V3 at 9 in 10; park closed 25 Feb - 17 Mar: no access at all; B's own
  trip met the same closure); 25 Jan 2021 (V1 / V3 at 6 in 10; park closed 19-31 Jan; B's own trip also). Of the trips
  that are new storms, that is 1 (Jan 2017).
- **Shut in during the stay:** 1 Feb 2019 (V3): every park road closed on 5 Feb, reopened noon 6 Feb (the prize day).
- **No closure on either list** for the fly-tomorrow trips 28 Nov 2018, 23 Dec 2021 and 9 Dec 2022 (the full list
  notes Big Oak Flat Road shut by rockfall for several days from 12 Dec 2022, the prize day; the valley stayed
  reachable). 16 Jan 2019 fell in the government shutdown (park open, few services).
- **What the lists do not show:** all three 6 in 10 fly-tomorrow trips drove in during 40 to 57 mm of rain. Heavy rain
  is when Highway 140 loses rock (Jan 2016, Jan 2017, Mar 2018, Dec 2022 with two killed, Jan 2023, Mar 2025 in
  `closures_full.csv`). No rockfall closure is recorded on these three travel days, but the list holds only the
  closures that were found, and no record of chain controls exists.
- Rain on snow: 23 Dec 2021 had 6 in on the ground and 57 mm of rain on the travel day; 8 Jan 2017 was the flood
  closure itself. The valley closes when the river is forecast over 10 ft at Pohono Bridge; nothing in the forecast
  files read here sees that.

## What would make the change unsafe

1. **A forecast dusting that is the storm's front edge.** The candidate rests on "not real snow" in the forecast.
   Over every morning in the three sets, a day the forecast classed as a dusting came with an inch or more 67 times
   in 593 (about 1 in 9), up to 15 in. Counted only on the mornings the variant would have flown and the stored rule
   would not: big, 6 in 10, V1 1 of 7; 5-version set, 3 of 5, V1 6 of 32 (most 15 in).
2. **A storm already under way.** V1 as stated does not test today. It flew on 25 Jan 2021 after an inch, and V2 on
   10 Feb 2019 after 14 in with 30 in on the ground. The t forms (today not real snow, added after looking) remove
   these on the big forecasts and cost one prize trip (15 Jan 2019); on the 5-version set they still leave two trips
   with real snow by the next morning at 3 of 5 (4.0 and 5.6 in).
3. **The warm-rain storms are the flood and rockfall storms.** The travel days this change opens are 40 to 72 mm rain
   days with valley highs of 6 to 12 C. Jan 2017 shows the failure: called at 21 of 21, valley shut.
4. **A slipped flight.** With a wet travel day there is no dry day in hand: the real snow starts the next day.
5. **The 5-version set does not support it at the strong bar:** 6 added trips, 3 prizes, 3 wasted (1 nothing, 2 part),
   against 5 of 5 for the stored rule there. On the big forecasts the strong-bar gain is one trip.
6. Only where the forecast puts the rain cleanly as rain (the rain-only class) is the record clean (0 of 208), and
   that class never produced a new trip on the big forecasts.

## Limits

- Ten winters of big forecasts, the same ones every earlier test used, and 160 runs here (20 timings x 2 bars x
  2 windows x 2 sets). A difference of one to three trips is not a result. No winner is called.
- Every fly-tomorrow row at 9 in 10 has under 10 trips.
- The t forms were added after the first look at the trips; the warm / cold dusting split is post hoc. Leads only.
- The 5-version set is a cruder stand-in: "half the versions" is 3 of 5, 9 in 10 is 5 of 5, and it has no closure list
  before 2011 and no cameras before Nov 2006.
- Only the American forecasts were run (the stored sets of arrive.py). The live watcher also reads the European one.
- Truth on the travel day is the 8 AM station report: it cannot separate the afternoon from the night. The valley
  report is missing or partial on several travel days (9 Dec 2022, 6 Nov 2022 and 8 Jan 2017 whole; the snow amount on
  28 Nov 2018; the water amount on 16 Jan 2019); Hetch Hetchy stands in.
- The hourly reanalysis used to place the water inside the day is one grid point, water only (no rain / snow split),
  and is read from a cache outside the repository (`ERA_HOURLY_DIR`); without it those columns are empty.
- Closures: the lists hold what was found on the web. No record of chain controls exists. A closure on the travel day
  is counted; a road shut for a few hours is not seen.
- "Same storm" for new / lost is a matching rule (within 2 days, a shared prize day, or overlapping time away); a
  different rule could move a trip between "new" and "moved".
- The stay keeps arrive's "up to 3 more days": the 15 Jan 2019 prize came on the third extra day.
- Not re-checked by independent checkers.

## What looked wrong

1. **The premise, in part.** The brief has the seven storms blocked by rain on the travel day. By the watcher's own
   classes none of their travel days was rain: all were dustings, so "0 of 239 rain-only days" does not apply to them.
   And at 9 in 10 the block was the count, not the travel day (point 3 at the top).
2. **A report of exactly 1 in does not count as "1 in+" in the stored code.** NOAA stores 1 in as 25 mm = 0.984 in;
   `arrive.in_first_floor` and the earlier day-class table test `>= 1.0`. With those reports counted: dusting days
   with an inch 67 of 593 (11%) instead of 50 (8%); dry days 17 of 3,166 instead of 11; rain-only still 0 of 208. No
   stored trip changes (no stored big trip had 0.98 in+ in the day before travel). This folder uses 0.98.
3. **Cameras against the strict prize:** 26 Dec 2021 is a strict prize day the cameras grade "no"; the Nov 2019 trip
   is "snow, no view" on paper with camera "yes" mornings on 28 and 29 Nov. Known kinds of disagreement, but they
   touch two of the trips above.
4. **The earlier fly-today numbers do not match this harness one for one.** The investigations doc has 4 trips
   (2 prizes) on the big forecasts and 9 (8 prizes) on the 5-version set, from the drive-in-late rule (clear day 2-5
   ahead, LATE at 9 in 10). The same reading here, run after the stored rule with the clear day 3-8 ahead, gives 5
   added trips (3 prizes) and 10 (9 prizes). The trips are not double counted here: V3's own gain over that reading
   is the two trips named at the top.
5. On the 5-version set, "stored OR V2r" at 5 of 5 gives 10 trips / 10 prizes against 5 / 5. That is not a
   rain-travel effect: the added trips fly a day earlier on a dry day (real snow two days after travel). The big
   forecasts show no such gain (8 / 8).

## Files

- `rtlib.py` the harness (imports chase, ab, arrive, closures through `window_count/wclib.py`; writes nothing outside
  this folder).
- `s0_reproduce.py` -> `out_s0_reproduce.txt`, `out_s0_reproduce.json`: stored results and day classes; exit 1 if not.
- `s1_variants.py` -> `results_variants.json`, `out_s1_variants.txt`: every trip of every run with forecast, truth,
  camera and road facts. Runs step 0 first.
- `s2_storms.py` -> `results_storms.json`, `out_s2_storms.txt`: the seven storms, morning by morning.
- `s3_travel_days.py` -> `results_travel_days.json`, `out_s3_travel_days.txt`: travel-day outcomes over mornings.
- `s4_report.py` -> `RESULTS.md` = `RESULTS.head.md` + every table (generated from the JSON) + `RESULTS.tail.md`.
- Run: `PYTHONDONTWRITEBYTECODE=1 python3 s1_variants.py && python3 s2_storms.py && python3 s3_travel_days.py && python3 s4_report.py`
  (about 2 minutes; needs the forecast pickles named by `ARRIVE_CACHE`, as window_count does).
