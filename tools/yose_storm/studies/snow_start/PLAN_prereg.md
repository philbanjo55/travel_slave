# Snow start instead of rain start, and the temperature margin: plan and pass marks

Written 24 Dec 2026 BEFORE any new run. No source file is edited; nothing live changes.

## What I had already seen (so not blind)

- The three test documents and the five reviewers' files.
- Dec 2022: the watcher said LATE at 31 of 31; real snow began on 10 Dec; a reviewer's "lull" variant
  (rv3_relax_out.txt) flew 9 Dec with 0 in on the travel day and got the prize of 12 Dec. So I know that
  trip's outcome. I also saw that the same "lull" variant flew into Feb 2019 and Nov 2019 with 2-3 in on the
  travel day (storm trains).
- The reviewer's summary claim: snow timing alone gains Dec 2022 and loses Feb 2018 and Feb 2026; "either"
  gives 9 trips, 9 prizes with the big forecasts. I have not seen how that reviewer defined the snow start.
- rv2_tsens.txt: the counts at +1 C / -1 C for the 18 calls with the big forecasts, and (from the test
  documents) the outcome of 17 of them. So part C on the big forecasts is NOT blind. I already know that 2 of
  the 3 misses (24 Nov 2019, 19 Feb 2023) do not drop at +1 C.
- Not seen: anything about snow timing or the temperature margin on the 5-version reforecast (20 winters),
  the truth of forecast-rain days, the LATE class under snow timing, or the POSSIBLE level under snow timing.

## Definitions (forecast only)

Day n = n days after the decision morning D (0 = today). A version's snow for day n = its snow in the report
of the morning of day n+1 (10 AM day n to 10 AM day n+1), after the wet-bias scale: the watcher's own reading.

- **Present reading** W(n): at least half the versions have 0.1 in+ of snow for day n OR over 1 mm between
  10 AM and 4 PM of day n. Present start = first of the unbroken W days that end at the last W day before
  the clear day L. Present timing OK = start is day 2 and W(1) is false (the live rule).
- **Snow reading** S(n; a, q): at least share q of the versions have a in+ of snow for day n.
  Primary: a = 1 in, q = half. Tested: a in {0.5, 1, 2} x q in {half, 3 in 10} = 6 readings
  (5-version set: half = 3 of 5, 3 in 10 = 2 of 5).
- **Snow start** for a clear day L: the same search as the live `storm_start` with S in place of W
  (last S day among L-1, L-2, L, then back while S holds); L if no S day.
- **Snow timing OK (primary, "S0")**: snow start is day 2, S(1) is false AND S(0) is false.
  S(0) covers 10 AM today to 10 AM tomorrow, i.e. the roads he drives in on tomorrow evening. Rain tomorrow
  is allowed. Reported beside it, not chosen after the fact:
  - "S-no0": without the S(0) test (the plain swap of the wet test for the snow test);
  - "S-dry": S0 plus W(1) false (tomorrow dry by the present reading too).
