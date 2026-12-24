# The storm rule graded by what the webcams showed (camera regrade, 24 Dec 2026)

Backtest only. Nothing in the live watcher, `rule.json`, `message.py`, `chase.py`, `ab.py`, `arrive.py` or any other folder was changed;
every file of this study is in `tools/yose_storm/studies/camera_regrade/`. No picture was fetched and no label was changed.
Scripts: `crlib.py` (harness), `s0_reproduce.py`, `s1_grid.py`, `s3_predictors.py`, `s4_stay.py`, `s5_levels.py`, `s6_european.py`,
`s7_extras.py`, `s9_report.py` (writes this file and `missing_days.txt` from the `results_*.json`: the tables and counts are filled in, not typed).

Two truths side by side. **Station** = the test's strict prize (the first clear day with 3 in+ of new snow at the station), the thing the
rule was tuned on. **Camera** = a "shot morning": a morning three labellers, by majority, called the photographer's scene (fresh snow on
trees and ground, cliffs showing, sky open or breaking before noon; `studies/camera_truth/merged_all.csv`, 730 mornings). A trip is "yes"
if any full day of its stay is a shot morning, "unknown" if none is and at least one stay day is not in the camera file, else "no".

## Verdict

1. **The live rule stands under the camera truth.** No setting in the grid has more shot-morning trips than the strong call (5 in, 9 in 10) at its own number of trips: it is on the frontier (7 of 8 trips with a shot morning, the one without being March 2017, which the labellers called "near" on two mornings). No lower snow bar is clearly better at the same number of trips: at every trip count the best and the worst setting differ by one or two trips.
2. **What the camera changes is the picture of the lower grade, not the bars.** The frontier is a straight line: from 0.8 to about 2 trips a winter every setting has all but one or two of its trips with a shot morning (strong 7 of 8; 6 in 10 13 of 15; 3 in at 7 in 10 17 of 19 with 1 unknown). The station set the strong call apart (8 of 8 against 12 of 15); the camera does not. A stay of the same length with no forecast behind it holds a shot morning 17% of the time. Past about 2.4 trips a winter it stops: 23 trips give 19 shot trips, 41 trips give 25.
3. **The POSSIBLE grade is better than the message says.** The calls between 6 and 9 in 10 had a shot morning on 7 of 8 trips (3 of 3 in 2017-21, 4 of 5 in 2022-26; 19 of 23 for 3 or 4 of 5 on the 5-version set), 5 of 8 with the park open on a shot morning. The station said 5 of 8 and 3 with the park open; the message says "about a 1 in 4 bet". By camera it is about 8 in 10 on the picture and about 6 in 10 with closures. Small sample (8 trips): a rate, not a promise.
4. **The storms the camera adds to the list cannot be reached by lowering the bar.** 14 of the 40 shot storms of 2017-2026 were under 5 in. The loosest cell (2 in, 5 in 10: 41 trips, 4.3 a winter) sits through 5 of them, with 16 trips that had no shot morning or nothing in the file. The strong rule covers 7 of 40 shot storms, 6 in 10 covers 13, the best cell near 2 trips a winter 17, the loosest 27.
5. **Only the amount predicts a shot storm.** Storm by storm, the forecast's snow total sorts shot storms from the rest (big forecasts, the run 2 days before the snow: a middle forecast up to 1.71 in, 7 of 17 storms had a shot morning; over it, 29 of 32). A colder end, snow ending overnight, snow in the last 12 hours and the number of dry days add nothing (they make the leave-one-winter-out fit worse). No such term sorts the 6-8 in 10 calls: 7 of 8 were good, so there is one bad call to sort.
6. **The stay is right.** 62 of 116 shot mornings fall on the morning of the storm's last snow report, 30 earlier in the storm, 15 the morning after, 9 two mornings after. For the rule's trips: leaving on the aimed clear day instead of the day after loses 8 of 21 shot mornings and 2 of 13 shot trips; staying one more day adds 2 shot mornings in 15 trips and no trip.

**Changes with real support** (each holds in both halves and is not contradicted by the 5-version set; none is a threshold change):

- *Message, POSSIBLE odds.* Quote the camera record beside the station one: "7 of 8 such calls had a shot morning by the cameras (5 of 8 with the park open); the station test counted 5 of 8". If Phil flies on POSSIBLE as well as FLY TOMORROW, the record is 15 trips in 9.6 winters instead of 8: +7 trips, +6 trips with a shot morning, +11 shot mornings, +48 days on site, +4 shot trips with the park open. No camera day is missing for these trips.
- *Message, HEADS-UP odds.* 13 of 17 heads-up episodes were followed by a shot morning within 8 days (11 with the park open); 9 of 17 went on to FLY TOMORROW (the quoted "about half" holds) and 13 to FLY TOMORROW or POSSIBLE.
- *Message, on site.* "The scene most often comes on the last snow morning, not the clear day after: shoot the storm's last morning" (70 of 71 shot storms had their first shot morning by then).

**Leads, not changes** (support is thin or rests on days nobody has looked at):

- A third grade between POSSIBLE and nothing. 3 in at 7 in 10: 19 trips (2.0 a winter), 17 with a shot morning, 1 unknown, 1 no; it flies 5 storms the 6 in 10 rule does not (4 with a shot morning, among them both February 2019 storms) and drops 2 it does. Against 5 in at 5 in 10 at the same 19 trips: 17 against 15 shot trips. Two trips is not a result; 22 camera days (group A of `missing_days.txt`) would settle the frontier cells.
- A forecast warm end (850 hPa over -3 C at the end of the storm) among the loose calls: more of them had nothing (see step 4). It is the watcher's existing rain-risk line seen another way; it rests on trips whose days are not in the camera file.
- Either forecast at the POSSIBLE grade: 18 trips against 15, 15 with a shot morning against 13, 1 unknown. A European-only strong call still does not exist in the record.

**Camera days to fetch and label to confirm:** `missing_days.txt`, 371 days in all; group A 22, group B 12, group C 27, group D 9, group E 145, group F 105, group G 51. Groups A to D (70 days) are the ones that bear on anything above.

## The frontier

Big forecasts (American 21 versions Jan 2017 - Mar 2020, 31 versions Nov 2020 - Mar 2026; 9.6 winters), target day 3-8 days ahead, stored timing and stay. For each number of trips a winter, every setting within a quarter of a trip of it, best first (most trips with a shot morning, then fewest without). **Live** = the strong call. The last column is the same setting on the 5-version set, camera period (stays from 2007).

| Setting | Trips | A winter | Station: strict prize | Station: park open | Camera: trips with a shot morning | Camera: no shot morning | Camera: unknown (days missing) | Shot morning with the park open | Shot morning all 3 labellers | Shot storms inside a stay, of 40 / of the 26 of 5 in+ | Days on site | Shot mornings | Shot mornings per 100 days | 2017-21 shot/trips | 2022-26 shot/trips | 5-version set, same setting: trips / shot / no / unknown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **about 0.5 a winter** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 in, 7 in 10 (under 10 trips) | 6 | 0.6 | 6 | 5 | **6** | 0 | 0 | 5 | 4 | 6 / 6 | 33 | 10 | 30 | 2/2 | 4/4 | 5 / 5 / 0 / 0 (4 of 5) |
| 6 in, 8 in 10 (under 10 trips) | 7 | 0.7 | 7 | 6 | **6** | 1 | 0 | 5 | 4 | 6 / 6 | 38 | 10 | 26 | 2/3 | 4/4 | 8 / 8 / 0 / 0 (4 of 5) |
| 8 in, 6 in 10 (under 10 trips) | 7 | 0.7 | 7 | 6 | **6** | 1 | 0 | 5 | 4 | 6 / 6 | 37 | 10 | 27 | 2/3 | 4/4 | 6 / 6 / 0 / 0 (3 of 5) |
| 8 in, 8 in 10 (under 10 trips) | 5 | 0.5 | 5 | 4 | **5** | 0 | 0 | 4 | 3 | 5 / 5 | 25 | 7 | 28 | 1/1 | 4/4 | 5 / 5 / 0 / 0 (4 of 5) |
| 6 in, 9 in 10 (under 10 trips) | 5 | 0.5 | 5 | 4 | **4** | 1 | 0 | 4 | 3 | 4 / 4 | 24 | 6 | 25 | 1/2 | 3/3 | 2 / 2 / 0 / 0 (5 of 5) |
| 2 in, 10 in 10 (under 10 trips) | 4 | 0.4 | 4 | 4 | **3** | 1 | 0 | 3 | 3 | 3 / 3 | 20 | 5 | 25 | 3/4 | 0/0 | 27 / 20 / 4 / 3 (5 of 5) |
| 3 in, 10 in 10 (under 10 trips) | 4 | 0.4 | 4 | 4 | **3** | 1 | 0 | 3 | 3 | 3 / 3 | 20 | 5 | 25 | 3/4 | 0/0 | 16 / 15 / 1 / 0 (5 of 5) |
| 4 in, 10 in 10 (under 10 trips) | 3 | 0.3 | 3 | 3 | **2** | 1 | 0 | 2 | 2 | 2 / 2 | 12 | 2 | 17 | 2/3 | 0/0 | 8 / 7 / 1 / 0 (5 of 5) |
| **about 1 a winter** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 in, 9 in 10 | 11 | 1.1 | 9 | 8 | **10** | 1 | 0 | 9 | 8 | 10 / 10 | 63 | 18 | 29 | 4/5 | 6/6 | 16 / 15 / 1 / 0 (5 of 5) |
| 4 in, 8 in 10 | 10 | 1.0 | 9 | 8 | **9** | 1 | 0 | 8 | 7 | 9 / 9 | 55 | 15 | 27 | 4/5 | 5/5 | 23 / 21 / 2 / 0 (4 of 5) |
| 5 in, 7 in 10 | 10 | 1.0 | 8 | 7 | **9** | 1 | 0 | 8 | 7 | 9 / 9 | 57 | 16 | 28 | 4/5 | 5/5 | 13 / 13 / 0 / 0 (4 of 5) |
| 4 in, 9 in 10 (under 10 trips) | 9 | 0.9 | 8 | 7 | **8** | 1 | 0 | 7 | 6 | 8 / 8 | 48 | 13 | 27 | 4/5 | 4/4 | 8 / 7 / 1 / 0 (5 of 5) |
| 5 in, 8 in 10 (under 10 trips) | 9 | 0.9 | 8 | 7 | **8** | 1 | 0 | 7 | 6 | 8 / 8 | 48 | 13 | 27 | 4/5 | 4/4 | 13 / 13 / 0 / 0 (4 of 5) |
| 6 in, 6 in 10 (under 10 trips) | 9 | 0.9 | 7 | 6 | **8** | 1 | 0 | 7 | 6 | 8 / 8 | 54 | 15 | 28 | 3/4 | 5/5 | 16 / 14 / 2 / 0 (3 of 5) |
| **Live** 5 in, 9 in 10 (under 10 trips) | 8 | 0.8 | 8 | 7 | **7** | 1 | 0 | 6 | 5 | 7 / 7 | 40 | 11 | 28 | 3/4 | 4/4 | 2 / 2 / 0 / 0 (5 of 5) |
| 6 in, 7 in 10 (under 10 trips) | 8 | 0.8 | 7 | 6 | **7** | 1 | 0 | 6 | 5 | 7 / 7 | 45 | 12 | 27 | 3/4 | 4/4 | 8 / 8 / 0 / 0 (4 of 5) |
| 8 in, 5 in 10 (under 10 trips) | 8 | 0.8 | 7 | 6 | **7** | 1 | 0 | 6 | 5 | 7 / 7 | 45 | 12 | 27 | 3/4 | 4/4 | 6 / 6 / 0 / 0 (3 of 5) |
| **about 1.5 a winter** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 in, 8 in 10 | 14 | 1.5 | 11 | 10 | **13** | 1 | 0 | 12 | 10 | 13 / 12 | 82 | 21 | 26 | 5/6 | 8/8 | 32 / 27 / 4 / 1 (4 of 5) |
| *possible* 5 in, 6 in 10 | 15 | 1.6 | 12 | 9 | **13** | 2 | 0 | 10 | 11 | 13 / 13 | 88 | 22 | 25 | 6/7 | 7/8 | 25 / 21 / 4 / 0 (3 of 5) |
| 6 in, 5 in 10 | 15 | 1.6 | 12 | 9 | **13** | 2 | 0 | 10 | 11 | 13 / 13 | 86 | 23 | 27 | 6/7 | 7/8 | 16 / 14 / 2 / 0 (3 of 5) |
| 4 in, 7 in 10 | 13 | 1.4 | 11 | 9 | **12** | 1 | 0 | 10 | 10 | 12 / 12 | 73 | 20 | 27 | 4/5 | 8/8 | 23 / 21 / 2 / 0 (4 of 5) |
| 2 in, 9 in 10 | 14 | 1.5 | 10 | 9 | **12** | 1 | 1 | 11 | 9 | 12 / 11 | 83 | 20 | 24 | 4/6 | 8/8 | 27 / 20 / 4 / 3 (5 of 5) |
| **about 2 a winter** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 in, 7 in 10 | 19 | 2.0 | 15 | 13 | **17** | 1 | 1 | 15 | 13 | 17 / 16 | 111 | 26 | 23 | 8/10 | 9/9 | 32 / 27 / 4 / 1 (4 of 5) |
| 4 in, 6 in 10 | 18 | 1.9 | 14 | 11 | **15** | 2 | 1 | 12 | 12 | 15 / 15 | 108 | 24 | 22 | 7/9 | 8/9 | 36 / 29 / 4 / 3 (3 of 5) |
| 5 in, 5 in 10 | 19 | 2.0 | 15 | 12 | **15** | 2 | 2 | 12 | 13 | 15 / 15 | 113 | 25 | 22 | 7/9 | 8/10 | 25 / 21 / 4 / 0 (3 of 5) |
| **more than 2.25 a winter** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 in, 5 in 10 | 23 | 2.4 | 18 | 15 | **19** | 2 | 2 | 16 | 15 | 19 / 18 | 142 | 32 | 22 | 9/11 | 10/12 | 36 / 29 / 4 / 3 (3 of 5) |
| 2 in, 8 in 10 | 25 | 2.6 | 17 | 16 | **18** | 1 | 6 | 17 | 14 | 19 / 18 | 151 | 28 | 18 | 8/12 | 10/13 | 48 / 32 / 6 / 10 (4 of 5) |
| 3 in, 6 in 10 | 30 | 3.1 | 20 | 17 | **20** | 2 | 8 | 17 | 16 | 21 / 20 | 191 | 34 | 18 | 10/16 | 10/14 | 45 / 31 / 5 / 9 (3 of 5) |
| 2 in, 7 in 10 | 32 | 3.3 | 22 | 19 | **22** | 1 | 9 | 19 | 18 | 23 / 21 | 205 | 37 | 18 | 11/19 | 11/13 | 48 / 32 / 6 / 10 (4 of 5) |
| 3 in, 5 in 10 | 34 | 3.5 | 22 | 19 | **22** | 2 | 10 | 19 | 18 | 23 / 21 | 220 | 37 | 17 | 11/20 | 11/14 | 45 / 31 / 5 / 9 (3 of 5) |
| 2 in, 6 in 10 | 40 | 4.2 | 24 | 21 | **23** | 2 | 15 | 20 | 19 | 24 / 21 | 278 | 38 | 14 | 12/24 | 11/16 | 54 / 33 / 6 / 15 (3 of 5) |
| 2 in, 5 in 10 | 41 | 4.3 | 26 | 23 | **25** | 2 | 14 | 22 | 21 | 27 / 22 | 305 | 43 | 14 | 13/25 | 12/16 | 54 / 33 / 6 / 15 (3 of 5) |

