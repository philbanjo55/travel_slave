# Plans and pass marks, written before any outcome was looked at (24 Dec 2026)

Three investigations: A long-storm rule, B the two forecasts disagree on the storm start, C April.
Nothing live is changed. Work only in this folder. Input folder read-only.

## What I had already seen when writing this (honest list)

- The three test docs (arrive, improvements, reviews), chase.py, ab.py, arrive.py, watch.py,
  recent_storms.py, replay_fly.py, ens_fetch.py, closures.csv.
- rv3_misses_out.txt (most of it): the list of prize days 2017-2026 and, for each, the level and
  count of versions on the 9 mornings before. So I know: Feb 2019 had prizes on 6, 11 and 18 Feb;
  2023 had prizes 17, 20, 30 Jan and 2, 7 Mar; the 5 in+ counts on those mornings; that on
  30 Jan 2019 the forecast had the snow starting two days later.
- recent_storms.txt top lines (27 Feb 2024: American 28/31, European 37/51).
- For C: 6 Apr 2024 had a HEADS-UP six days before (European 29/51); 7 Apr 2020 read 4/21 a week before.
- NOT seen: any long-storm rule's trips or outcomes; any grading of forecast start days against
  the station; any April forecast.

---------------------------------------------------------------------------------------------

## A. Long-storm rule

### The rule (forecast only, read on morning D from the run issued that morning)

Spell snow of a version = its floor snow (scaled as in the tests: ab.SCALE) in the station
reports of days D+2 .. D+K+1 (what falls from about 10 AM D+1 to 10 AM D+K+1).

FIRE on morning D when:
1. at least 9 in 10 versions have spell snow >= N in (5 versions: 5 of 5; counted only when
   8 in 10 versions arrived and reach the last day);
2. entry, two variants:
   - E1 "last dry day": tomorrow dry (under half the versions have a snow day on D+1, the watcher's
     own test) AND at least half the versions have a snow day on D+2;
   - E2 "any dry tomorrow": tomorrow dry only (may put him on site days before the snow, or in a lull);
3. he is not already on a trip.
No test at all on a dry or clear day after the snow.

Then: fly D+1, on site from D+2. Main stay policy S1: stay to the first strict prize day
(chase.payoff_strict) and the day after; with no prize, leave after M days on site.
Also reported, S2: stay the full M days whatever happens (prizes per trip in a storm train).
Next trip can fire only from the morning he has left (S1 end).

