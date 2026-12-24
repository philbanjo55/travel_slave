# Round 3 merged: what moved (24 Dec 2026)

Round 3 = 116 days (62 new to the set, 54 round-2 days re-labelled now that they have valley-floor pictures).
Nothing in the repo, in `merge.py`, `merged.csv`, `merged_all.csv`, `storm_analysis.py` or `storm_table.json` was written
(checksums before = after; `git status` of the worktree is empty). No database, no web, no commit.

**Short answer.** Every headline holds. Three statements need their numbers changed (below); none flips.
The live strong call is unchanged on every count (8 trips, 7 with a shot morning, 6 with the park open).

## 1. Old -> new

### The camera record

| | Old (`merged_all.csv`) | New (`merged_all_r3.csv`) |
|---|---|---|
| Days | 730 | **792** (round 1: 299, round 2: 377, round 3: 116) |
| Usable yes / late / no | 645 / 4 / 81 | 750 / 4 / 38 |
| Prize yes / near / no / split / na | 129 / 191 / 326 / 1 / 83 | 142 / 214 / 395 / 1 / 40 |
| Shot mornings all three labellers agreed on | 87 | 99 |

Round 3 alone (116 days): usable yes 105 / late 0 / no 11 (the 11 no-picture days of `work/R3_README.md`, exactly).
Prize yes 13 / near 23 / no 69 / split 0 / na 11. Yes votes: 3 of 3 on 12 days, 2 of 3 on 1, 1 of 3 on 1.

All three labellers agree, round 3:

| Field | All 116 days | The 105 days with a valley picture |
|---|---|---|
| usable | 116 of 116 (100%) | 105 of 105 |
| prize | 108 of 116 (93%) | 97 of 105 (92%) |
| trees_am | 111 of 116 (96%) | 100 of 105 (95%) |
| ground | 110 of 116 (95%) | 99 of 105 (94%) |
| sky_am | 99 of 116 (85%) | 89 of 105 (85%) |

The 54 replaced days, old prize against new prize (every one was unusable, prize `na`, before):

| Old \ New | yes | near | no | na | All |
|---|---|---|---|---|---|
| na | 9 | 11 | 27 | 7 | 54 |

Usable: 47 went no -> yes, 7 stay no (camera down or no movie: 2011-03-27, 2011-11-06, 2011-11-07, 2011-11-08, 2022-01-01,
2022-03-07, 2023-04-05). The 62 new days: usable 58, no picture 4 (2010-02-26, 2023-03-09, 2025-12-21, 2025-12-22);
prize yes 4 / near 12 / no 42 / na 4.

### The storm table (`storm_analysis_r3.py`, same logic, input changed)

| | Old | New |
|---|---|---|
| Storms | 128 | 128 |
| Seen by the valley camera | 115 | **125** |
| With a camera-yes morning | 71 | **78** |
| Near only | 33 | 36 |
| Neither | 11 | 11 |
| Never seen | 13 | 3 (S033 Nov 2011, S095 Mar 2022, S110 Apr 2023: camera down) |
| By size, larger station total: 1-3 in | 11 of 30 | **18 of 40** |
| 3-6 in | 16 of 29 | 16 of 29 |
| 6-12 in | 22 of 31 | 22 of 31 |
| 12 in+ | 22 of 25 | 22 of 25 |
| By valley-station total: 1-3 in | 30 of 63 | 37 of 73 |
| 3-6 / 6-12 / 12 in+ | 12 of 17 / 14 of 17 / 15 of 18 | the same |
| Shot storms a winter, mean of 18 winters | 3.9 | **4.3** |
| Winters 2017-2026: shot storms | 40 | **47** (4.7 a winter) |
| of 5 in+ | 26 | 26 |
| under 5 in | 14 | 21 |
| inside a strong-rule stay | 7 | 7 |
| inside a lower-bar (6 in 10) stay | 13 | 13 |
| Winters 2009-2019: shot storms / in any 5-version stay / in a 5-of-5 stay | 43 / 16 / 1 | the same |
| Trips with a camera-yes morning: A0_live | 7 of 8 | 7 of 8 |
| B | 13 of 15 | 13 of 15 |
| A0_R5 | 2 of 2 | 2 of 2 |
| B_R5 | 21 of 25 | 21 of 25 |

Per winter, shot storms / storms seen: only two winters move. 2023: 6/7 -> 10/13. 2024: 4/6 -> 7/9. (2009: 5/8 -> 5/9.)
All seven added shot storms are small (1 to 2.5 in at the larger station) and all are in winters 2023 and 2024.

