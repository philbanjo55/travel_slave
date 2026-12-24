# "Drive in late" fallback: plan and pass marks, written before any run of mine (24 Dec 2026)

## What I had already seen when writing this (so not blind)

- Reviewer 3's file `rv3_relax_out.txt`: "late option beside the rule: 9 in 10, arrive the day before the clear day":
  16 added trips, 12 strict prizes, 3 misses, 1 unknown (22 Dec 2026), 15 drive in after snow has fallen.
  I have read the 16 lines (call day, fly day, snow on the travel day, outcome).
- The closure table (`truth/closures.csv`, `studies/closures/closures_full.csv` headline rows in the improvements doc).
- The three test docs named in the common brief.
- NOT seen: any result for "fly the same day as the call" or "fly the next day" with a stay through the storm;
  any late rule on the 5-version reforecast; any road or chain-control record for the travel days.

## The rule under test (LD = late but drivable)

Morning D, from the run issued that morning only (arrive.py machinery: `fires`, `fstart`, `fdry`):

1. The base rule goes first: if FLY TOMORROW fires (9 in 10, 5 in+, clear day 3-8 days ahead, tomorrow dry,
   forecast snow starts the day after) that is a base trip, as live.
2. Else, if for a first clear day L days ahead, L in 2..5, at least 9 in 10 versions call 5 in+ then a dry day
   (5-version set: 5 of 5), and the timing test fails (forecast storm start today or tomorrow, or tomorrow not dry)
   = the watcher's LATE at the strong bar, and he is not already on a trip that covers that clear day:
   an LD trip. The L with the largest share is taken (ties: the nearest), as in arrive.simulate.
3. Travel: variant **S** = fly the same day D; variant **N** = fly D+1. Sleep outside the park that night;
   drive in the next morning (S: D+1, N: D+2). Full days on site are counted from the drive-in day.
4. Stay to the aimed-at clear day and the day after; if no strict prize by then, up to 3 more days (arrive.stay).

Primary pair: S and N with L 2-5. Reported beside them, as sensitivity only: L 2-8 and L 2-3; the reviewer's
"hold" version (fly the day before the clear day); bars of 8 and 6 in 10; the drive-in day not counted as a photo day.

## Grading

- Strict prize (chase.payoff_strict via ab.outcome) on any counted day on site; miss = no strict prize;
  "nothing" as ab.py labels it. Trips listed one by one. Per winter rates over the big forecasts
  (gefs + gefs11, about 9.6 winters), 5-version reforecast as a second sample.
- Closures both ways: on paper; and with `truth/closures.csv`: (a) drive-in day inside a closure,
  (b) prize day inside a closure (prize not reachable), (c) the "lodge guest" reading (Feb 2026 counted open).
- Road reading per trip (my reconstruction, with evidence and confidence): drivable by 140 with AWD and chains
  carried / drivable only with chains fitted / road or park shut / unknown.
- "Reachable prize" = strict prize on a day the park was open AND the road reading for a morning on or before
  that day is not "shut" (he can wait outside and drive in when it opens).
- Ranges: resample whole winters (5,000 draws).

## Pass marks (what would have to be true to offer a LATE BUT DRIVABLE level)

To ADOPT as a call Phil could fly on, all of:
1. Big forecasts: strict prize on at least 70% of LD trips, "nothing" on at most 1 in 10.
2. Reachable prize (closures and road reading counted) on at least 60% of LD trips, and the drive-in morning
   shut on at most 1 trip in 5.
3. The road reading is known (not "unknown") for at least half of the LD trips, from a dated record
   (park page, Caltrans, CHP, news), not only from my snow-level estimate.
4. 5-version set: strict prize on at least 55% of LD trips.
5. Resampling winters: the low end (5%) of added reachable prizes a winter is above 0.3.
6. No base (FLY TOMORROW) trip is lost or changed by adding LD.

ADOPT AS INFORMATION ONLY (a line in the LATE message, no call) if 1 and 4 hold but 2, 3 or 5 fail.
DO NOT ADOPT if 1 or 4 fails, or reachable prizes are under 40% of LD trips.

S against N: the one with more reachable prizes; within one prize of each other, N (a day less in the storm
and a day more of forecast) unless N arrives after the prize.

## Not tested here (said up front)

Flights at a day's notice, rental terms on a real booking screen, lodge cancellation on a real booking:
these are read from published terms where I can reach them and marked as such.
