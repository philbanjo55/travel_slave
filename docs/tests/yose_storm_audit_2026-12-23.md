# Independent audit of the Yosemite storm chase test (23 Dec 2026)

Phil, 22 Dec 2026: "Run independent checks on this entire thing. Like I said a lot is riding on this."
Audited: `docs/tests/yose_storm_chase_2026-12-22.md`, `tools/yose_storm/`, the live watcher `watch.py`.

## Bottom line

- The signal is real and large on every reading anyone tried: a GO trip gets fresh snow with a view about 7 to 8 times
  in 10, against 1 in 12 for a random 2-day winter trip.
- The first report's "about 8 in 10" was flattering. **Plan on about 7 in 10 for the true prize** (fresh snow, first
  clear day after it). Range 6 to 8 in 10.
- "Nothing" is about 1 trip in 12, not 1 in 20.
- A held-out exam, written down before its data was fetched, passed: 10 of 11 trips.
- The live watcher decides exactly as the test did, but it used to fail silently. Fixed.
- "Check two days before and drop the trip" is withdrawn as a rule. It only worked with the 5-version forecast.

## Who checked what (none saw another's work or the earlier checks)

| Check | Question | Verdict |
|---|---|---|
| 1 Rebuild | Rebuild the headline from raw data with own code | Every table number reproduces exactly with the project's parameters. From the write-up's words alone it does not: the text left out parameters that carry the result. No future information in the booking; dates and hours line up. |
| 2 Truth | Is each "prize" real, against six other stations, a second reanalysis and the raw camera rows | Stands behind 36 of 43 prizes. 5 doubtful, 2 false (28 Mar 2007 bare ground, 24 Feb 2008 rain). True rate about 37 of 53 = 70% (66-75%). Nothing 3-5 of 53. |
| 3 Watcher | Does the live watcher do what was tested | 506 stored days, 4,048 cells: 0 disagreements. 10 of 10 live GO mornings on today's grid read GO. But any fetch failure printed "none", the same as a quiet day. |
| 4 Statistics | Selection bias, error bars, double counting, sensitivity | 80% carries 0-3 points of optimism; honest range 65-90%; plan on 3 in 4. The "90% with the check" carried 6-10 points. Smooth in every knob, not a lucky peak. |
| 5 Held-out exam | Frozen rule on a forecast archive never used (GEFS v11, 21 versions, 2017-2020) | Pass mark written first (`yose_storm_holdout_prereg.md`, commit 486e1c37): 11 trips, 10 prizes, 0 nothing. |

## The number, by how strict "prize" is (`audit_table.py`, `results/audit_table.json`)

GO trips, booked 3-6 days ahead, 2 days on site. Prizes of trips.