### The camera re-grade (copy in `/tmp/claude-0/s/812067163339/scratchpad/camera_regrade_r3/`)

Step 0 (reproduction of the OLD numbers): 24 checks, 22 still reproduce, 2 differ, as expected, and were left alone:

| Check | Old | New |
|---|---|---|
| storms / seen / with a shot morning | 128 / 115 / 71 | 128 / 125 / 78 |
| winters 2017-2026: shot storms / of 5 in+ | 40 / 26 | 47 / 26 |

Every trip-level check (strong 7 of 8, lower bar 13 of 15, 5-version 2 of 2 and 21 of 25, stays covering 7 and 13 shot
storms, no missing stay day) is unchanged.

Frontier rows, big forecast set, stored stay. Trips did not change in any cell.

| Setting | Trips | Camera yes | Camera no | Unknown | Yes with park open |
|---|---|---|---|---|---|
| 8 in at 7 in 10 | 6 | 6 | 0 | 0 | 5 |
| **live: 5 in at 9 in 10** | 8 | 7 | 1 | 0 | 6 |
| 5 in at 7 in 10 | 10 | 9 | 1 | 0 | 8 |
| 3 in at 9 in 10 | 11 | 10 | 1 | 0 | 9 |
| 3 in at 8 in 10 | 14 | 13 | 1 | 0 | 12 |
| 5 in at 6 in 10 | 15 | 13 | 2 | 0 | 10 |
| 4 in at 7 in 10 | 13 | 12 | 1 | 0 | 10 |
| 3 in at 7 in 10 | 19 | 17 | 1 -> **2** | 1 -> **0** | 15 |
| 5 in at 5 in 10 | 19 | 15 | 2 -> **4** | 2 -> **0** | 12 |
| 4 in at 5 in 10 | 23 | 19 -> **20** | 2 -> **3** | 2 -> **0** | 16 -> **17** |
| 3 in at 6 in 10 | 30 | 20 -> **22** | 2 -> **4** | 8 -> **4** | 17 -> **19** |
| 2 in at 5 in 10 | 41 | 25 -> **26** | 2 -> **3** | 14 -> **12** | 22 -> **23** |

Rows with one number did not change. The first seven rows are identical old and new.
Stay days never looked at inside those rows: 3 in at 8 in 10 4 -> 0, 4 in at 7 in 10 3 -> 0, 3 in at 7 in 10 16 -> 0,
5 in at 5 in 10 14 -> 0, 4 in at 5 in 10 22 -> 0, 3 in at 6 in 10 62 -> 31, 2 in at 5 in 10 142 -> 104.

Unknown trips settled: **7 distinct trips** (same decision day and stay) across the grid: **4 became yes, 3 became no**.
None was a 5-version-set trip (0 changes there).

| Decided | Stay | Was | Now | Shot mornings | Station said | In cells |
|---|---|---|---|---|---|---|
| 2018-03-20 | 22-29 Mar 2018 | unknown | **no** | none | part | 11 (2-4 in at 5-9 in 10, incl. 3 in at 7 in 10) |
| 2021-12-19 | 21-28 Dec 2021 | unknown | **yes** | 21 Dec (doubtful, see 3) | prize | 2 / 3 / 4 in at 5 in 10 |
| 2021-12-20 | 22-29 Dec 2021 | unknown | **no** | none | prize | 2 / 3 in at 6 in 10 |
| 2021-12-20 | 22-28 Dec 2021 | unknown | **no** | none | prize | 5 in at 5 in 10 |
| 2022-11-28 | 30 Nov - 6 Dec 2022 | unknown | **yes** | 2 Dec | part | 2 in at 8 in 10, 3 in at 6 in 10 |
| 2022-12-31 | 2-10 Jan 2023 | unknown | **yes** | 3 Jan, 6 Jan | part | 2 in at 6 in 10 |
| 2022-12-31 | 2-7 Jan 2023 | unknown | **yes** | 3 Jan, 6 Jan | part | 2 in at 7-8 in 10, 3 in at 5-6 in 10 |

European step, either reading of the European files:

| Setting | Old | New |
|---|---|---|
| Either forecast, 5 in at 6 in 10 | 18 trips, 15 yes, 2 no, 1 unknown | 18 trips, **16 yes**, 2 no, **0 unknown** (park open 12 -> 13) |
| European alone, 5 in at 6 in 10 | 16 trips, 13 yes, 1 unknown | 16 trips, 14 yes, 0 unknown |
| Either forecast, 3 in at 9 in 10 | 14 trips, 12 yes, 1 unknown | 14 trips, 13 yes, 0 unknown |
| Either forecast, 3 in at 6 in 10 | 35 trips, 21 yes, 2 no, 12 unknown | 35 trips, 25 yes, 4 no, 6 unknown |