- **Is the live setting on the frontier?** Yes. Settings no other setting beats on both counts (fewer or equal trips, more or equal shot trips): 8 in, 9 in 10 (1 of 1); 4 in, 10 in 10 (2 of 3); 2 in, 10 in 10 (3 of 4); 3 in, 10 in 10 (3 of 4); 8 in, 8 in 10 (5 of 5); 8 in, 7 in 10 (6 of 6); 5 in, 9 in 10 (7 of 8); 6 in, 7 in 10 (7 of 8); 8 in, 5 in 10 (7 of 8); 4 in, 9 in 10 (8 of 9); 5 in, 8 in 10 (8 of 9); 6 in, 6 in 10 (8 of 9); 4 in, 8 in 10 (9 of 10); 5 in, 7 in 10 (9 of 10); 3 in, 9 in 10 (10 of 11); 4 in, 7 in 10 (12 of 13); 3 in, 8 in 10 (13 of 14); 4 in, 6 in 10 (15 of 18); 3 in, 7 in 10 (17 of 19); 4 in, 5 in 10 (19 of 23); 3 in, 6 in 10 (20 of 30); 2 in, 7 in 10 (22 of 32); 2 in, 6 in 10 (23 of 40); 2 in, 5 in 10 (25 of 41). Nothing with 8 trips or fewer has more than 7 shot trips; 8 in at 5 in 10 and 6 in at 7 in 10 tie with it (7 of 8 each).
- **Counting shot mornings per day on site** the live setting gives 28 per 100 days; the range over every setting with 5 trips or more is 14 to 30, and every setting up to 2 trips a winter is between 22 and 30.
- **Is a lower snow bar clearly better at the same number of trips?** No. About 1 a winter: 3 in at 9 in 10 has 10 of 11, 5 in at 7 in 10 9 of 10, 4 in at 8 in 10 9 of 10. About 1.5: 3 in at 8 in 10 13 of 14, 4 in at 7 in 10 12 of 13, 5 in at 6 in 10 13 of 15, 6 in at 5 in 10 13 of 15. About 2: 3 in at 7 in 10 17 of 19, 4 in at 6 in 10 15 of 18, 5 in at 5 in 10 15 of 19. At about 1 a winter there is nothing between them; at 1.5 and 2 the lower bar with a higher share has one fewer trip without a shot morning or two more with one; the 5-version set shows the same lean (4 in at 4 of 5: 21 of 23, 2 no; 5 in at 3 of 5: 21 of 25, 4 no). A lean of one or two trips, in both sets: a lead, not a winner.
- **Where unknown days could flip a result.** No setting at or under 1.5 trips a winter has an unknown trip except 2 in at 9 in 10 (1). At about 2 a winter there are 1 to 2: decided 2018-03-20 (station part, 8 days never looked at, camera down on 0); decided 2021-12-20 (station prize, 3 days never looked at, camera down on 3). Each could add one shot trip to its cell and so close or widen a two-trip gap. Below the frontier the unknown trips are the result: 3 in at 6 in 10 has 8 of 30 trips unknown, 2 in at 5 in 10 14 of 41. Nearly all of those are trips on which neither station reported an inch (the camera file holds every day of every storm of 1 in+, so a day outside it is a day outside such a storm): of 159 labelled days outside every storm window, 2 were shot mornings. So "unknown" there almost certainly means "no", and the true picture of the loose cells is closer to the "unknown as no" column.

5-version set (reforecast; stays from 1 Jan 2007, 13.0 winters; storm coverage counted on winters 2009-2019). Only three share levels exist (3, 4, 5 of 5).

| Setting | All 20 winters, station: trips / prize / nothing | Trips, camera period | A winter | Station: strict prize | Camera: trips with a shot morning | no shot morning | unknown | all 3 labellers | Shot storms inside a stay (2009-2019) / of 5 in+ | Days on site | Shot mornings | per 100 days | 2007-13 shot/trips | 2014-19 shot/trips | Stay days not in the file |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 in, 5 of 5 | 40 / 28 / 8 | 27 | 2.1 | 21 | **20** | 4 | 3 | 16 | 17 of 43 / 15 of 29 | 153 | 32 | 21 | 12/16 | 8/11 | 30 |
| 2 in, 4 of 5 | 71 / 47 / 16 | 48 | 3.7 | 33 | **32** | 6 | 10 | 25 | 27 of 43 / 24 of 29 | 306 | 51 | 17 | 18/25 | 14/23 | 82 |
| 2 in, 3 of 5 | 86 / 51 / 25 | 54 | 4.1 | 34 | **33** | 6 | 15 | 26 | 29 of 43 / 26 of 29 | 357 | 54 | 15 | 18/28 | 15/26 | 112 |
| 3 in, 5 of 5 | 24 / 21 / 1 | 16 | 1.2 | 15 | **15** | 1 | 0 | 12 | 12 of 43 / 11 of 29 | 80 | 26 | 32 | 9/9 | 6/7 | 4 |
| 3 in, 4 of 5 | 46 / 37 / 5 | 32 | 2.5 | 26 | **27** | 4 | 1 | 20 | 23 of 43 / 21 of 29 | 198 | 45 | 23 | 17/20 | 10/12 | 24 |
| 3 in, 3 of 5 | 71 / 47 / 16 | 45 | 3.5 | 31 | **31** | 5 | 9 | 24 | 27 of 43 / 25 of 29 | 293 | 52 | 18 | 17/23 | 14/22 | 74 |
| 4 in, 5 of 5 (under 10 trips) | 15 / 14 / 0 | 8 | 0.6 | 8 | **7** | 1 | 0 | 6 | 5 of 43 / 5 of 29 | 41 | 13 | 32 | 4/4 | 3/4 | 0 |
| 4 in, 4 of 5 | 35 / 29 / 3 | 23 | 1.8 | 20 | **21** | 2 | 0 | 17 | 17 of 43 / 15 of 29 | 126 | 37 | 29 | 14/15 | 7/8 | 6 |
| 4 in, 3 of 5 | 54 / 41 / 8 | 36 | 2.8 | 27 | **29** | 4 | 3 | 24 | 23 of 43 / 21 of 29 | 217 | 49 | 23 | 16/18 | 13/18 | 30 |
| 5 in, 5 of 5 (under 10 trips) | 5 / 5 / 0 | 2 | 0.1 | 2 | **2** | 0 | 0 | 2 | 1 of 43 / 1 of 29 | 11 | 4 | 36 | 2/2 | 0/0 | 0 |
| 5 in, 4 of 5 | 18 / 17 / 0 | 13 | 1.0 | 12 | **13** | 0 | 0 | 11 | 10 of 43 / 10 of 29 | 69 | 25 | 36 | 9/9 | 4/4 | 0 |
| 5 in, 3 of 5 | 38 / 30 / 3 | 25 | 1.9 | 19 | **21** | 4 | 0 | 18 | 16 of 43 / 16 of 29 | 152 | 35 | 23 | 11/13 | 10/12 | 0 |
| 6 in, 5 of 5 (under 10 trips) | 4 / 4 / 0 | 2 | 0.1 | 2 | **2** | 0 | 0 | 2 | 1 of 43 / 1 of 29 | 11 | 4 | 36 | 2/2 | 0/0 | 0 |
| 6 in, 4 of 5 (under 10 trips) | 12 / 12 / 0 | 8 | 0.6 | 8 | **8** | 0 | 0 | 7 | 6 of 43 / 6 of 29 | 46 | 18 | 39 | 6/6 | 2/2 | 0 |
| 6 in, 3 of 5 | 25 / 21 / 2 | 16 | 1.2 | 13 | **14** | 2 | 0 | 13 | 11 of 43 / 11 of 29 | 100 | 26 | 26 | 7/8 | 7/8 | 0 |
| 8 in, 5 of 5 (under 10 trips) | 2 / 2 / 0 | 1 | 0.1 | 1 | **1** | 0 | 0 | 1 | 1 of 43 / 1 of 29 | 7 | 3 | 43 | 1/1 | 0/0 | 0 |
| 8 in, 4 of 5 (under 10 trips) | 6 / 6 / 0 | 5 | 0.4 | 5 | **5** | 0 | 0 | 5 | 3 of 43 / 3 of 29 | 30 | 11 | 37 | 4/4 | 1/1 | 2 |
| 8 in, 3 of 5 (under 10 trips) | 10 / 10 / 0 | 6 | 0.5 | 6 | **6** | 0 | 0 | 6 | 4 of 43 / 4 of 29 | 38 | 14 | 37 | 4/4 | 2/2 | 2 |

On this set the efficient cells are again a moderate bar with most versions agreeing: 5 in at 4 of 5 (13 of 13), 3 in at 5 of 5 (15 of 16), 4 in at 4 of 5 (21 of 23). The stored strong rule (5 in, 5 of 5) fires 2 times in the camera period, so it cannot be judged here. At 3 of 5 the trips without a shot morning appear (4 of 25 at 5 in), and past about 2.5 trips a winter the unknown ones.

