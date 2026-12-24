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
