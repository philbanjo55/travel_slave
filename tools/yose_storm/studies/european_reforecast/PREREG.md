# European reforecast study: choices written down before any trip result was looked at (26 Dec 2026)

Seen so far: step 0 (the stored results reproduce), the inventory of the new files, and trip-free comparisons of water and
temperature with the 5-version American reforecast (R5), the 0.25-degree European set 2016-2023 (WB2) and the station
(`s1_explore.py`, `s1_explore2.py`). No trip, prize or call of the new forecasts has been computed.

## Fixed

1. **Runs.** Start days 1 Nov - 31 Mar from 1 Nov 1999 (the station and reanalysis truth starts 1 Oct 1999) = winters 2000 to 2022.
   The runs of winters 1996-1999 cannot be graded with the project's files: their strong mornings are listed, not graded.
   No gaps are filled: a missing start day is a morning with no forecast. Winters are counted as start days / 151.
2. **Model version.** Where a start day was re-run by several versions: the newest set (highest set year). Pooled versions = sensitivity.
3. **Cell a** (37.5N 120.0W), alone. It contains the valley and follows the valley station best on odd winters (day-1 water
   correlation 0.845; c 0.79, b 0.74; R5 0.87). Cells b, c, the mean of a and c, and the mean of all three = sensitivities.
4. **Temperature.** Straight line between the 00 UTC values, plus an offset at 06 / 12 / 18 UTC of -0.87 / -0.76 / +0.06 C = what R5 (true
   6-hourly values, the set the snow table was fitted on) shows on wet steps of odd winters. No level shift: at 00 UTC cell a is
   0.3 C colder than R5 and 0.5 C warmer than WB2 on cold wet steps, i.e. between the two. +/- 1 C = sensitivity; so are "no offsets" and
   "WB2's offsets".
5. **Snow scale.** `chase.fit_scale` as it is (the middle version calls 3 in+ in two reports two days ahead as often as the station had it),
   fitted on odd winters 2001-2021, applied to all. Check: fitted on even winters, applied to all; and the crossed reading (each half
   on the other half's scale). It never sees a trip.
6. **Rule** = rule.json `fly`, untouched: 5 in, 9 in 10 strong, 6 in 10 possible, first clear day 3-8 days ahead, snow day = half the versions,
   dry test 2.0 mm / 0.3 mm, `arrive.simulate` policy `last`, `arrive.grade`, `arrive.stay`, at least 8 of 10 versions judged. Strong
   trips = the simulation at 0.9; strong + possible = the simulation at 0.6; the possible band = its trips under 0.9.
   Known handicap: a 1.5-degree cell gives fewer wet afternoons (over 0.3 mm on 21% of days against 26-27% for R5 and WB2), so a dry
   day is easier to call. Main keeps the live numbers; sensitivity = dry-test amounts moved to match R5's frequencies.
7. **Grades.** Strict prize on paper (`ab.outcome`); park open on a prize day (`closures.csv`, first entry 2011, so quoted for winters 2011 on);
   "nothing"; and the webcams' shot mornings (camera_truth/merged_all.csv) where the stay's days were labelled, as a second opinion.
8. **Base rate.** Every fly-eligible morning (the forecast has tomorrow dry and a snow day the day after, for some target 3-8 days ahead)
   whose best count is under 6 in 10 (also under 3 in 10): flown whenever not already on site, graded the same way.
   Also: a trip of the same shape started on any random winter morning.
9. **Reliability.** All mornings, targets 3-8 days ahead, whatever the timing: prize on the target day or the next. Per storm: targets within 2 days
   of each other = one storm; a storm sits in the highest band any morning gave it. Reported: any prize in the storm's target days, and the
   grade of the first morning in that band.
10. **Agreement with R5** on mornings both have (Nov 1999 - Mar 2016, and to Mar 2019), each on its own timing: bars 9 in 10 / 5 of 5,
    and, because 5 of 5 is rare, 8 in 10 / 4 of 5 and 6 in 10 / 3 of 5. Four cells, by morning and by trip.
11. **Good storms** = separate strict-prize episodes (prize days within 2 days of each other) with 5 in+ in the three reports ending on a
    prize day. Caught = a prize day of it inside a trip's stay. Why not, first that applies, read over the mornings 3-8 days (and 2) before it: no run on the
    mornings that could have flown; no dry day before it in truth; never at the bar at any timing; at the bar only when too late (snow already
    today or tomorrow in the forecast); at the bar only with the snow 3+ days off, then not on the last morning; other.
12. **Sampling.** 10 versions drawn from the 21 / 31 American ones, 1,000 draws for the 8 strong mornings and 200 full simulations.
13. **Diagnostic:** R5 and the big American sets with their temperature cut to 24-hourly values and treated as in 4 (scale refitted):
    what the coarse temperature alone does to the known result.

## How it will be read

- The rule **holds up** if strong calls get the strict prize at least 7 times in 10 (the arrive prereg's mark), with at least 10 trips, clearly above
  the possible band and the base rate, and the scale +/- 15%, the swapped scale and +/- 1 C do not change that.
- It **does worse than its record** if the rate is under 7 in 10. 8 of 8 is itself compatible with a true rate of 69% (one-sided 95%).
- Fewer than 10 strong trips = says little either way.
- Whatever it says, it is the European reforecast at 1.5 degrees read through 10 versions; not the American 31-version count.