## Step 1. Reproduction

`s0_reproduce.py` stops with exit code 1 if any line fails; every later script would be run on a broken harness otherwise. All 24 checks pass:

- big strong: harness = arrive.py trip for trip: True
- big strong: trips / strict prizes: [8, 8]
- big strong: prize with the park open: 7
- big lower: harness = arrive.py trip for trip: True
- big lower: trips / strict prizes: [15, 12]
- big lower: prize with the park open: 9
- R5 strong: harness = arrive.py trip for trip: True
- R5 strong: trips / strict prizes: [5, 5]
- R5 lower: harness = arrive.py trip for trip: True
- R5 lower: trips / strict prizes: [38, 30]
- big strong: same stays as camera_truth/trips.csv (A0_live): True
- big strong: trips with a shot morning / trips: [7, 8]
- big strong: stay days not in the camera file: 0
- big lower: same stays as camera_truth/trips.csv (B): True
- big lower: trips with a shot morning / trips: [13, 15]
- big lower: stay days not in the camera file: 0
- R5 strong: same stays as camera_truth/trips.csv (A0_R5): True
- R5 strong, stays from 2007: trips with a shot morning / trips: [2, 2]
- R5 lower: same stays as camera_truth/trips.csv (B_R5): True
- R5 lower, stays from 2007: trips with a shot morning / trips: [21, 25]
- storms / seen by the valley camera / with a shot morning: [128, 115, 71]
- winters 2017-2026: shot storms / of 5 in+: [40, 26]
- big strong: shot storms inside a stay (of 40) / of the 26 of 5 in+: [7, 7]
- big lower: shot storms inside a stay (of 40) / of the 26 of 5 in+: [13, 13]

## Step 2. The grid under both truths

Snow bar 2, 3, 4, 5, 6, 8 in x share 0.5 to 1.0 x target window 3-8 and 2-8, stored timing (forecast: tomorrow dry, first snow day the day after; fly tomorrow), stored stay (through the aimed clear day + 1, then up to 3 more days while the station shows no strict prize). Every cell was run and is in `results_grid.json`; every trip of every cell, day by day, in `results_grid_trips.json`.

**The window 2-8 is the window 3-8.** With the stored timing the storm has to start the day after tomorrow, so a first clear day two days ahead needs a storm of under a day. On the big forecasts the trips are identical, trip for trip, in all 36 cells (0 differ). On the 5-version set one trip (decided 29 Mar 2012) aims a day earlier in 20 cells; no count changes. The tables below are therefore the 3-8 window.

Big forecasts, all 36 cells. Wasted by camera = no shot morning (unknown shown apart: counted as no, the wasted trips are the sum of the two columns; left out, the first alone). Storms sat through = storms of 1 in+ (any size, shot or not) with a snow day inside a stay.

| Setting (* under 10 trips) | Trips | A winter | Strict prize | Park-open prize | Camera yes | Camera no | Camera unknown | Yes with park open | Yes, all 3 labellers | Shot storms of 40 | of the 26 of 5 in+ | of the 14 under 5 in | Storms sat through: with a shot / all | Days on site | Days a trip | Shot mornings | per trip | Stay days not in the file | Mornings the station cannot grade |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 in, 5 in 10 | 41 | 4.3 | 26 | 23 | 25 | 2 | 14 | 22 | 21 | 27 | 22 | 5 of 14 | 27 of 32 | 305 | 7.4 | 43 | 1.05 | 142 | 3 |
| 2 in, 6 in 10 | 40 | 4.2 | 24 | 21 | 23 | 2 | 15 | 20 | 19 | 24 | 21 | 3 of 14 | 24 of 29 | 278 | 7.0 | 38 | 0.95 | 128 | 3 |
| 2 in, 7 in 10 | 32 | 3.3 | 22 | 19 | 22 | 1 | 9 | 19 | 18 | 23 | 21 | 2 of 14 | 23 of 26 | 205 | 6.4 | 37 | 1.16 | 79 | 3 |
| 2 in, 8 in 10 | 25 | 2.6 | 17 | 16 | 18 | 1 | 6 | 17 | 14 | 19 | 18 | 1 of 14 | 19 of 21 | 151 | 6.0 | 28 | 1.12 | 50 | 2 |
| 2 in, 9 in 10 | 14 | 1.5 | 10 | 9 | 12 | 1 | 1 | 11 | 9 | 12 | 11 | 1 of 14 | 12 of 13 | 83 | 5.9 | 20 | 1.43 | 12 | 0 |
| 2 in, 10 in 10 * | 4 | 0.4 | 4 | 4 | 3 | 1 | 0 | 3 | 3 | 3 | 3 | 0 of 14 | 3 of 4 | 20 | 5.0 | 5 | 1.25 | 0 | 0 |
| 3 in, 5 in 10 | 34 | 3.5 | 22 | 19 | 22 | 2 | 10 | 19 | 18 | 23 | 21 | 2 of 14 | 23 of 27 | 220 | 6.5 | 37 | 1.09 | 85 | 3 |
| 3 in, 6 in 10 | 30 | 3.1 | 20 | 17 | 20 | 2 | 8 | 17 | 16 | 21 | 20 | 1 of 14 | 21 of 25 | 191 | 6.4 | 34 | 1.13 | 62 | 3 |
| 3 in, 7 in 10 | 19 | 2.0 | 15 | 13 | 17 | 1 | 1 | 15 | 13 | 17 | 16 | 1 of 14 | 17 of 18 | 111 | 5.8 | 26 | 1.37 | 16 | 3 |
| 3 in, 8 in 10 | 14 | 1.5 | 11 | 10 | 13 | 1 | 0 | 12 | 10 | 13 | 12 | 1 of 14 | 13 of 14 | 82 | 5.9 | 21 | 1.50 | 4 | 0 |
| 3 in, 9 in 10 | 11 | 1.1 | 9 | 8 | 10 | 1 | 0 | 9 | 8 | 10 | 10 | 0 of 14 | 10 of 11 | 63 | 5.7 | 18 | 1.64 | 0 | 0 |
| 3 in, 10 in 10 * | 4 | 0.4 | 4 | 4 | 3 | 1 | 0 | 3 | 3 | 3 | 3 | 0 of 14 | 3 of 4 | 20 | 5.0 | 5 | 1.25 | 0 | 0 |
| 4 in, 5 in 10 | 23 | 2.4 | 18 | 15 | 19 | 2 | 2 | 16 | 15 | 19 | 18 | 1 of 14 | 19 of 22 | 142 | 6.2 | 32 | 1.39 | 22 | 3 |
| 4 in, 6 in 10 | 18 | 1.9 | 14 | 11 | 15 | 2 | 1 | 12 | 12 | 15 | 15 | 0 of 14 | 15 of 17 | 108 | 6.0 | 24 | 1.33 | 14 | 2 |
| 4 in, 7 in 10 | 13 | 1.4 | 11 | 9 | 12 | 1 | 0 | 10 | 10 | 12 | 12 | 0 of 14 | 12 of 13 | 73 | 5.6 | 20 | 1.54 | 3 | 0 |
| 4 in, 8 in 10 | 10 | 1.0 | 9 | 8 | 9 | 1 | 0 | 8 | 7 | 9 | 9 | 0 of 14 | 9 of 10 | 55 | 5.5 | 15 | 1.50 | 0 | 0 |
| 4 in, 9 in 10 * | 9 | 0.9 | 8 | 7 | 8 | 1 | 0 | 7 | 6 | 8 | 8 | 0 of 14 | 8 of 9 | 48 | 5.3 | 13 | 1.44 | 0 | 0 |
| 4 in, 10 in 10 * | 3 | 0.3 | 3 | 3 | 2 | 1 | 0 | 2 | 2 | 2 | 2 | 0 of 14 | 2 of 3 | 12 | 4.0 | 2 | 0.67 | 0 | 0 |
| 5 in, 5 in 10 | 19 | 2.0 | 15 | 12 | 15 | 2 | 2 | 12 | 13 | 15 | 15 | 0 of 14 | 15 of 18 | 113 | 5.9 | 25 | 1.32 | 14 | 2 |
| 5 in, 6 in 10 | 15 | 1.6 | 12 | 9 | 13 | 2 | 0 | 10 | 11 | 13 | 13 | 0 of 14 | 13 of 15 | 88 | 5.9 | 22 | 1.47 | 0 | 0 |
| 5 in, 7 in 10 | 10 | 1.0 | 8 | 7 | 9 | 1 | 0 | 8 | 7 | 9 | 9 | 0 of 14 | 9 of 10 | 57 | 5.7 | 16 | 1.60 | 0 | 0 |
| 5 in, 8 in 10 * | 9 | 0.9 | 8 | 7 | 8 | 1 | 0 | 7 | 6 | 8 | 8 | 0 of 14 | 8 of 9 | 48 | 5.3 | 13 | 1.44 | 0 | 0 |
| 5 in, 9 in 10 * | 8 | 0.8 | 8 | 7 | 7 | 1 | 0 | 6 | 5 | 7 | 7 | 0 of 14 | 7 of 8 | 40 | 5.0 | 11 | 1.38 | 0 | 0 |
| 5 in, 10 in 10 * | 2 | 0.2 | 2 | 2 | 1 | 1 | 0 | 1 | 1 | 1 | 1 | 0 of 14 | 1 of 2 | 9 | 4.5 | 1 | 0.50 | 0 | 0 |
| 6 in, 5 in 10 | 15 | 1.6 | 12 | 9 | 13 | 2 | 0 | 10 | 11 | 13 | 13 | 0 of 14 | 13 of 15 | 86 | 5.7 | 23 | 1.53 | 0 | 0 |
| 6 in, 6 in 10 * | 9 | 0.9 | 7 | 6 | 8 | 1 | 0 | 7 | 6 | 8 | 8 | 0 of 14 | 8 of 9 | 54 | 6.0 | 15 | 1.67 | 0 | 0 |
| 6 in, 7 in 10 * | 8 | 0.8 | 7 | 6 | 7 | 1 | 0 | 6 | 5 | 7 | 7 | 0 of 14 | 7 of 8 | 45 | 5.6 | 12 | 1.50 | 0 | 0 |
| 6 in, 8 in 10 * | 7 | 0.7 | 7 | 6 | 6 | 1 | 0 | 5 | 4 | 6 | 6 | 0 of 14 | 6 of 7 | 38 | 5.4 | 10 | 1.43 | 0 | 0 |
| 6 in, 9 in 10 * | 5 | 0.5 | 5 | 4 | 4 | 1 | 0 | 4 | 3 | 4 | 4 | 0 of 14 | 4 of 5 | 24 | 4.8 | 6 | 1.20 | 0 | 0 |
| 6 in, 10 in 10 * | 2 | 0.2 | 2 | 2 | 1 | 1 | 0 | 1 | 1 | 1 | 1 | 0 of 14 | 1 of 2 | 9 | 4.5 | 1 | 0.50 | 0 | 0 |
| 8 in, 5 in 10 * | 8 | 0.8 | 7 | 6 | 7 | 1 | 0 | 6 | 5 | 7 | 7 | 0 of 14 | 7 of 8 | 45 | 5.6 | 12 | 1.50 | 0 | 0 |
| 8 in, 6 in 10 * | 7 | 0.7 | 7 | 6 | 6 | 1 | 0 | 5 | 4 | 6 | 6 | 0 of 14 | 6 of 7 | 37 | 5.3 | 10 | 1.43 | 0 | 0 |
| 8 in, 7 in 10 * | 6 | 0.6 | 6 | 5 | 6 | 0 | 0 | 5 | 4 | 6 | 6 | 0 of 14 | 6 of 6 | 33 | 5.5 | 10 | 1.67 | 0 | 0 |
| 8 in, 8 in 10 * | 5 | 0.5 | 5 | 4 | 5 | 0 | 0 | 4 | 3 | 5 | 5 | 0 of 14 | 5 of 5 | 25 | 5.0 | 7 | 1.40 | 0 | 0 |
| 8 in, 9 in 10 * | 1 | 0.1 | 1 | 0 | 1 | 0 | 0 | 1 | 1 | 1 | 1 | 0 of 14 | 1 of 1 | 6 | 6.0 | 2 | 2.00 | 0 | 0 |
| 8 in, 10 in 10 | 0 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

