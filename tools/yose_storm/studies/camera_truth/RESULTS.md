# Camera truth: what the valley looked like, 299 mornings (24 Dec 2026)

Pictures: Ahwahnee Meadow camera (PhenoCam stills 2008-2022, halfdome.net daily movies otherwise) at 08, 09, 10, 12, 15 h, plus the
NPS Turtleback camera at 09 and 12 h. 299 days: every strict prize day of the test (79), the loose prize days (52 more), every day of
the 22 simulated trips, five storm windows, 40 random control days. Three labellers (independent, blind to dates and reasons, each in
a different order) filled `LABEL_BRIEF.md`'s columns; `merge.py` takes the majority (`merged.csv`). Pictures themselves are in
Supabase storage `uploads/yose_camtruth/` (not in the repo).

Agreement of all three: usable 100%, cliffs 97%, falling 96%, ground 93%, mist 89%, sky 84-85%, trees 81-85%, prize 75%.
Trees (dusted / bare) is the weakest column; many calls were made from the small sheet tile.

## The test's strict prize days, as the camera saw them (79)
- 41 the photographer's scene (fresh snow on trees and ground, cliffs visible, open or breaking sky before noon)
- 17 near: nearly all "snow cover, clear sky, trees already bare"
- 16 no: thin, patchy or no snow on the meadow (March / April / November days, or snow reported by the stand-in station)
- 4 no picture, 1 split
Loose-only days (52): 11 yes, 24 near, 15 no. Control days (40): 3 yes, 2 near, 33 no.

## Mornings the camera calls the scene that the test does not count (33 in the set)
Mostly the storm's last day or a break inside it (trees plastered, sky socked or overcast at 8-10 h and opening by noon), and the day
before the test's "first clear day". Examples: 3 Mar 2018, 28-29 Nov 2019, 25 Jan 2021, 14 Dec 2022, 6 Mar 2023, 18 Feb 2026.

## The simulated trips
- Strong rule as live (leads 3-8: 8 trips; this set's `trips.csv` lists 7 under A0 because `arrive.A0` uses leads 2-7, and the 8th,
  decided 16 Jan 2017, sits under B): 7 of 8 had at least one camera-yes morning during the stay (Jan 2017: 21, 24, 25 Jan);
  March 2017 had only "near" (thin snow on the ground, clear, bare trees). The test counted 8 of 8.
- 6-in-10 rule (15 trips): 13 had a camera-yes morning (the test counted 12): the two trips the test scored "snow, no view"
  (Nov 2019, Feb 2023) each had camera-yes mornings.
- The camera-yes morning is often NOT the day the test called the prize: it is usually a day earlier (the tail of the storm).

## Limits
Labellers were a smaller model looking at 410 px tiles (full size opened for only part of the tree calls); "prize yes" with a socked
8-10 h sky rests on the noon tile; three control hits of 40 is too few to count photogenic mornings per winter; days were chosen from
the test's own lists, so mornings outside them are unseen; the strict list already used an earlier camera reading for "cliffs visible".

## Where the shot morning falls against the watcher's own aimed day (15 trips at 6 in 10, incl. the 8 strong ones)
The watcher's message gives a clear-day window [X, X+1] ("clear morning most likely X, could be X+1") and a stay through X+1.
Camera-yes mornings relative to X: X: 8, X+1: 8, earlier in the stay: 5 (X-1: 2, X-3: 2, X-5: 1), later: 1 (X+4, in the extra days).
First camera-yes morning of a trip: X on 7 trips, X+1 on 2, earlier on 4, none on 2.
So the message's window and stay already cover the shot. The "a day earlier" shift is against the TEST's strict prize day (which is
often X+1, the first fully clear day), not against what the message tells him. No date in the message needs to move. Possible
wording only: the scene often comes as the storm breaks, so shoot the last snow morning too (4 of 15 trips had a shot morning
before X). Checked by eye (main session): 3 Mar 2018, 4 Mar 2018, 6-7 Mar 2017, 3 Mar 2024, 15 Mar 2025 agree with the labels.