Grid (the brief's): N = 8, 12, 16 in; K = 5, 7 days; M = 7, 10, 14 days; entry E1, E2 = 36 rules.
Extras, labelled exploratory and NOT eligible for "adopt": N = 5 in; share 6 in 10 and 8 in 10
(4 of 5 on the 5-version set).

### Data

Big = gefs (31 versions, Nov 2020 on) + gefs11 (21 versions, 2017-2020): about 9.6 winters.
R5 = the 5-version reforecast, winters 2000-2019. European (3 winters) as a side note only.
Start days: Nov-Mar, with the station record reaching past the stay (chase.usable; for M > 9 a
trip whose truth is unknown is dropped and counted as "unknown").

### What is reported

Per rule and group: trips, trips a winter; trips with a strict prize during the stay; prizes per
trip (S2); days on site to the first prize and in total; trips with no prize ("empty"), of them
"nothing" (ab.outcome label); snow that fell on the travel day (floor, next morning's report) and
whether 1 in+ had fallen in the unbroken wet days before it (a lull entry); park closure days
during the stay (truth/closures.csv), the prize counted both ways (on paper / park open on the
prize day). Trips listed. Per-winter table. Ranges by resampling whole winters.
Against the present strong call on the same winters (9 in 10, 5 in+ then a dry day, first clear
day 3-8 days ahead, last workable morning: arrive.rule(0.9,(3,8)), 'last'): which long-rule trips
are new (no strong-call trip covers the same prize day or overlaps the stay), and the union.
Leave one winter out: pick the grid rule with the best (trips with a prize - c x empty trips) on
the other winters, c = 1 (also 0.5 and 2), grade on the winter left out. Per group.

### Pass marks (all needed for "adopt")

1. Catches the trains: with the big forecasts, the leave-one-winter-out trips include at least one
   trip with a strict prize in Feb 2019 AND one in Feb-Mar 2023.
2. Few empty trips: held-out trips, big: a strict prize on at least 70% of trips, "nothing" on at
   most 1 trip in 8. R5 held-out: a strict prize on at least 60% of trips.
3. Adds to the strong call: union (strong call + long rule, held-out) gives at least 0.3 more
   trips-with-a-prize a winter than the strong call alone on big, and more in at least 9 of 10
   winter resamples.
4. In first: under 1 in of snow on the travel day on at least 90% of trips (big).
5. With park closures counted (park open on the prize day): at least 60% of held-out trips, big.
Fewer than 5 new trips on big = "cannot be judged", whatever the rates.
If marks fail but a setting catches both trains with at most 1 empty trip in 3: "a lead, show as
information", not adopt.

---------------------------------------------------------------------------------------------

## B. The two forecasts disagree on the storm start

### Method

Run the live watcher's own code (watch.py, PROBE off, no log, no network) on every stored morning
from Nov 2023 with BOTH stored forecasts fed in, as recent_storms.py does. Beside its output,
compute for each forecast and each possible clear day L (3-8 days ahead) the 5 in+ count and the
forecast storm start (the watcher's own storm_start reading, re-computed with arrive.fstart /
wetshare, checked against the watcher's printed fields where it prints them).

Case 1 "same storm, different start": a morning where both forecasts have 6 in 10+ at 5 in+ for
the same clear day (within a day of each other) and their storm-start days differ.
Case 2 "one says go, the other says now": a morning where one forecast alone would say FLY
TOMORROW or POSSIBLE and the other has the snow (half its versions) starting today or tomorrow
(whatever the other's count).
Also Case 2b (wider): one forecast FLY TOMORROW / POSSIBLE, the other calls the same storm at any
count with a start today or tomorrow.

Truth, two readings: first day (from the decision day on, up to the clear day) with 0.1 in+ of new
snow next morning or over 1 mm 9 AM-4 PM (arrive.wet_t: "wet start"); first day with 1 in+ of
floor snow (next morning's report: "snow start"). Hetch Hetchy stands in where the valley is blank,
as in the tests. A forecast is "right" when its start day equals the truth day; also scored
"closer" and "within a day". Mornings of one storm are not independent: counted by mornings and by
storms.

### Pass marks

- "A timing conflict should BLOCK a fly-tomorrow call" needs: at least 8 separate storms with a
  conflict; the earlier-start forecast right (truth start no later than its day) in at least 2 of 3
  storms; and blocking loses no stored strong-call prize. Otherwise: show it, do not block.
- With under 8 storms: "show only; not enough to judge", whatever the split.

### European-alone list

Every stored morning where the European forecast has 9 in 10+ at 5 in+ for a clear day 3-8 days
ahead (the "11 stored days"): its storm start and tomorrow-dry reading that morning, what the
American said, what level the live rule gave, and what happened to that storm (snow, prize day,
whether a FLY TOMORROW came anyway). "If the decision-morning timing had held" = had the European
count of that day stood on the morning its own forecast had tomorrow dry and the snow the day after.

---------------------------------------------------------------------------------------------

## C. April

### Method

Copy ens_fetch.py here; fetch the American 31-version 00 UTC runs, 15 Mar - 20 Apr, 2021-2026,
2-3 run-days at a time. If too slow: the 10 days before each April day with 3 in+ of station snow,
plus every third other day (said which in the report). Rows written in the stored format to this
folder. 7 Apr 2020: only if gefs11_day reads it at reasonable cost (about 12 run-days).
Run the watcher's code on the fetched days (American only; plus the stored European days that
overlap), levels by day. Grade on the strict prize (station record; ERA5 cloud file must reach
April, else say so).

### Questions and marks

1. Would the strong call have caught 6 Apr 2024 (and 7 Apr 2020)? Listed morning by morning.
2. False calls 16 Mar - 20 Apr: every FLY TOMORROW / POSSIBLE with what followed.
3. Late-season sun: from the valley station, snow depth on the prize morning and the next two
   mornings, max temperature on the prize day, for prize days by month (Nov-Feb, Mar, Apr), all
   years of the station record with depth. "Thin prize" = depth on the ground the next morning
   under half the prize-morning depth or under 2 in.
4. Recommend an end date. "Extend the season" needs: April calls no worse than March ones (no
   false strong call in the fetched Aprils) and at least one April prize in the record that the
   watcher would have flagged at POSSIBLE or better; otherwise "extend as information only"
   (it costs nothing to keep reading), with the melt note.

---------------------------------------------------------------------------------------------
## A, note added AFTER the first run (24 Dec, not blind any more)

Seen: the grid at 9 in 10 gives few trips with the big forecasts (N 8 in / K 7: 7 trips, 7 prizes, 1 new)
and no trip in Feb 2019; the day-by-day reading (a_diag_out.txt) shows why (the amount reaches 9 in 10
only when the snow is a day away). So the brief's question "is there a setting that catches both trains"
is answered with a WIDER, post-hoc search, labelled exploratory everywhere:
share 0.6 / 0.7 / 0.8 / 0.9, N 5 / 8 / 12 in, K 5 / 7, M 7 / 10 / 14, entry E1 / E2, plus E0 = no
tomorrow-dry test at all (breaks Phil's be-in-first rule; shown only to size what the timing test costs).
Leave-one-winter-out over that wider grid is reported, but because the grid was widened after seeing
the two trains, it cannot earn "adopt": at most "a lead".

## B, note added AFTER the first run (24 Dec, not blind)
Cases 1 and 2 as registered gave 2 mornings (1 storm) and 0 mornings: not enough to judge. A wider reading is
added, labelled as such: every morning on which the two forecasts put the next snow day (first day from today with
half the versions wet) on different days, whatever the amount; graded on the first wet day / first 1 in+ day from
that morning. Subsets: the earlier forecast says today or tomorrow while the later says d+2 or later (the
"travel-day" conflict), and mornings followed by 3 in+ within 8 days. This sizes which forecast times snow better;
it is not a test of blocking a call.