The trip that settled the 6-in-10 row: European-led, decided 2022-11-29, stay 1-6 Dec 2022, shot morning 2 Dec 2022.

Other counts:

| | Old | New |
|---|---|---|
| Missing camera days (`missing_days.txt`) | 371 (+ 18 listed storm days no variant needs) | **276** (and no listed-but-unfetched day left) |
| by group A / B / C / D / E / F / G | 22 / 12 / 27 / 9 / 145 / 105 / 51 | 0 / 0 / 0 / 0 / 125 / 97 / 54 |
| POSSIBLE band, big set | 8 trips, 7 yes, 5 with the park open | the same |
| Heads-up episodes followed by a shot morning in 8 days | 13 of 17, 1 unknown | 13 of 17, 0 unknown |
| LATE episodes followed by a shot morning | 24 of 29, 2 unknown | 24 of 29, 0 unknown |
| A 6-day stay with no forecast behind it holds a shot morning | 17% | 20% (8 days: 21% -> 24%) |
| Labelled days outside every storm window that were shot mornings | 2 of 159 | 6 of 217 |
| Amount step (run 2 days before the snow) | up to 1.71 in: 7 of 17; over: 29 of 32 | up to 2.04 in: 9 of 20; over: 34 of 38 |
| Amount-only fit against the base rate (Brier) | 0.1815 vs 0.2028 | 0.1799 vs 0.1976 |
| Shot mornings by place in the storm: last snow report morning / earlier / morning after / two after | 62 / 30 / 15 / 9 of 116 | 69 / 30 / 16 / 10 of 125 |
| Storms whose first shot morning came by the last snow report morning | 70 of 71 | 77 of 78 |
| Leaving on the aimed clear day loses | 8 of 21 shot mornings, 2 of 13 shot trips | the same |
| Staying one more day adds | 2 shot mornings in 15 trips, no trip | the same |

Mornings the station cannot grade (group C): the camera now answers all of them.
- Dec 2025 storm (5 big-set stays, 21-29 Dec 2025): no shot morning. 23-29 Dec all "no" (bare meadow, rain or cloud);
  21 and 22 Dec have no picture.
- 5-version set, 7 stays: shot mornings on 3 (31 Mar 2010; 24, 27, 28, 29 Dec 2012; 8 Feb 2013), none on 4
  (Jan 2010, Feb 2010, 17-19 Dec 2012, 18-22 Feb 2013).

## 2. Storms whose class changed (11)

| Storm | Snow reports | Valley / Hetch Hetchy | Old -> new | Round-3 days |
|---|---|---|---|---|
| S009 | 2009-04-08 | 0 / 1 in | not seen -> neither | 8, 9, 10 Apr no |
| S035 | 2012-02-29 to 03-01 | 3 / 3 in | neither -> near only | 29 Feb no, 1 Mar near, 3 Mar no |
| S098 | 2022-12-02 | 0 / 1.5 in | not seen -> **yes** | 2 Dec yes, 3 and 4 Dec near |
| S100 | 2023-01-03 | 1.5 / 0.5 in | not seen -> **yes** | 3 Jan yes, 4 and 5 Jan no |
| S101 | 2023-01-06 | 2.5 / 1.5 in | not seen -> **yes** | 6 Jan yes, 7 and 8 Jan near |
| S102 | 2023-01-11 | 0.7 / 1 in | not seen -> near only | 11 and 12 Jan near, 13 Jan no |
| S105 | 2023-02-05 to 02-06 | 2.5 / 0 in | not seen -> near only | 6 Feb near, 5, 7, 8 Feb no |
| S108 | 2023-03-22 | 2 / 0 in | not seen -> **yes** | 22 Mar yes, 23 and 24 Mar no |
| S113 | 2024-01-11 | 0 / 2 in | not seen -> **yes** | 11 and 12 Jan yes, 13 Jan near |
| S117 | 2024-03-24 | 1 / 1 in | not seen -> **yes** (weak, see 3) | 24 Mar yes, 25 and 26 Mar no |
| S118 | 2024-03-30 | 2 / 0 in | not seen -> **yes** (weak, see 3) | 30 Mar yes, 31 Mar and 1 Apr no |

Same class, more days seen: S008, S034, S036, S097, S103, S104, S111, S112 (gains a second yes, 9 Jan 2024), S114, S115,
S119, S124.

## 3. Picture check of round 3 (full-size valley pictures, by eye)