- Mornings the station cannot grade (the rule fired, the timing worked, `arrive.simulate` drops the trip): on the big sets all of them are the storm of late December 2025 (decided 2025-12-19, 2025-12-21, 2025-12-22; station reports missing). The camera file holds one day of those stays (27 Dec 2025, "no"); the rest are in `missing_days.txt` (group C).
- With the stay decided by the camera instead of the station (wait up to 3 more days for a shot morning) or with the planned stay only, the counts barely move: strong 7 / 7 of 8, 6 in 10 13 / 13 of 15, 3 in at 7 in 10 16 / 17 of 19 (planned stay / camera stay; `big_P`, `big_C` in the JSON).
- Stricter camera reading (a morning all three labellers called the scene): strong 5 of 8 (62%), 6 in 10 11 of 15 (73%), 3 in at 9 in 10 8 of 11 (73%), 3 in at 7 in 10 13 of 19 (68%), 4 in at 5 in 10 15 of 23 (65%), 2 in at 5 in 10 21 of 41 (51%). Lower throughout, and just as level along the frontier.
- The two truths agree on the shape and disagree on the strong call. Station strict prize: strong 8 of 8, 6 in 10 12 of 15, 3 in at 7 in 10 15 of 19, 4 in at 5 in 10 18 of 23, 2 in at 5 in 10 26 of 41: level at about 8 in 10 from 1.5 to 2.4 trips a winter, with the strong call standing out at 8 of 8. The camera does not set the strong call apart (7 of 8 against 13 of 15): two of the three trips the station failed at 6 in 10 had shot mornings (Nov 2019, Feb 2023, both "snow, no view" by the station), and one the station passed at the strong bar did not (Mar 2017).
- Base rates, so the camera count is not read as easy: a 6-day stay flown on every possible morning holds a shot morning 244 times in 1451 (17%); a 4-day stay 12%, an 8-day stay 21% (a day not in the file counted as not a shot morning). The loosest cell of the grid is at 61%.

## Step 3. What the camera says about the storms each setting flies into

### Trips with no shot morning: what went wrong

A mechanical reading of the labellers' own columns over the stay (`crlib.why_no_shot`). Every separate trip of the big-forecast grid that had no shot morning or an unknown one, with the number of cells that fly it:

| Decided | Stay | Station | Camera | Why no shot morning | Days never looked at | Camera down | Cells | Each day (* = station strict prize day, =X the aimed clear day, ? never looked at) |
|---|---|---|---|---|---|---|---|---|
| 2017-02-18 | 2017-02-20 to 2017-02-26 | nothing | unknown | days not in the camera file | 7 | 0 | 5 | 20 Feb: ? ; 21 Feb: ? ; 22 Feb=X: ? ; 23 Feb: ? ; 24 Feb: ? ; 25 Feb: ? ; 26 Feb: ? |
| 2017-03-02 | 2017-03-04 to 2017-03-07 | prize | no | near only: white trees and an open sky are both on the labels, the majority still called it one thing short | 0 | 0 | 32 | 04 Mar: no ; 05 Mar: no ; 06 Mar=X: near ; 07 Mar*: near |
| 2017-11-24 | 2017-11-26 to 2017-12-01 | nothing | unknown | no snow cover on the meadow | 3 | 0 | 2 | 26 Nov: no ; 27 Nov=X: no ; 28 Nov: ? ; 29 Nov: no ; 30 Nov: ? ; 01 Dec: ? |
| 2018-01-16 | 2018-01-18 to 2018-01-24 | nothing | unknown | days not in the camera file | 7 | 0 | 4 | 18 Jan: ? ; 19 Jan: ? ; 20 Jan=X: ? ; 21 Jan: ? ; 22 Jan: ? ; 23 Jan: ? ; 24 Jan: ? |
| 2018-01-22 | 2018-01-24 to 2018-01-30 | nothing | unknown | days not in the camera file | 7 | 0 | 5 | 24 Jan: ? ; 25 Jan: ? ; 26 Jan=X: ? ; 27 Jan: ? ; 28 Jan: ? ; 29 Jan: ? ; 30 Jan: ? |
| 2018-03-20 | 2018-03-22 to 2018-03-29 | part | unknown | days not in the camera file | 8 | 0 | 11 | 22 Mar: ? ; 23 Mar: ? ; 24 Mar: ? ; 25 Mar=X: ? ; 26 Mar: ? ; 27 Mar: ? ; 28 Mar: ? ; 29 Mar: ? |
| 2019-01-03 | 2019-01-05 to 2019-01-11 | nothing | unknown | days not in the camera file | 7 | 0 | 4 | 05 Jan: ? ; 06 Jan: ? ; 07 Jan=X: ? ; 08 Jan: ? ; 09 Jan: ? ; 10 Jan: ? ; 11 Jan: ? |
| 2019-03-03 | 2019-03-05 to 2019-03-11 | prize | unknown | days not in the camera file | 5 | 0 | 6 | 05 Mar: ? ; 06 Mar: ? ; 07 Mar: ? ; 08 Mar=X: ? ; 09 Mar: ? ; 10 Mar: no ; 11 Mar*: no |
| 2019-03-24 | 2019-03-26 to 2019-04-02 | nothing | unknown | days not in the camera file | 8 | 0 | 5 | 26 Mar: ? ; 27 Mar: ? ; 28 Mar: ? ; 29 Mar=X: ? ; 30 Mar: ? ; 31 Mar: ? ; 01 Apr: ? ; 02 Apr: ? |
| 2019-12-19 | 2019-12-21 to 2019-12-28 | nothing | unknown | days not in the camera file | 8 | 0 | 1 | 21 Dec: ? ; 22 Dec: ? ; 23 Dec: ? ; 24 Dec=X: ? ; 25 Dec: ? ; 26 Dec: ? ; 27 Dec: ? ; 28 Dec: ? |
| 2019-12-20 | 2019-12-22 to 2019-12-28 | nothing | unknown | days not in the camera file | 7 | 0 | 1 | 22 Dec: ? ; 23 Dec: ? ; 24 Dec=X: ? ; 25 Dec: ? ; 26 Dec: ? ; 27 Dec: ? ; 28 Dec: ? |
| 2020-01-06 | 2020-01-08 to 2020-01-13 | nothing | unknown | days not in the camera file | 5 | 0 | 1 | 08 Jan: ? ; 09 Jan=X: ? ; 10 Jan: ? ; 11 Jan: ? ; 12 Jan: ? ; 13 Jan: no |
| 2020-03-20 | 2020-03-22 to 2020-03-27 | prize | unknown | no snow cover on the meadow | 3 | 0 | 3 | 22 Mar: ? ; 23 Mar: ? ; 24 Mar: ? ; 25 Mar: no ; 26 Mar=X: near ; 27 Mar*: no |
| 2020-12-25 | 2020-12-27 to 2021-01-01 | nothing | unknown | days not in the camera file | 6 | 0 | 2 | 27 Dec: ? ; 28 Dec=X: ? ; 29 Dec: ? ; 30 Dec: ? ; 31 Dec: ? ; 01 Jan: ? |
| 2021-12-19 | 2021-12-21 to 2021-12-28 | prize | unknown | camera down | 4 | 3 | 3 | 21 Dec: ? ; 22 Dec: ? ; 23 Dec: ? ; 24 Dec: ? ; 25 Dec: near ; 26 Dec*: camera down ; 27 Dec=X: camera down ; 28 Dec: camera down |
| 2021-12-20 | 2021-12-22 to 2021-12-28 | prize | unknown | camera down | 3 | 3 | 1 | 22 Dec: ? ; 23 Dec: ? ; 24 Dec: ? ; 25 Dec: near ; 26 Dec*: camera down ; 27 Dec=X: camera down ; 28 Dec: camera down |
| 2021-12-20 | 2021-12-22 to 2021-12-29 | prize | unknown | camera down | 3 | 4 | 2 | 22 Dec: ? ; 23 Dec: ? ; 24 Dec: ? ; 25 Dec: near ; 26 Dec*: camera down ; 27 Dec: camera down ; 28 Dec=X: camera down ; 29 Dec: camera down |
| 2022-03-01 | 2022-03-03 to 2022-03-10 | part | unknown | days not in the camera file | 6 | 2 | 2 | 03 Mar: ? ; 04 Mar: ? ; 05 Mar: camera down ; 06 Mar=X: camera down ; 07 Mar: ? ; 08 Mar: ? ; 09 Mar: ? ; 10 Mar: ? |
| 2022-11-28 | 2022-11-30 to 2022-12-06 | part | unknown | days not in the camera file | 6 | 0 | 2 | 30 Nov: ? ; 01 Dec: ? ; 02 Dec=X: ? ; 03 Dec: ? ; 04 Dec: ? ; 05 Dec: ? ; 06 Dec: no |
| 2022-12-31 | 2023-01-02 to 2023-01-07 | part | unknown | days not in the camera file | 6 | 0 | 4 | 02 Jan: ? ; 03 Jan=X: ? ; 04 Jan: ? ; 05 Jan: ? ; 06 Jan: ? ; 07 Jan: ? |
| 2022-12-31 | 2023-01-02 to 2023-01-10 | part | unknown | days not in the camera file | 9 | 0 | 1 | 02 Jan: ? ; 03 Jan: ? ; 04 Jan: ? ; 05 Jan: ? ; 06 Jan=X: ? ; 07 Jan: ? ; 08 Jan: ? ; 09 Jan: ? ; 10 Jan: ? |
| 2023-03-26 | 2023-03-28 to 2023-04-03 | part | no | no snow cover on the meadow | 0 | 3 | 9 | 28 Mar: no ; 29 Mar: near ; 30 Mar=X: no ; 31 Mar: no ; 01 Apr: camera down ; 02 Apr: camera down ; 03 Apr: camera down |
| 2024-01-29 | 2024-01-31 to 2024-02-07 | nothing | unknown | days not in the camera file | 7 | 0 | 4 | 31 Jan: ? ; 01 Feb: ? ; 02 Feb: no ; 03 Feb=X: ? ; 04 Feb: ? ; 05 Feb: ? ; 06 Feb: ? ; 07 Feb: ? |

Counted over those 23 separate trips: unknown, days not in the camera file: 16; unknown, camera down: 3; unknown, no snow cover on the meadow: 2; no, near only: white trees and an open sky are both on the labels, the majority still called it one thing short: 1; no, no snow cover on the meadow: 1.

- **Only 2 separate trips of the whole big-forecast grid are a camera "no" with every day seen:** decided 2017-03-02 (near only: white trees and an open sky are both on the labels, the majority still called it one thing short); decided 2023-03-26 (no snow cover on the meadow). March 2017 is in nearly every cell (all versions called it): a thin storm; 6 March has white trees, a cover and an opening sky and the majority still said "near". Late March 2023: the meadow never had a full cover.
- **"Sky never opened" and "trees bare by the time it cleared" do not show up as trip failures on the big forecasts.** They are how single mornings fail (191 "near" mornings in the file against 129 "yes"), but a stay that covers the storm's last morning and the day after nearly always finds one morning that works. On the 5-version set they do appear. Its 7 separate camera-"no" trips: decided 2008-02-17 (sky never opened while the trees were white); decided 2010-12-26 (near only: white trees and an open sky are both on the labels, the majority still called it one thing short); decided 2011-03-16 (near only: white trees and an open sky are both on the labels, the majority still called it one thing short); decided 2012-01-17 (sky never opened while the trees were white); decided 2016-03-03 (no snow cover on the meadow); decided 2016-03-03 (trees bare by the time it cleared); decided 2017-03-02 (near only: white trees and an open sky are both on the labels, the majority still called it one thing short).
- **Everything else is "unknown"** (21 separate trips, flown only by the looser cells): by the station 11 "nothing", 5 "part", 5 "prize". The "nothing" ones are trips on which neither station reported snow, so their days were never in the camera set; the "part" ones had an inch or two, on days that are not in the set or whose movies were not fetched. The ones with a station strict prize and no camera confirmation: decided 2019-03-03 (stay 2019-03-05 to 2019-03-11: 10 Mar: no, 11 Mar*: no); decided 2020-03-20 (stay 2020-03-22 to 2020-03-27: 25 Mar: no, 26 Mar=X: near, 27 Mar*: no); decided 2021-12-19 (stay 2021-12-21 to 2021-12-28: 25 Dec: near, 26 Dec*: camera down, 27 Dec=X: camera down, 28 Dec: camera down); decided 2021-12-20 (stay 2021-12-22 to 2021-12-28: 25 Dec: near, 26 Dec*: camera down, 27 Dec=X: camera down, 28 Dec: camera down); decided 2021-12-20 (stay 2021-12-22 to 2021-12-29: 25 Dec: near, 26 Dec*: camera down, 27 Dec: camera down, 28 Dec=X: camera down, 29 Dec: camera down). Where the prize day itself was seen and labelled "no" with a patchy meadow, the station prize was not the scene (the snow was at Hetch Hetchy, standing in for the valley station).

