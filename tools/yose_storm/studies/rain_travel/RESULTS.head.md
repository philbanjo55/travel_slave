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