# Round 2 (24 Dec 2026): every storm since Nov 2008, checked three ways

730 mornings, three labellers each. 128 storms (station reports of 1 in+ at the valley station or Hetch Hetchy, Nov-Apr), 115 seen by
the valley camera. `merged_all.csv`, `storm_analysis.py`, `storm_analysis_out.txt`, `storms.csv`, `storm_days.csv`, `trips.csv`.

- Storms with at least one camera-yes morning: 71 of 115 (33 more have a "near" morning). About 4 a winter (1 to 6).
- By size (larger station total): 1-3 in 11 of 30, 3-6 in 16 of 29, 6-12 in 22 of 31, 12 in+ 22 of 25.
- Winters 2017-2026: 40 such storms; a strong-rule stay covers 7, a 6-in-10 stay 13. Counting only storms of 5 in+ (what the rule
  is built for): 26 (24 with a forecast in the test), strong 7, 6-in-10 13.
- Trips with a camera-yes morning: strong (live, leads 3-8) 7 of 8; 6-in-10 13 of 15; reforecast 5-of-5 2 of 2; reforecast lower 21 of 25.

Checks (all three independent):
1. Own recount, blind to this analysis: every number reproduced. Unanimous-yes only: 58 of 115 storms; strong 5, 6-in-10 11.
2. Eye audit, 100 days at full size, calls frozen before the join (`checks/eye_audit_NOTES.md`): majority "yes" right 33 of 40
   (the 7 others "near", none "no"); 40 of 40 at least marginal for a photographer, 30 fully; "near" that is really yes 4 of 25;
   hard negatives called yes 0 of 25; trees agree 85%. The 71 of 115 is about right (best guess 70-74, plausible 65-80).
   Soft spots: yes given under a sky that never opens by noon (16 of 129 yes days have that pattern), yes on a thin skiff,
   frost taken for snow; 38 of 129 yes days are cloudless "clear after the storm" mornings, not a clearing storm.
3. Why the uncovered storms were not flown (`checks/misses_classified.json`): of 52 uncovered storms in 2017-2026, 33 are under
   5 in, 3 outside the test, 9 had a dry day before but the forecast was too late or too weak, 7 began as rain running into the
   snow so the rule's "tomorrow dry" failed. 6 Apr 2020 should not count (park shut for COVID). Storm sizes mix the two stations.

# Round 3 (24 Dec 2026): 116 more days, 792 in all

`R3_MERGE_RESULTS.md`, `merged_all_r3.csv` (use this file from now on; `merged_all.csv` is rounds 1-2, kept so the earlier
studies still reproduce), `labels/R3_*`, `blind_key_r3.csv`. The 116 days: the 70 trip days the re-grade study needed, and
the 54 storm days round 2 had listed without a valley picture (re-labelled with one).

- Storms seen by the valley camera 115 -> 125; with a camera-yes morning 71 -> 78 (4.3 a winter); all seven new ones are
  storms of 1 to 2.5 in in winters 2023-2024. By size: 1-3 in 18 of 40; 3-6 in 16 of 29; 6-12 in 22 of 31; 12 in+ 22 of 25.
- Winters 2017-2026: 47 shot storms (26 of 5 in+, unchanged); a strong-rule stay covers 7, a lower-bar stay 13 (unchanged).
- Trips with a camera-yes morning: unchanged (strong 7 of 8, lower bar 13 of 15, reforecast 2 of 2 and 21 of 25).
- Re-grade: trip counts unchanged in every cell; 7 unknown trips settled (4 yes, 3 no); 3 in at 7 in 10 is 17 of 19 final;
  either forecast at 6 in 10 is 16 of 18. The verdicts stand.
- Picture check of round 3 by eye (33 days): agree on 30; three majority-yes days would be "near" (2021-12-21, 2024-01-09,
  2024-01-12) and four more are weak; with all seven read as near: 76 shot storms, 45 in 2017-2026.