### Trips with a shot morning: which day, and how many

| Setting (* under 10 trips) | Trips | With a shot morning | First shot: 2+ days before the aimed clear day | the day before | on it | the day after | later (the extra days) | Trips with 1 shot morning | with 2 | with 3+ | Shot mornings | per trip | per 100 days on site |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 in, 9 in 10, big * | 8 | 7 | 1 | 1 | 3 | 2 | 0 | 4 | 2 | 1 | 11 | 1.38 | 28 |
| 5 in, 5 of 5, 5-version * | 2 | 2 | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 1 | 4 | 2.00 | 36 |
| 5 in, 6 in 10, big | 15 | 13 | 3 | 1 | 7 | 2 | 0 | 6 | 5 | 2 | 22 | 1.47 | 25 |
| 5 in, 3 of 5, 5-version | 25 | 21 | 5 | 6 | 8 | 1 | 1 | 11 | 6 | 4 | 35 | 1.40 | 23 |
| 3 in, 9 in 10, big | 11 | 10 | 2 | 2 | 4 | 2 | 0 | 4 | 4 | 2 | 18 | 1.64 | 29 |
| 3 in, 5 of 5, 5-version | 16 | 15 | 6 | 2 | 6 | 1 | 0 | 8 | 3 | 4 | 26 | 1.62 | 32 |
| 3 in, 8 in 10, big | 14 | 13 | 2 | 3 | 6 | 2 | 0 | 7 | 4 | 2 | 21 | 1.50 | 26 |
| 3 in, 4 of 5, 5-version | 32 | 27 | 10 | 5 | 9 | 2 | 1 | 17 | 4 | 6 | 45 | 1.41 | 23 |
| 4 in, 7 in 10, big | 13 | 12 | 2 | 2 | 6 | 2 | 0 | 6 | 4 | 2 | 20 | 1.54 | 27 |
| 4 in, 4 of 5, 5-version | 23 | 21 | 8 | 4 | 6 | 2 | 1 | 11 | 4 | 6 | 37 | 1.61 | 29 |
| 3 in, 7 in 10, big | 19 | 17 | 3 | 3 | 7 | 3 | 1 | 10 | 5 | 2 | 26 | 1.37 | 23 |
| 5 in, 5 in 10, big | 19 | 15 | 4 | 1 | 8 | 2 | 0 | 7 | 6 | 2 | 25 | 1.32 | 22 |
| 3 in, 6 in 10, big | 30 | 20 | 5 | 4 | 7 | 3 | 1 | 10 | 7 | 3 | 34 | 1.13 | 18 |
| 3 in, 3 of 5, 5-version | 45 | 31 | 10 | 7 | 11 | 2 | 1 | 19 | 5 | 7 | 52 | 1.16 | 18 |
| 2 in, 5 in 10, big | 41 | 25 | 7 | 5 | 11 | 1 | 1 | 12 | 9 | 4 | 43 | 1.05 | 14 |
| 2 in, 3 of 5, 5-version | 54 | 33 | 11 | 7 | 12 | 2 | 1 | 21 | 5 | 7 | 54 | 1.00 | 15 |

- On the big forecasts the first shot morning comes on the aimed clear day or the day after on 9 of 13 shot trips at 6 in 10, before it (inside the storm) on 4, in the extra days on 0; the split is about the same on every setting. On the 5-version set more come early (11 of 21 before the aimed day, 9 on it or the day after): with five versions the clear day is aimed later than the storm's first break.
- Shot mornings a trip and a day on site are flat across the frontier: 1.38 a trip at the strong setting, 1.47 at 6 in 10, 1.37 at 3 in / 7 in 10; they fall only in the loose cells (1.05 at 2 in / 5 in 10). A lower bar does not buy thinner trips until it starts buying empty ones.

## Step 4. Which forecast quantity predicts a shot morning, storm by storm

Every storm of the camera set the valley camera saw; y = it had a shot morning. The run of the morning 2, 3 and 4 days before the storm's first snow day; per version the storm total on the floor, the snow in the last 12 / 24 h before the first dry day, the 850 hPa temperature at 4 AM of that day, the dry days that follow, the hours from the last snow to sunrise; then medians and shares over the versions (`s3_predictors.py`, definitions in its header). AUC = the chance a shot storm has the larger value (0.5 = no information). Halves: big 2017-21 / 2022-26, 5-version 2009-13 / 2014-19. Thirds are by value.

**Big forecasts:** 49 storms seen, 36 with a shot morning.

| Forecast quantity | AUC, run 2 days before (halves) | 3 days before | 4 days before | Shot storms by thirds of the value, run 2 days before |
|---|---|---|---|---|
| storm total, middle version (in) | 0.77 (0.84 / 0.63) | 0.71 (0.83 / 0.53) | 0.75 (0.90 / 0.54) | 0 to 1.71: 7 of 17 ; 2.04 to 7.99: 15 of 16 ; 8.03 to 23.11: 14 of 16 |
| share of versions with 3 in+ | 0.76 (0.87 / 0.59) | 0.71 (0.81 / 0.55) | 0.73 (0.91 / 0.47) | 0 to 0.33: 8 of 18 ; 0.35 to 0.95: 15 of 16 ; 0.97 to 1: 13 of 15 |
| share with 3 in+ and a dry day after | 0.76 (0.87 / 0.59) | 0.72 (0.81 / 0.56) | 0.73 (0.90 / 0.47) | 0 to 0.32: 8 of 17 ; 0.33 to 0.94: 14 of 16 ; 0.95 to 1: 14 of 16 |
| snow in the last 24 h before the dry day (in) | 0.59 (0.70 / 0.41) | 0.62 (0.68 / 0.62) | 0.51 (0.68 / 0.38) | 0 to 0.32: 11 of 16 ; 0.34 to 0.72: 11 of 16 ; 0.92 to 5.42: 14 of 16 |
| snow in the last 12 h (in) | 0.47 (0.52 / 0.46) | 0.53 (0.58 / 0.53) | 0.48 (0.55 / 0.47) | 0 to 0: 25 of 32 ; 0.03 to 0.5: 11 of 16 |
| 850 hPa temperature at the end (C; lower = colder) | 0.53 (0.54 / 0.54) | 0.53 (0.64 / 0.47) | 0.51 (0.54 / 0.50) | -7.85 to -4.85: 10 of 16 ; -4.56 to -2.7: 14 of 16 ; -2.65 to 6.2: 12 of 16 |
| mean 850 hPa temperature the day after (C) | 0.54 (0.51 / 0.58) | 0.52 (0.54 / 0.45) | 0.49 (0.46 / 0.54) | -3.55 to -0.15: 11 of 16 ; -0.12 to 1.77: 13 of 16 ; 1.83 to 9.06: 12 of 16 |
| hours from the last snow to sunrise | 0.48 (0.39 / 0.60) | 0.43 (0.39 / 0.40) | 0.50 (0.41 / 0.52) | 0 to 9: 25 of 33 ; 12 to 33: 11 of 15 |
| share of versions ending overnight | 0.63 (0.74 / 0.40) | 0.73 (0.77 / 0.64) | 0.64 (0.79 / 0.40) | 0 to 0.42: 11 of 17 ; 0.45 to 0.65: 12 of 16 ; 0.67 to 1: 13 of 16 |
| dry days that follow | 0.56 (0.56 / 0.59) | 0.40 (0.34 / 0.51) | 0.43 (0.39 / 0.43) | 1 to 2: 14 of 22 ; 2.5 to 4: 11 of 11 ; 5 to 7: 11 of 15 |
| length of the storm (h) | 0.69 (0.71 / 0.60) | 0.67 (0.69 / 0.55) | 0.68 (0.72 / 0.56) | 6 to 30: 9 of 16 ; 36 to 66: 17 of 21 ; 72 to 114: 10 of 11 |

| Leave-one-winter-out logistic model | Brier score vs the base rate, run 2 days before (lower is better) | 3 days before | 4 days before |
|---|---|---|---|
| amount | 0.181 vs 0.203 (AUC 0.69) | 0.196 vs 0.203 (AUC 0.59) | 0.189 vs 0.203 (AUC 0.61) |
| amount + cold end | 0.190 vs 0.194 (AUC 0.58) | 0.205 vs 0.194 (AUC 0.41) | 0.199 vs 0.194 (AUC 0.53) |
| amount + cold end + overnight end | 0.201 vs 0.194 (AUC 0.54) | 0.207 vs 0.194 (AUC 0.41) | 0.201 vs 0.194 (AUC 0.54) |
| amount + last 12 h + cold end + overnight end + dry days | 0.197 vs 0.194 (AUC 0.58) | 0.221 vs 0.194 (AUC 0.36) | 0.215 vs 0.194 (AUC 0.46) |
| share 3 in+ with a dry day after | 0.169 vs 0.203 (AUC 0.70) | 0.188 vs 0.203 (AUC 0.62) | 0.192 vs 0.203 (AUC 0.64) |
| share 3 in+ with a dry day after + cold end | 0.177 vs 0.194 (AUC 0.63) | 0.199 vs 0.194 (AUC 0.52) | 0.202 vs 0.194 (AUC 0.53) |

**5-version set:** 73 storms seen, 43 with a shot morning.

| Forecast quantity | AUC, run 2 days before (halves) | 3 days before | 4 days before | Shot storms by thirds of the value, run 2 days before |
|---|---|---|---|---|
| storm total, middle version (in) | 0.74 (0.66 / 0.81) | 0.67 (0.52 / 0.83) | 0.62 (0.62 / 0.61) | 0 to 1.94: 8 of 25 ; 2.04 to 5.45: 16 of 24 ; 5.49 to 21.91: 19 of 24 |
| share of versions with 3 in+ | 0.72 (0.70 / 0.74) | 0.64 (0.50 / 0.79) | 0.67 (0.63 / 0.71) | 0 to 0.2: 10 of 28 ; 0.4 to 1: 33 of 45 |
| share with 3 in+ and a dry day after | 0.73 (0.71 / 0.74) | 0.65 (0.51 / 0.79) | 0.66 (0.62 / 0.70) | 0 to 0.2: 10 of 28 ; 0.4 to 0.8: 16 of 23 ; 1 to 1: 17 of 22 |
| snow in the last 24 h before the dry day (in) | 0.57 (0.47 / 0.69) | 0.65 (0.54 / 0.76) | 0.49 (0.36 / 0.67) | 0 to 0.36: 11 of 24 ; 0.37 to 1.12: 17 of 24 ; 1.3 to 5.75: 15 of 24 |
| snow in the last 12 h (in) | 0.55 (0.46 / 0.63) | 0.52 (0.47 / 0.58) | 0.59 (0.53 / 0.66) | 0 to 0: 24 of 43 ; 0.02 to 0.02: 2 of 5 ; 0.04 to 1.08: 17 of 24 |
| 850 hPa temperature at the end (C; lower = colder) | 0.51 (0.55 / 0.46) | 0.39 (0.41 / 0.36) | 0.51 (0.52 / 0.52) | -11.35 to -6.09: 14 of 24 ; -5.98 to -3.65: 16 of 25 ; -3.6 to 8.67: 13 of 23 |
| mean 850 hPa temperature the day after (C) | 0.42 (0.56 / 0.28) | 0.42 (0.50 / 0.35) | 0.53 (0.56 / 0.52) | -7.16 to -0.85: 15 of 24 ; -0.43 to 2.05: 16 of 24 ; 2.1 to 7.83: 12 of 24 |
| hours from the last snow to sunrise | 0.47 (0.53 / 0.41) | 0.42 (0.50 / 0.34) | 0.40 (0.52 / 0.25) | 3 to 9: 27 of 47 ; 12 to 12: 1 of 1 ; 15 to 48: 15 of 24 |
| share of versions ending overnight | 0.58 (0.47 / 0.69) | 0.64 (0.48 / 0.80) | 0.55 (0.41 / 0.68) | 0 to 0.4: 19 of 33 ; 0.6 to 0.6: 7 of 16 ; 0.8 to 1: 17 of 24 |
| dry days that follow | 0.54 (0.39 / 0.68) | 0.52 (0.47 / 0.57) | 0.42 (0.41 / 0.46) | 1 to 2: 18 of 34 ; 2.5 to 4: 14 of 18 ; 5 to 7: 11 of 20 |
| length of the storm (h) | 0.56 (0.51 / 0.58) | 0.59 (0.55 / 0.62) | 0.58 (0.59 / 0.55) | 12 to 30: 14 of 27 ; 36 to 60: 14 of 21 ; 66 to 138: 15 of 24 |