33 days looked at: all 13 majority-yes days, 10 near days and 10 no days drawn with seed 3.
**Agreement: 30 of 33.** No days 10 of 10. Near days 10 of 10. Yes days 10 of 13: I would overturn three to near.

| Day | Code | Votes | Trees (am) / ground / sky | My reading |
|---|---|---|---|---|
| 2012-12-29 | WJTN | 3 | dusted / cover / partly | yes, weak: full cover with tracks, light white on the trees, sun and cloud |
| 2013-02-08 | BZGD | 3 | plastered / cover+ / partly | **yes**: trees white at 8, storm breaking by 10 |
| 2021-12-21 | MZAM | 3 | dusted / cover / clear | **overturn to near**: conifers bare; only frost on the leafless trees; cover days old |
| 2022-12-02 | XYUC | 3 | plastered / cover+ / clear | **yes**: everything white under a clear sky |
| 2022-12-15 | YVNH | 3 | plastered / cover+ / clear | yes, weak: the white is frost three days after the storm, with ground mist |
| 2023-01-03 | ECGQ | 3 | plastered / cover+ / partly | **yes**: white trees to 10, blue sky by noon |
| 2023-01-06 | UYAK | 3 | plastered / cover+ / clear | **yes**: the best day of the round |
| 2023-03-22 | RWUK | 3 | plastered / cover / partly | **yes**: white trees and sun at 8, gone by 10 |
| 2024-01-09 | SUEN | 3 | dusted / cover / overcast | **overturn to near**: conifers dark all morning, grey until noon |
| 2024-01-11 | CHPN | 3 | dusted / cover+ / clear | **yes**: fresh snow on the cliffs and low trees, clear |
| 2024-01-12 | JETC | 2 | dusted / cover+ / partly | **overturn to near**: conifers dark; the day after; one labeller said near |
| 2024-03-24 | OOHR | 3 | plastered / cover+ / socked | yes, weak: trees white only under cloud; breaks at 9 as it melts; Half Dome never shows |
| 2024-03-30 | NOZI | 3 | dusted / cover+ / partly | yes, weak: thin dusting, cloud breaking over white cliffs at 9, bare by 10 |

Near sample (all agreed): 2010-02-27 (could be no), 2013-02-09 (could be no), 2018-03-25 (could be no), 2021-02-02,
2022-12-03, 2022-12-05, 2023-01-07, 2023-01-08, 2023-01-12, 2023-01-21. None looks like a yes.
One inconsistency: 2023-01-21 (near, 2 of 3) and 2021-12-21 (yes, 3 of 3) show the same thing: old cover, clear sky,
bare conifers, frost on the bushes.

No sample (all agreed, bare meadow on every one): 2010-04-03, 2018-03-20, 2018-03-22, 2018-03-27, 2018-11-28, 2022-11-08,
2024-02-23, 2024-04-08, 2025-12-24, 2025-12-29.

What the three overturns would change (rerun in `/tmp/claude-0/s/812067163339/scratchpad/camera_regrade_r3_eyecheck/`):
- Storm table: nothing (S112 and S113 keep another yes day; 21 Dec 2021 is in no storm window).
- Frontier: only the 5-in-10 cells. The trip decided 2021-12-19 goes back to no: 4 in at 5 in 10 20 -> 19 of 23,
  3 in at 5 in 10 24 -> 23, 2 in at 5 in 10 26 -> 25. Every row at or under 2 trips a winter is identical.
- If the four weak yes days were also read as near: shot storms 78 -> 76 and 47 -> 45 (S117, S118 drop out).

Seen while checking: file times are standard time all year; the camera's own printed clock reads an hour later on
summer-time days (March 2018, March 2024). That matches the readme and is not an error.

## 4. Which statements changed and which did not

Did NOT change:
- "The live strong call is on the frontier": holds. 7 of 8; nothing with 8 trips or fewer has more than 7.
- "No lower snow bar is clearly better at the same trip count": holds. Every row up to 1.5 trips a winter is identical.
- "A lower bar with a higher share leans ahead by 1-2 trips": holds, and is now free of unknowns at 2 trips a winter
  (3 in at 7 in 10 17 of 19 against 5 in at 5 in 10 15 of 19). Still a lean, not a winner.
- The POSSIBLE band: 7 of 8 by camera, 5 of 8 with the park open. Unchanged.
- "Only the amount predicts a shot storm, step near 2 in": holds (9 of 20 up to 2.04 in, 34 of 38 over). Cold end,
  overnight end, last-12-hour snow and dry days still make the fit worse.