| Forecast set | As first defined | Strict: first clear day after the snow | Strictest: also 6 in+ where Hetch Hetchy stands in | Nothing |
|---|---|---|---|---|
| 5 versions, 20 winters (2000-2019) | 33 of 41 (80%) | 25 of 41 (61%) | 22 of 41 (54%) | 2 |
| 31 versions, 6 winters (2021-2026) | 10 of 12 (83%) | 10 of 12 (83%) | 8 of 12 (67%) | 0 |
| 21 versions, 4 winters (2017-2020), held out | 10 of 11 (91%) | 9 of 11 (82%) | 9 of 11 (82%) | 0 |
| 51 versions, 3 winters (same 3 storms as the 31-version set's last three) | 3 of 3 | 3 of 3 | 3 of 3 | 0 |
| The two big forecasts together (23 trips, 10 winters) | 20 (87%) | 19 (83%) | 17 (74%) | 0 |
| All three (64 trips; 2017-19 storms are in two sets) | 53 (83%) | 44 (69%) | 39 (61%) | 2 |

- The strictest column throws out every doubtful prize, so it is a floor, not an estimate.
- The big forecasts time the clear day better than 5 versions do, and the watcher reads the big ones.
- LIKELY (6 in 10 versions): 51 of 72, 12 of 15, 12 of 17 as defined; 60%, 80%, 71% strict; nothing 7, 1, 3.
- First GO of each winter: 13 of 18, 6 of 6, 3 of 4.

## What the first report got wrong

1. **The prize was generous.** Snow up to three reports old counted, even after a clear day had passed. 6 of the 33
   prizes in the 20-winter set were a second clear day. The first report's own figures say late-season snow is gone by
   the next morning 44% of the time.
2. **Hetch Hetchy stood in for the valley too easily.** Where both report, Hetch Hetchy 3-6 in means 3 in+ in the
   valley only 58% of the time (6 in+: 91%). Both false prizes and all five doubtful ones sit there.
3. **The check two days before.** The simulator freed the calendar on the booking day (hindsight; fixed in
   `policy.py`). Of 15 trips it dropped, 7 were prizes, not "4 in 10". With the big forecasts the trips it would have
   dropped were all prizes (3 of 3). It cannot see snow that has already fallen. As information it still says
   something: GO trips still called by half the versions two days before, 43 of 46 prizes; the rest 10 of 18.
4. **"Three forecast sets" overstated.** The 51-version trips are the same three storms as three of the 31-version
   trips. Independent evidence: 5 versions (20 winters), 31 versions (6 winters), and now 21 versions (4 winters).
5. **The write-up did not pin the method.** Parameters only in code: snow-to-water table by 850 hPa temperature (7.0
   at -2 C down to 0 at +5 C), dry = 4-10 AM <= 2.0 mm and 10 AM-4 PM <= 0.3 mm, the wet-bias scale fit (median
   version's 3 in+ count 2 days ahead matched to the station's), report day 10 AM to 10 AM Pacific, 2.99 in, snow-depth
   rise used when snowfall is blank, unknown days are unknown, 80% of versions must be present, "nothing" = no prize,
   no part, no prize a day either side, under 3 in on both days. A clean reading of the text with textbook choices gave
   72%.
6. **Wording.** "2 of 53 nothing" was true by its narrow meaning; 8 more had no prize (4 a day off, 3 snow with no
   view, 1 part).

## The watcher: what was fixed (`watch.py`, `rule.json`)

- No forecast read = `VERDICT: ERROR`, exit code 2, logged as a warning. It used to print `none`.
- A run counts only if 80% of its versions have every step to hour 216; else yesterday's run, and the VERDICT line
  says so. Missing fields are fetched a second time.
- A version that did not arrive counts as a "no" (the test's base), so a lost version can no longer tip a GO.
- Values rounded as the stored test files are (GEFS 0.3 mm read as 0.30000000000000004 failed the dry test).
- Guards: grid point must be within 60 km, precipitation and temperature must be sane.
- GO is called by EITHER forecast at 9 in 10 (the American one has 23 tested trips, the European 3; in the 3 shared
  winters they called the same three storms). The message shows both counts and says when the other disagrees.
- "Fallen apart" is gone. Two days before a trip the watcher called GO it reports how many versions still call it,
  as information.

## Still weak (not fixed)

- Valley station: most winter days blank in 2001-2010; depth entries unreliable; 2-14 January 2024 rows look like another site's (lows of -18 to -25 C; dated a day off the neighbours), so that month's truth is suspect (no GO trip falls in it); January 1993 and early 1996 have snow depth keyed in as snowfall (before the test's years).
- No second opinion on cloud before 2017 (one reanalysis); cameras only from 2007.
- The European forecast's own wet-bias scale rests on 3 winters (leave one winter out: 0.70 to 1.72). Cross-checked
  against the American one on 506 shared days: 0.84 to 0.91, so 0.907 is fair; results are flat from 0.55 to 1.1.
- GO flickers: flagged one morning and still flagged the next in 31 of 55 and 20 of 28 cases.
- Getting there is not modelled (road closures, chain controls, flight delays). Half the GO trips were booked 3 days
  ahead.
- The truth files (`era5_daily`, `camera_open_daily`) have no builder script in the repo.
- Only about 1 GO a winter shows 5 or more days out.

## First live cases

- Sat 19 Dec 2026: the rule read LIKELY for Tue 22 Dec (32 of 50 European versions at 5 in). Sun 20 Dec: GO for Tue
  22 Dec, two days ahead (47 of 50). Tue 22 Dec was cloudless with full snow on the trees (cameras, `post_snow_2026-12.md`).
  Station snowfall is not in yet; grade it when it is.
- The 24-27 Dec system: watching only. NWS has the snow level at 3,700-5,900 ft.

## This winter (Phil, 23 Dec: "How many storms are they gonna be calling for")

`season.py` + two independent recounts from the raw station files + a read of the outlooks:
- Nobody forecasts a number of storms. NOAA, OpenSnow and the press give tilts.
- Valley-floor storms of 3 in+, January to March, since 1950: typically 3 to 4, usually 2 to 5, none in about 4 winters
  of 64. The last 14 winters averaged 2.8. A single winter's count is good to +/- 1 or 2 (two stations, damaged valley
  record after 1982).
- El Nino state makes no difference to the count (correlation of the index with the count about 0). Very strong El Nino
  winters: 2 to 6 or 7, never fewer than 2; wetter at the valley by about 8 in of water (p about 0.05-0.07); no evidence
  they run warmer at 4,000 ft. 7 winters cannot show a difference smaller than about 1.5 storms.
- About 6 winters in 10 had a 3 in+ storm in March.
- NOAA (10 and 17 Dec 2026): strong to very strong El Nino through March (over 81%); Jan-Mar about 60-70% chance of
  above-normal precipitation at Yosemite, temperature equal chances. Central Sierra snowpack 90% of normal on 22 Dec.
  Storm train 24 Dec into early January, but NWS snow levels 3,700-4,150 ft on Christmas Eve night, then 5,000-6,400 ft:
  mostly rain on the floor.

## Rerun

```
cd tools/yose_storm
./run_all.sh && python3 summary.py          # every stored result
python3 audit_table.py --json results/audit_table.json
python3 policy.py gefs11 all                # the held-out exam
python3 watch.py --date 2026-02-17          # a GO morning, end to end
```