| Leave-one-winter-out logistic model | Brier score vs the base rate, run 2 days before (lower is better) | 3 days before | 4 days before |
|---|---|---|---|
| amount | 0.221 vs 0.244 (AUC 0.70) | 0.244 vs 0.244 (AUC 0.60) | 0.238 vs 0.246 (AUC 0.57) |
| amount + cold end | 0.234 vs 0.243 (AUC 0.63) | 0.247 vs 0.243 (AUC 0.53) | 0.246 vs 0.244 (AUC 0.55) |
| amount + cold end + overnight end | 0.235 vs 0.243 (AUC 0.61) | 0.251 vs 0.243 (AUC 0.51) | 0.250 vs 0.244 (AUC 0.55) |
| amount + last 12 h + cold end + overnight end + dry days | 0.263 vs 0.243 (AUC 0.52) | 0.268 vs 0.243 (AUC 0.44) | 0.267 vs 0.244 (AUC 0.53) |
| share 3 in+ with a dry day after | 0.203 vs 0.244 (AUC 0.70) | 0.231 vs 0.244 (AUC 0.62) | 0.239 vs 0.246 (AUC 0.60) |
| share 3 in+ with a dry day after + cold end | 0.215 vs 0.243 (AUC 0.68) | 0.237 vs 0.243 (AUC 0.60) | 0.247 vs 0.244 (AUC 0.56) |

- **The amount is the predictor.** Big: a middle forecast up to 1.71 in: 7 of 17 storms had a shot morning; 2.04 to 7.99 in: 15 of 16; over that: 14 of 16. 5-version: 8 of 25, 16 of 24, 19 of 24. The step is at about 2 in, not at 5 in: a storm forecast at 2 to 8 in was a shot storm as often as one forecast at 8 in or more on the big forecasts. (This is storms, not trips: most of those 2-5 in storms could not be flown, because the dry-day and travel-timing tests fail.) The signal is weaker in 2022-26 than in 2017-21 on the big forecasts and the other way round on the 5-version set.
- **A colder ending does not predict a shot storm** (850 hPa temperature at the end: AUC 0.39 to 0.53 over the three leads and both sets, where 0.5 is no information and under 0.5 would mean colder is better; by thirds flat). **Snow ending overnight does not either** (hours from the last snow to sunrise: AUC 0.40 to 0.50). Snow in the last 12 hours: AUC 0.47 to 0.59. Dry days that follow: 0.40 to 0.56. Adding the cold end and the overnight end to the amount makes the leave-one-winter-out fit worse than the amount alone in 6 of 6 set-and-lead combinations and worse than the plain base rate in 5.

**The truth side of the photographers' claim** (camera and station, no forecast):

| Mornings with white trees at 08-10 h | Still white at noon | Shot mornings among them |
|---|---|---|
| all mornings with white trees at 08-10 h | 186 of 232 (80%) | 123 |
| day maximum 0 C or lower | 13 of 16 (81%) | 9 |
| day maximum 0 to 3 C | 70 of 75 (93%) | 34 |
| day maximum 3 to 6 C | 30 of 35 (86%) | 21 |
| day maximum over 6 C | 9 of 27 (33%) | 14 |
| day maximum not reported | 64 of 79 (81%) | 45 |
| sky open at 08-10 h (clear / partly) | 86 of 117 (74%) | 92 |
| sky closed at 08-10 h (overcast / socked) | 100 of 115 (87%) | 31 |
| sky open at 08-10 h and day maximum over 3 C | 21 of 34 (62%) | 25 |
| sky open at 08-10 h and day maximum 3 C or lower | 33 of 40 (82%) | 33 |

| Storm morning, valley station | Shot morning | Near | Mornings seen | Trees white at 08-10 h |
|---|---|---|---|---|
| last snow report morning: all | 61 | 32 | 110 | 81 |
| last snow report morning: morning minimum -5 C or lower | 12 | 6 | 21 | 16 |
| last snow report morning: morning minimum -5 to -2 C | 14 | 6 | 22 | 17 |
| last snow report morning: morning minimum over -2 C | 15 | 10 | 36 | 21 |
| last snow report morning: day maximum 3 C or lower | 19 | 6 | 28 | 24 |
| last snow report morning: day maximum over 3 C | 22 | 16 | 51 | 31 |
| the morning after the last snow report: all | 15 | 40 | 110 | 28 |
| the morning after the last snow report: morning minimum -5 C or lower | 8 | 10 | 24 | 11 |
| the morning after the last snow report: morning minimum -5 to -2 C | 0 | 10 | 29 | 2 |
| the morning after the last snow report: morning minimum over -2 C | 3 | 3 | 23 | 5 |
| the morning after the last snow report: day maximum 3 C or lower | 7 | 6 | 15 | 11 |
| the morning after the last snow report: day maximum over 3 C | 3 | 12 | 56 | 7 |

| When the precipitation ended (hourly reanalysis), before the last snow report morning | Storm had a shot morning | Storms | Shot on that last morning itself |
|---|---|---|---|
| all storms with hourly data | 71 | 113 | 62 |
| last precipitation within 3 h before sunrise of the last report morning | 16 | 21 | 14 |
| 3 to 9 h before sunrise (ended overnight) | 17 | 26 | 16 |
| 9 to 15 h before sunrise (ended the evening before) | 10 | 22 | 10 |
| over 15 h before sunrise (ended the day before or earlier) | 28 | 44 | 22 |
| 3 in+ storms: ended within 9 h of sunrise | 28 | 37 | 25 |
| 3 in+ storms: ended over 9 h before sunrise | 32 | 48 | 27 |

- The claim is true and it is about the **day after**, not about whether the storm gives a shot at all. White trees at 08-10 h are still white at noon on 186 of 232 mornings, and on 9 of 27 when the day's maximum goes over 6 C. The morning after the last snow report is a shot morning on 7 of 15 when the day stayed at 3 C or lower and on 3 of 56 when it did not. But the storm's own last morning is a shot morning on 61 of 110 whatever the temperature, and that is where the shot storms come from. So cold buys a second morning, not the first.
- When the precipitation ended carries no signal for the storm (AUC 0.53).

**Would such a term have sorted the lower-bar calls?** The same quantities on the decision morning of every call (first snow day = the day after tomorrow). AUC for a trip with a shot morning; unknown counted as no, and unknown left out:

| Calls | n | Camera yes | no | unknown | share of versions | storm total | temperature at the end (under 0.5 = colder is better) | hours to sunrise | last 12 h | dry days |
|---|---|---|---|---|---|---|---|---|---|---|
| the POSSIBLE band (6 to under 9 in 10 at 5 in), big | 8 | 7 | 1 | 0 | 0.57 / 0.57 | 0.57 / 0.57 | 0.14 / 0.14 | 0.14 / 0.14 | 0.64 / 0.64 | 0.36 / 0.36 |
| the same band on the 5-version set (3 or 4 of 5) | 23 | 19 | 4 | 0 | 0.79 / 0.79 | 0.88 / 0.88 | 0.25 / 0.25 | 0.42 / 0.42 | 0.55 / 0.55 | 0.52 / 0.52 |
| every call at 5 in, 5 in 10 or more, big | 19 | 15 | 2 | 2 | 0.65 / 0.35 | 0.72 / 0.5 | 0.27 / 0.4 | 0.57 / 0.35 | 0.35 / 0.47 | 0.6 / 0.3 |
| every call at 3 in, 6 in 10 or more, big | 30 | 20 | 2 | 8 | 0.84 / 0.51 | 0.79 / 0.38 | 0.25 / 0.5 | 0.71 / 0.35 | 0.23 / 0.46 | 0.59 / 0.33 |
| every call at 3 in, 5 in 10 or more, big | 34 | 22 | 2 | 10 | 0.8 / 0.44 | 0.78 / 0.34 | 0.21 / 0.52 | 0.59 / 0.33 | 0.34 / 0.51 | 0.59 / 0.34 |
| every call at 2 in, 5 in 10 or more, big (the widest cell) | 41 | 25 | 2 | 14 | 0.69 / 0.44 | 0.67 / 0.3 | 0.4 / 0.64 | 0.53 / 0.33 | 0.47 / 0.54 | 0.39 / 0.25 |
| the widest cell on the 5-version set | 54 | 33 | 6 | 15 | 0.64 / 0.43 | 0.69 / 0.59 | 0.35 / 0.37 | 0.44 / 0.38 | 0.56 / 0.55 | 0.44 / 0.45 |
| every call at 3 in, 3 of 5 or more, 5-version set | 45 | 31 | 5 | 9 | 0.8 / 0.63 | 0.7 / 0.61 | 0.32 / 0.25 | 0.43 / 0.34 | 0.56 / 0.59 | 0.51 / 0.51 |

- **The 6 to 8 in 10 calls cannot be sorted, because there is almost nothing to sort:** 7 of 8 had a shot morning. The one that did not (decided 2023-03-26) had a forecast middle total of 7.3 in, an end at -3.7 C and 100% of versions with 3 in+ and a dry day after: nothing in the forecast marks it. What marks it is the date (late March).
- On the 5-version set the same band has 4 misses in 23. The storm total sorts them (AUC 0.88: 11 of the 11 calls with a middle total of 6 in+ had a shot morning), and a warm end goes with the misses (5 shot of 8 with the end over -3 C, 14 of 15 colder).

| Calls | Forecast end warmer than -3 C at 850 hPa: shot / no / unknown | Colder: shot / no / unknown |
|---|---|---|
| 5 in at 5 in 10 or more, big | 2 / 0 / 1 of 3 | 13 / 2 / 1 of 16 |
| 3 in at 5 in 10 or more, big | 5 / 0 / 8 of 13 | 17 / 2 / 2 of 21 |
| 2 in at 5 in 10 or more, big | 11 / 0 / 9 of 20 | 14 / 2 / 5 of 21 |
| 5 in at 3 or 4 of 5, 5-version | 5 / 3 / 0 of 8 | 14 / 1 / 0 of 15 |
| 3 in at 3 of 5 or more, 5-version | 10 / 4 / 3 of 17 | 21 / 1 / 6 of 28 |
| 2 in at 3 of 5 or more, 5-version | 11 / 4 / 7 of 22 | 22 / 2 / 8 of 32 |

- On the loose cells a warm end goes with "unknown" trips, i.e. storms on which neither station reported snow (they rained). With the unknown trips left out the split is gone on the big forecasts and stays on the 5-version set. The -3 C line was picked once, before looking, and not tuned; it is the watcher's rain-risk line seen another way, and on the big forecasts it rests entirely on days nobody has looked at.

## Step 5. The stay

R = the morning whose station report holds the storm's last snow. The camera file has every storm day and the two mornings after; later mornings only by chance.

| Storms | n | Shot mornings | 2+ mornings before R | R-1 | R (last snow report morning) | R+1 | R+2 | First shot morning: before R / on R / R+1 / R+2 | Storms by number of shot mornings |
|---|---|---|---|---|---|---|---|---|---|
| all 71 shot storms | 71 | 116 | 20 | 10 | 62 | 15 | 9 | 23 / 47 / 1 / 0 | 1: 44 ; 2: 15 ; 3: 6 ; 4: 6 |
| shot storms of 5 in+ | 46 | 84 | 20 | 9 | 39 | 9 | 7 | 22 / 24 / 0 / 0 | 1: 25 ; 2: 10 ; 3: 5 ; 4: 6 |
| shot storms under 5 in | 25 | 32 | 0 | 1 | 23 | 6 | 2 | 1 / 23 / 1 / 0 | 1: 19 ; 2: 5 ; 3: 1 |
| shot storms 2017-2026 | 40 | 63 | 9 | 6 | 36 | 8 | 4 | 12 / 27 / 1 / 0 | 1: 25 ; 2: 10 ; 3: 2 ; 4: 3 |
| shot storms 2009-2016 | 31 | 53 | 11 | 4 | 26 | 7 | 5 | 11 / 20 / 0 / 0 | 1: 19 ; 2: 5 ; 3: 4 ; 4: 3 |