- The stay findings: hold. The scene comes on the last snow report morning (69 of 125); the trip-level numbers are identical.
- Stored-rule trips with a camera-yes morning: 7 of 8, 13 of 15, 2 of 2, 21 of 25. Unchanged.

Changed (numbers, not direction):
1. **"3 in at 7 in 10: 19 trips, 17 shot, 1 unknown" is now 17 shot, 2 no, 0 unknown.** The unknown trip (decided
   2018-03-20, stay 22-29 Mar 2018) had no shot morning. 17 of 19 is final.
2. **"Either forecast at 6 in 10: 18 trips, 15 shot, 1 unknown" is now 16 shot, 2 no, 0 unknown.**
3. **Storm counts: 115 seen / 71 shot is now 125 / 78; winters 2017-2026 40 shot storms is now 47** (3.9 a winter -> 4.3
   over all winters). The strong rule covers 7 of 47 (was 7 of 40), the 6-in-10 rule 13 of 47. Under 5 in: 21 of 47
   (was 14 of 40). The point that lowering the bar cannot reach the small storms is stronger.
4. The loose cells gain shot trips: 4 in at 5 in 10 19 -> 20 of 23 (rests on the doubtful 21 Dec 2021), 3 in at 6 in 10
   20 -> 22 of 30, 2 in at 5 in 10 25 -> 26 of 41.
5. "Unknown almost certainly means no" is too strong for listed storm days: of the 7 unknown trips settled, 4 were yes.
   For days outside every storm window it still mostly holds (6 of 217 labelled days were shot mornings, was 2 of 159).
6. Missing camera days: 371 -> 276; groups A to D (the 70 days that bore on the headline) are all in.
7. "The Dec 2025 storm is nearly unseen by the camera" is no longer true: seen on 23-29 Dec, no shot morning.

Fixed prose in the copy's regenerated `RESULTS.md` that is now stale (written text, not computed; I did not edit it):
"17 of 19 with 1 unknown" in verdict item 2; "At about 2 a winter there are 1 to 2: ." (the list is now empty);
"730 mornings"; the Dec 2025 sentence; and the "of 40" shot-storm denominators printed by the European step and in table headings (now 47).

## 5. How it was done, and choices to know about

- `merge_r3.py`: `merge.py` is a script, so importing it would rerun it and rewrite `merged.csv` as a 730-row file.
  Its `maj` function and `FIELDS` list are taken from its source and run alone. Check built in: the same code rebuilds
  all 730 rows of `merged_all.csv` from the round-1 and round-2 label files with 0 differences.
- New columns for the 62 new days: `reasons` = `r3_<group>`; the three station flags from the project's own tables
  (as round 2 did); `trips` empty; `control` 0. Nothing downstream reads them.
- The copy of `crlib.py` has three edits: where the project lives, which camera file to read, and one rule: a day
  re-labelled in round 3 that still has no valley picture counts as "camera down", not "never looked at" (it was fetched).
  Without that rule the 7 still-blind replaced days would stay "unknown" for ever.
- All 13 round-2 cap days that round 3 did not take already had usable pictures, so no listed-but-unfetched day is left.

## Files

| File | What |
|---|---|
| `/tmp/claude-0/s/812067163339/scratchpad/camtruth/merge_r3.py` | the merge (run: `python3 merge_r3.py`) |
| `/tmp/claude-0/s/812067163339/scratchpad/camtruth/merge_r3_out.txt` | its printed report |
| `/tmp/claude-0/s/812067163339/scratchpad/camtruth/merged_r3.csv` | the 116 round-3 days |
| `/tmp/claude-0/s/812067163339/scratchpad/camtruth/merged_all_r3.csv` | 792 days, column `round` |
| `/tmp/claude-0/s/812067163339/scratchpad/camtruth/replaced_r2_rows.csv` | the 54 old round-2 rows |
| `/tmp/claude-0/s/812067163339/scratchpad/camtruth/merged_all_r3_eyecheck.csv` | the same with my three overturns (sensitivity only) |
| `/tmp/claude-0/s/812067163339/scratchpad/camtruth/storm_analysis_r3.py`, `storm_analysis_r3_out.txt`, `storm_table_r3.json` | the storm table on the new file |
| `/tmp/claude-0/s/812067163339/scratchpad/camera_regrade_r3/` | the re-grade copy: new outputs, `RESULTS.md`, `missing_days.txt`; the old ones in `old_r2/` |
| `/tmp/claude-0/s/812067163339/scratchpad/camera_regrade_r3_eyecheck/` | the same run on the three-overturn file |
| `/tmp/claude-0/s/812067163339/scratchpad/r3_check/` | the picture sheets I looked at |
