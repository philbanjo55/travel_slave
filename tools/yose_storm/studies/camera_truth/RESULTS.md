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