Chance that a morning is a shot morning, all 115 storms seen: R-3: 5 of 17 ; R-2: 10 of 27 ; R-1: 10 of 51 ; R: 62 of 112 ; R+1: 15 of 110 ; R+2: 9 of 98. Mornings R+3 and R+4 that happen to be in the file and belong to no later storm: 0 of 16 and 1 of 11.

Stay rules with perfect knowledge of the storm's dates (an upper bound; arrive the day before the first snow day), on every storm seen, shot or not:

| Stay rule | Days on site, 115 storms | a storm | Shot mornings | Storms with a shot | Shot mornings per 100 days | Storms of 5 in+: shot mornings / days (per 100) | per 100 days, 2009-16 | 2017-26 |
|---|---|---|---|---|---|---|---|---|
| leave before the last snow report morning | 237 | 2.1 | 32 | 24 | 13.5 | 30 / 166 (18.1) | 14.5 | 12.5 |
| through the last snow report morning R | 352 | 3.1 | 94 | 71 | 26.7 | 69 / 224 (30.8) | 24.6 | 28.8 |
| through R+1 | 467 | 4.1 | 109 | 72 | 23.3 | 78 / 282 (27.7) | 21.5 | 25.2 |
| through R+2 | 582 | 5.1 | 118 | 72 | 20.3 | 85 / 340 (25.0) | 18.9 | 21.6 |
| through R+3 (R+3 mostly not in the file) | 697 | 6.1 | 120 | 73 | 17.2 | 87 / 398 (21.9) | 16.0 | 18.4 |
| leave the day after the first shot morning, else through R+1 | 341 | 3.0 | 72 | 72 | 21.1 | 46 / 183 (25.1) | 18.2 | 24.2 |
| the same, else through R+2 | 384 | 3.3 | 72 | 72 | 18.8 | 46 / 195 (23.6) | 15.8 | 22.0 |
| leave the day after the second shot morning, else through R+1 | 437 | 3.8 | 98 | 72 | 22.4 | 67 / 252 (26.6) | 20.3 | 24.5 |
| the same, else through R+2 | 526 | 4.6 | 99 | 72 | 18.8 | 67 / 289 (23.2) | 16.7 | 20.9 |
| the same, else through R+3 | 614 | 5.3 | 100 | 73 | 16.3 | 68 / 326 (20.9) | 14.6 | 18.0 |

The rule's own trips, relative to the aimed clear day X (the stored stay is "through X+1"):

| Trips (* under 10) | n | Through X: shot trips / shot mornings / days | Through X+1 (stored) | Through X+2 | Through X+3 | Leave the day after the first shot morning, else X+1 | After the second, else X+1 | Is X+2 a shot morning |
|---|---|---|---|---|---|---|---|---|
| 5 in at 0.9, big * | 8 | 5 / 6 / 32 | **7 / 11 / 40** | 7 / 12 / 48 | 7 / 13 / 56 (2 not in the file) | 7 / 7 / 31 | 7 / 10 / 39 | 1 of 8 seen (0 not in the file) |
| 5 in at 0.6, big | 15 | 11 / 13 / 64 | **13 / 21 / 79** | 13 / 23 / 94 | 13 / 24 / 109 (6 not in the file) | 13 / 13 / 56 | 13 / 20 / 76 | 2 of 14 seen (0 not in the file) |
| 3 in at 0.9, big | 11 | 8 / 10 / 46 | **10 / 17 / 57** | 10 / 19 / 68 | 10 / 20 / 79 (3 not in the file) | 10 / 10 / 41 | 10 / 16 / 55 | 2 of 11 seen (0 not in the file) |
| 3 in at 0.7, big | 19 | 13 / 16 / 78 | **16 / 24 / 97** | 16 / 26 / 116 | 17 / 28 / 135 (23 not in the file) | 16 / 16 / 73 | 16 / 23 / 94 | 2 of 17 seen (2 not in the file) |
| 5 in at 0.6, 5-version | 25 | 19 / 28 / 107 | **20 / 33 / 132** | 21 / 39 / 157 | 21 / 43 / 182 (12 not in the file) | 20 / 20 / 94 | 20 / 30 / 122 | 6 of 24 seen (0 not in the file) |
| 3 in at 0.9, 5-version | 16 | 14 / 19 / 61 | **15 / 26 / 77** | 15 / 32 / 93 | 15 / 34 / 109 (16 not in the file) | 15 / 15 / 45 | 15 / 22 / 70 | 6 of 14 seen (2 not in the file) |
| 3 in at 0.7, 5-version | 32 | 24 / 35 / 147 | **26 / 44 / 179** | 27 / 53 / 211 | 27 / 57 / 243 (45 not in the file) | 26 / 26 / 117 | 26 / 36 / 162 | 9 of 27 seen (5 not in the file) |

- **Where the shot mornings fall:** 62 of 116 on the last snow report morning, 30 on earlier mornings of the storm, 15 the morning after, 9 two after. 70 of 71 shot storms have their first shot morning by R. Storms under 5 in almost never give one before R (1 of 25) and rarely after.
- **Most shot mornings per day on site, with perfect knowledge:** stay through the last snow morning and leave (26.7 per 100 days, 71 storms with a shot). Each further day adds little: R+1 +15 shot mornings for +115 days, R+2 +9. "Leave the day after the first shot morning" keeps every storm for 341 days against 467, at the price of the second and third shot mornings (72 against 109).
- **In practice the last snow morning is not known ahead; the forecast clear day X is its stand-in and it lands on R or R+1.** That is why the stored "through X+1" is right: leaving on X loses 8 of 21 shot mornings and 2 of 13 shot trips at 6 in 10 (5 of 11 and 2 of 7 at the strong setting).
- **Leaving on X+1 instead of X+2 loses** 2 shot mornings in 15 trips and no trip on the big forecasts (1 in 8 at the strong setting), for 15 more days on site; on the 5-version set 6 shot mornings and 1 trip in 25 (with five versions the clear day is aimed less sharply). X+2 is in the file for all but one of these trips, so this does not hang on missing days.
- **Leaving the day after the first shot morning** keeps every shot trip and saves 23 of 79 days at 6 in 10, giving up 8 further shot mornings. That is Phil's choice on the spot, not a rule: he can see the morning.

## Step 6. The heads-up and "possible" levels by camera

Every morning's level from the live watcher's own code replayed on the stored files (`s5_levels.py`, as `replay_fly.py`), American forecast, Jan 2017 - Mar 2026: 1451 mornings. Shot = a camera shot morning on any of the next 8 days. The replay agrees with the test's own functions on all but 8 mornings, all of them LATE readings for a clear day 2 days ahead (the watcher reads LATE outside the 3-8 window too).

| Level that morning (* under 10) | Mornings | A shot morning within 8 days | None | Unknown | 2017-21 | 2022-26 |
|---|---|---|---|---|---|---|
| FLY TOMORROW * | 8 | 7 (88%) | 1 | 0 | 3/4 | 4/4 |
| POSSIBLE * | 9 | 8 (89%) | 1 | 0 | 4/4 | 4/5 |
| HEADS-UP | 33 | 27 (82%) | 5 | 1 | 12/15 | 15/18 |
| LATE | 89 | 76 (85%) | 9 | 4 | 43/48 | 33/41 |
| UNDER THE BAR | 21 | 12 (57%) | 5 | 4 | 9/13 | 3/8 |
| WATCHING | 115 | 51 (44%) | 45 | 19 | 28/65 | 23/50 |
| none | 1176 | 123 (10%) | 966 | 87 | 45/546 | 78/630 |
| any morning | 1451 | 304 (21%) | 1032 | 115 |  |  |

| Episodes (runs of mornings at the level) | Episodes | Followed by a shot morning within 8 days | with the park open that morning | Went on to FLY TOMORROW | to FLY TOMORROW or POSSIBLE | only to LATE | 2017-21 | 2022-26 |
|---|---|---|---|---|---|---|---|---|
| FLY TOMORROW * | 8 | 7 (88%) | 6 | 0 | 1 | 7 | 3/4 | 4/4 |
| POSSIBLE * | 9 | 8 (89%) | 6 | 1 | 1 | 8 | 4/4 | 4/5 |
| HEADS-UP | 17 | 13 (76%) | 11 | 9 | 13 | 2 | 6/9 | 7/8 |
| LATE | 29 | 24 (83%) | 21 | 1 | 3 | 24 | 14/17 | 10/12 |

- **HEADS-UP:** the message says "about half of these went on to a fly-tomorrow call". Reproduced: 9 of 17 episodes. By camera a heads-up is worth more than that sentence suggests: 13 of 17 episodes were followed by a shot morning within 8 days (11 with the park open, 1 unknown). 13 of the 17 went on to a FLY TOMORROW or POSSIBLE morning and 2 more only to LATE (the storm came, too fast to fly for).
- **POSSIBLE:** the message says "4 or 5 of 8-9 got the prize on paper, 2 of 8 with the park open: about a 1 in 4 bet". The 8 POSSIBLE episodes that never became a strong call: a shot morning within 8 days on 7, with the park open on 5. As trips (stay as the rule would fly it): 7 of 8 with a shot morning, 5 with the park open, 6 on a morning all three labellers agreed on. The two closure cases (Jan 2021, Mar 2023) are real losses: the scene was there and he could not have been.
- **LATE:** 24 of 29 LATE episodes had a shot morning within 8 days (21 with the park open). The storms the rule sees but cannot fly for by its timing are nearly all shot storms. This is the largest pool of shot mornings the rule leaves, and it is the "drive in late" question the investigations already answered (access, not the forecast, is the problem).
- Both forecasts as live, Nov 2023 - Mar 2026 (454 mornings): FLY TOMORROW 3 of 3, POSSIBLE 1 of 2 (the other is 22 Dec 2025, unknown), HEADS-UP 9 of 11. Too few to say more than "the same".

## Step 7. The European ensemble alone, and either forecast