- Rules compared at each level (9 in 10 = FLY TOMORROW, 6 in 10 = POSSIBLE; 5 in+, clear day 3-8 days ahead,
  as the live watcher; act on that morning, travel D+1, arrive's `simulate` logic incl. the busy/merge rule):
  **P** present timing; **S** snow timing alone; **E** either.
- Sets: big = gefs (31) + gefs11 (21), about 9.6 winters; R5 = reforecast, 5 versions, 20 winters
  (9 in 10 = 5 of 5; 6 in 10 = 3 of 5). European (3 winters) reported, not judged.

## Grading (truth; arrive.py's functions, unchanged)

- Prize = strict prize on any full day of the stay (to the clear day + 1, up to 3 more days). Miss = no strict
  prize. Nothing = ab.py's label.
- In before the first inch: arrive.in_first_floor (under 1 in on the travel day, and no 1 in+ on the unbroken
  wet days right before it). Also listed per trip: floor snow on the travel day, the day before, the 3 days
  before; rain (ERA 9 AM-4 PM mm) on the travel day.
- Nights on site. Park closures (truth/closures.csv): prize counted as reachable only if the park was open
  on a prize day; shown both ways. For R5 the closure list only reaches back to 2011: said so.
- Winter = the winter of the clear day. Ranges: whole winters resampled (5,000 draws).
- Leave-one-winter-out: of the 6 snow readings (x S0 timing), pick on the other winters by
  (prizes - misses) of rule E; grade the held-out winter.

## The rainy travel day (before trips are looked at)

On every stored morning (all three sets), tomorrow (n = 1) is put in one of three classes from the forecast:
dry (W false), rain-or-flurry (W true, S(1; 1 in, half) false), snow (S true). Truth for that day: floor
snow in the next morning's report: share with 0.1 in+ and with 1 in+, and ERA daytime precipitation.
Same for today (n = 0) and day 2.
**Bar: a rain-or-flurry travel day is "safe enough" if 1 in+ fell on the floor on at most 1 in 20 of such
days in each set with 30+ such days.** If it fails, S-dry (dry tomorrow as now) is the form to judge.

## Pass marks (A: 9 in 10; B: 6 in 10; each judged separately)

To recommend "either" (E) over the present timing (P), ALL of:
1. Big: E has more strict prizes than P.
2. R5: E has more strict prizes than P.
3. Added misses: the trips E adds (not in P) miss at a rate no higher than P's own miss rate on that set
   (if P has no miss on the set, E must add no miss there). Trips E loses are counted against it.
4. No added trip (either set) had 1 in+ of snow on the floor on the travel day or the day before.
5. Winters resampled: E has at least as many prizes a winter as P in 9 of 10 draws on each set, and E's
   misses a winter are not higher than P's in more than half the draws... reported; mark 3 is the binding one.
6. Leave-one-winter-out E (reading chosen without the held-out winter) does not have fewer prizes than P
   on either set.
"Information only" = marks 1-2 met but 3 or 4 fails on one set. "Do not adopt" = E adds no prize on a set
or adds a trip with 1 in+ on the travel day.

Snow timing ALONE (S) is expected to lose trips (the reviewer's claim); it is recommended over E only if it
has at least E's prizes on both sets.

## B. POSSIBLE and LATE

- Same three rules at 6 in 10 (the 9 in 10 trips are a subset): table as above.
- LATE: every (morning, clear day) cell the present reading labels LATE with 9 in 10 versions calling it,
  grouped into storms (clear days within a day of each other). For each storm with a LATE at 9 in 10 and no
  FLY TOMORROW under P: does any morning become FLY TOMORROW under the snow timing (S0, 1 in, half)?
  Count, list, outcome, travel-day snow. Same at 6 in 10 (LATE -> POSSIBLE).

## C. The temperature margin

- For every call cell (FLY TOMORROW or POSSIBLE under P; trips of rule P at 6 in 10) recount the versions
  calling the same clear day with every 850 hPa temperature 1 C warmer and 1 C colder (snow rebuilt with
  chase.Member / chase.ratio, same scale, same dry test, timing left as issued).
- "Holds at +1 C" = the +1 C count still clears the call's own bar (9 in 10 or 6 in 10; R5: 5 of 5, 3 of 5).
- Question: is the prize rate higher among calls that hold? Big (n about 15-18, already seen) and R5 (new,
  n about 38). **Pass mark for "it predicts": on R5, prize rate of holding calls minus failing calls is
  20 points or more AND the winter-resampled 90% range of that difference is above 0.** Also reported with
  the count as a share (logistic-free: three bands of the +1 C share).
- If it does not predict: show it as information only ("29 of 31; 24 of 31 if 1 C warmer"), no label that
  sounds like a downgrade. If it predicts: propose the label and what it would have done to the 8 + 8 calls.

## D. The patch

- A unified diff against watch.py in this folder (source untouched), with the snow reading and the "either"
  timing behind rule.json keys, off = byte-identical output.
- Replay the patched and unpatched watcher on every stored morning (gefs11, gefs, ecmwf alone as
  replay_fly.py does; gefs + ecmwf together since Nov 2023 as recent_storms.py does); list every morning
  whose verdict changes. With the keys off the outputs must be identical on every stored morning.

## What would have to be true to adopt

Marks 1-6 at the level in question, on both sets, with the trips listed and none driven in on snow; and the
replay showing only the intended mornings change. The 9 in 10 gain on the big forecasts can be at most a few
trips, so the reforecast carries the weight; a result resting on Dec 2022 alone is a lead, not proof.