`s6_european.py`, on `eulib` (WB2 months Jan 2016 - Mar 2023 + the stored files from Nov 2023), mornings from 1 Jan 2017, each forecast on its own timing. **Temperature gaps are interpolated in time** (a missing 850 hPa temperature is the straight line between its nearest known neighbours on both sides, bracket up to 36 h; the project's reader takes a single neighbour as it is). Member-hours filled: bracket 12 h: 1336116; bracket 18 h: 34850; bracket 24 h: 9552; bracket 30 h: 2650; bracket 36 h: 500; edge of the run, one neighbour 6 h away (project rule): 81153. The project's reading is run beside it.

| Setting (* under 10 trips) | Trips | A winter | Strict prize | Park-open prize | Camera: shot-morning trips | no | unknown | Shot with park open | Shot storms of 40 / of 26 | Days on site | Shot mornings | 2017-21 | 2022-26 | Led by | Days not in the file | Project temperature reading: trips / prize / camera yes / no / unknown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 in, 9 in 10, American alone * | 8 | 0.8 | 8 | 7 | **7** | 1 | 0 | 6 | 7 / 7 | 40 | 11 | 3/4 | 4/4 | American 8 | 0 | 8 / 8 / 7 / 1 / 0 |
| 5 in, 9 in 10, European alone * | 1 | 0.1 | 1 | 1 | **1** | 0 | 0 | 1 | 1 / 1 | 6 | 1 | 1/1 | 0/0 | European 1 | 0 | 1 / 1 / 1 / 0 / 0 |
| 5 in, 9 in 10, either forecast * | 8 | 0.8 | 8 | 7 | **7** | 1 | 0 | 6 | 7 / 7 | 40 | 11 | 3/4 | 4/4 | American 8 | 0 | 8 / 8 / 7 / 1 / 0 |
| 5 in, 6 in 10, American alone | 15 | 1.6 | 12 | 9 | **13** | 2 | 0 | 10 | 13 / 13 | 88 | 22 | 6/7 | 7/8 | American 15 | 0 | 15 / 12 / 13 / 2 / 0 |
| 5 in, 6 in 10, European alone | 16 | 1.7 | 12 | 9 | **13** | 2 | 1 | 10 | 14 / 14 | 107 | 24 | 7/8 | 6/8 | European 16 | 9 | 14 / 9 / 11 / 1 / 2 |
| 5 in, 6 in 10, either forecast | 18 | 1.9 | 14 | 11 | **15** | 2 | 1 | 12 | 16 / 16 | 116 | 27 | 7/8 | 8/10 | American 11, European 7 | 9 | 19 / 14 / 15 / 2 / 2 |
| 3 in, 9 in 10, American alone | 11 | 1.1 | 9 | 8 | **10** | 1 | 0 | 9 | 10 / 10 | 63 | 18 | 4/5 | 6/6 | American 11 | 0 | 11 / 9 / 10 / 1 / 0 |
| 3 in, 9 in 10, European alone * | 7 | 0.7 | 6 | 6 | **5** | 1 | 1 | 5 | 5 / 5 | 36 | 8 | 4/5 | 1/2 | European 7 | 9 | 6 / 4 / 4 / 0 / 2 |
| 3 in, 9 in 10, either forecast | 14 | 1.5 | 11 | 10 | **12** | 1 | 1 | 11 | 12 / 12 | 78 | 21 | 5/6 | 7/8 | American 11, European 3 | 9 | 15 / 11 / 12 / 1 / 2 |
| 3 in, 6 in 10, American alone | 30 | 3.1 | 20 | 17 | **20** | 2 | 8 | 17 | 21 / 20 | 191 | 34 | 10/16 | 10/14 | American 30 | 62 | 30 / 20 / 20 / 2 / 8 |
| 3 in, 6 in 10, European alone | 25 | 2.6 | 17 | 14 | **17** | 2 | 6 | 14 | 18 / 16 | 172 | 31 | 10/13 | 7/12 | European 25 | 53 | 23 / 15 / 15 / 2 / 6 |
| 3 in, 6 in 10, either forecast | 35 | 3.6 | 22 | 19 | **21** | 2 | 12 | 18 | 23 / 20 | 245 | 38 | 11/18 | 10/17 | American 22, European 13 | 97 | 35 / 22 / 21 / 2 / 12 |

- American alone through the two-forecast machinery reproduces step 1 (yes).
- **Strong (5 in, 9 in 10):** the European alone fires 1 time (26 Feb 2018, a shot morning; the American fired the same morning). Either forecast = the same 8 trips. Nothing to add.
- **6 in 10:** the European alone gives 16 trips, 13 with a shot morning, 2 no, 1 unknown: the same quality as the American (13 of 15). Either forecast: 18 trips, 15 with a shot morning (12 with the park open), 2 no, 1 unknown: +3 trips and +2 shot trips over the American alone.
- **3 in at 9 in 10:** European alone 7 trips, 5 shot, 1 no, 1 unknown; either 14 trips, 12 shot, against the American's 10 of 11.
- **The temperature reading matters for the European set.** With gaps interpolated in time the European 6 in 10 list gains 16 Jan 2017 and 2 Mar 2017 (mornings the project's reader cannot judge) and 1 Mar 2023, and loses 2 Feb 2023: 16 trips / 12 prizes against 14 / 9 with the project's reader (the European study's 14 / 9). Trips that differ: 5 in | 0.6 | E: only interpolated ['2017-01-16', '2017-03-02', '2023-03-01'], only project ['2023-02-02']; 5 in | 0.6 | A|E: only interpolated ['2023-03-01'], only project ['2023-02-02', '2023-03-02']; 3 in | 0.9 | E: only interpolated ['2017-01-16', '2017-03-02'], only project ['2023-02-02']; 3 in | 0.9 | A|E: only interpolated [], only project ['2023-02-02']; 3 in | 0.6 | E: only interpolated ['2017-01-16', '2023-03-01'], only project []; 3 in | 0.6 | A|E: only interpolated ['2023-03-01'], only project ['2023-03-02'].
- Either-forecast trips at 6 in 10 without a shot morning: decided 2017-03-02 (led by the American, station prize, camera no, 0 days not in the file); decided 2022-11-29 (led by the European, station part, camera unknown, 5 days not in the file); decided 2023-03-26 (led by the American, station part, camera no, 0 days not in the file).

## Step 8. Does the live rule stand, and what has real support

The test for "real support": the change holds in both halves (2017-21 and 2022-26), the 5-version set does not contradict it, and it does not rest on one or two trips or on days nobody has looked at.

| Change | Camera evidence (halves) | Verdict | What it buys | Camera days to fetch |
|---|---|---|---|---|
| Keep the strong call as it is (5 in, 9 in 10, 3-8, fly tomorrow, stay through the clear day + 1) | 7 of 8 by camera (3/4, 4/4); on the frontier; no cell beats it at its trip count | stands | nothing new | none |
| Keep the POSSIBLE bar at 6 in 10, the HEADS-UP bar at 5 in 10 and the 3-8 window | between 5 and 6 in 10 (5 in) the grid adds 4 trips: 2 with a shot morning, 2 unknown, 0 no; the 2-8 window gives the same trips as 3-8 | stand | nothing new | 14 days |
| Quote POSSIBLE by camera in the message (and let Phil decide whether to fly on it) | 7 of 8 (3/3, 4/5); 5-version 19 of 23; park open 5 of 8 | supported (a rate from 8 trips) | +7 trips, +6 shot trips, +11 shot mornings in 9.6 winters if flown | none (every stay day is in the file) |
| Quote HEADS-UP by camera | 13 of 17 episodes (6/9, 7/8) | supported | no trips: information | none |
| "Shoot the last snow morning" wording | 70 of 71 shot storms; both periods | supported | no trips | none |
| Lower the snow bar at the strong share (3 in at 9 in 10) | 10 of 11 (4/5, 6/6); 5-version 15 of 16 | holds, but the 3 added trips are storms the message already calls POSSIBLE: same thing as the row above | +3 trips, +3 shot trips, +7 shot mornings | big: none; 5-version: 4 days |
| A wider net near 2 trips a winter (3 in at 7 in 10) | 17 of 19, 1 unknown (8/10, 9/9); 5-version 27 of 32 | a lead: ahead of 5 in at 5 in 10 by 2 trips only | +4 trips, +4 shot trips, +4 shot mornings over flying POSSIBLE | 16 days (4 trips) |
| A cold-end or overnight-end term | no signal storm by storm in either set; truth side: cold buys the day after, not the storm | not supported | - | - |
| A longer stay (through X+2) | +2 shot mornings in 15 trips, no trip; 5-version +6 and 1 trip | not worth a rule; the two sets disagree on size | - | 0 days (big, 6 in 10); 0 (5-version) |
| Either forecast at 6 in 10 | 15 of 18 (7/8, 8/10) | a lead: 3 trips, one of them unknown | +3 trips, +2 shot trips | 9 days |

**Camera days to fetch and label** (`missing_days.txt`, 371 days):

- Group A, 22 days: a stay day of a big-forecast cell at or under about 2.4 trips a winter (the frontier cells): settles the frontier.
- Group B, 12 days: a stay day of a European-led trip in the key either-forecast cells.
- Group C, 27 days: a planned stay day of a morning the station cannot grade (the Dec 2025 storm on the big sets; five storms on the 5-version set).
- Group D, 9 days: the second or third day after the aimed clear day of a trip of the key big-forecast cells (the stay question).
- Group E, 145 days: a stay day, or the second / third day after the aimed clear day, of a looser big-forecast or European cell (the grid below the frontier).
- Group F, 105 days: a stay day (or the second / third day after the aimed clear day) on the 5-version set only.
- Group G, 51 days: the third morning after a storm's last snow report (the storm-level stay question only).

Group A, the 22 days that settle the frontier cells: 2018-03-22, 2018-03-23, 2018-03-24, 2018-03-25, 2018-03-26, 2018-03-27, 2018-03-28, 2018-03-29, 2018-11-27, 2018-11-28, 2018-11-29, 2018-11-30, 2021-12-21, 2021-12-22, 2021-12-23, 2021-12-24, 2022-11-06, 2022-11-07, 2022-11-08, 2023-01-13, 2023-01-14, 2025-03-05.

## Limits

- **Small numbers everywhere.** 8 strong trips, 15 at 6 in 10, 8 in the possible band; 40 shot storms. Every cell under 10 trips is marked. Ranges (90%): strong 59% to 97%, 6 in 10 67% to 95%, possible band 59% to 97% (5-version band 66% to 92%), 3 in at 7 in 10 73% to 96%.
- **The grid is 72 cells on the ten winters every earlier test used.** The frontier is read as a whole; no cell is put forward as a winner, and one cell ahead by one or two trips will happen by luck.
- **The camera label is softer than it looks.** By the eye audit (`camera_truth/checks/eye_audit_NOTES.md`, quoted, not recomputed) a majority "yes" was the scene on 33 of 40 mornings (the other 7 "near", none "no"), and a photographer would be fully happy on 30 of 40. Labellers worked from small tiles; 16 of the 129 yes mornings have a sky that never opens by noon on the labels. A trip with one two-vote yes morning is a weaker "yes" than the table shows; the "all 3 labellers" column is the stricter count.
- **"A shot morning in the stay" is a wide target.** A 6-day stay catches one 17% of the time with no forecast at all, and a shot morning inside the storm (a break) counts the same as the clear morning after.
- **Storm days listed and never fetched.** 54 storm days are in the camera file with no usable valley picture only because the second round of fetching stopped at its cap (not because the camera was down). This study counts them as never looked at. 13 of the 128 storms were not seen at all; 13 of those have such days (11 of them storms under 3 in, 11 in 2017-2026), and 5 storms counted here as "no shot morning" have one or more. So the 71 shot storms (40 in 2017-2026) are a floor, short by a few small storms, and 36 of these days sit inside a stay of some variant (marked in `missing_days.txt`).
- **Unknown days.** The camera set holds the days of the stored rules' trips, the test's prize days, the storms of 1 in+ since Nov 2008 and 40 control days. A new setting flies on other days: 371 of them are needed somewhere in this study. Up to 1.5 trips a winter nothing hangs on them; near 2 a winter one or two trips do; below that most trips do. The Dec 2025 storm is ungraded by the station and nearly unseen by the camera.
- **Closures.** A shot morning with the park closed is no use. The park-open columns use `truth/closures.csv`, which is the closures found, not a complete record, and no road closure or chain control is counted.
- **Stay.** The stored stay is extended by the STATION prize (up to 3 more days while no strict prize has come). The camera-decided stay and the planned stay are in the JSON and change no conclusion. Storm-level stay rules use perfect knowledge of the storm's dates.
- **The storm predictor** uses 49 storms (big) and 73 (5-version), the storm window is searched a day either side of the truth, and the 850 hPa temperature stands in for the valley floor. The reanalysis end time is hourly model precipitation, not an observation.
- **The European set**: 50 versions against 51, a different grid before 29 Feb 2024, stored runs end at hour 234 (no target 8 days ahead), and the dry test was set on the American model.
- **The 5-version set** has three share levels and stays from 2007 only where the camera file has them; storm coverage there starts in Nov 2008.

## Files

`crlib.py` harness (trips by `arrive.simulate` untouched; the camera grade; tallies). `s0_reproduce.py` -> `results_s0_reproduce.json`, `out_s0_reproduce.txt`. `s1_grid.py` -> `results_grid.json`, `results_grid_trips.json`, `out_s1_grid.txt`. `s3_predictors.py` -> `results_predictors.json`. `s4_stay.py` -> `results_stay.json`. `s5_levels.py` -> `results_levels.json`. `s6_european.py` -> `results_european.json`. `s7_extras.py` -> `results_extras.json`. `s9_report.py` -> `RESULTS.md`, `missing_days.txt`. Run order: s0, s1, s3, s4, s5, s6, s7, s9 (about 4 minutes in all; `PYTHONDONTWRITEBYTECODE=1`). The hourly reanalysis table of step 4 needs the cache outside the repo (`ERA_HOURLY_DIR`); without it that table is left out. The forecast pickles are read from the scratch cache the window-count study uses (`ARRIVE_CACHE`, outside the repo); `s5_levels.py` adds the stored European set to it (`arr_ecmwf.pkl`, the project's own cache format).
