# NWS watches, warnings and forecast discussions as a second trigger, a confirmation or a heads-up: backtest (24 Dec 2026)

Backtest only. Nothing in the live watcher, `rule.json`, `message.py`, `arrive.py` or anywhere outside this folder was changed, nothing was committed, no database was touched. Scripts, results and the list of cached files are at the end.

Words used here. **Strong rule (A0)** = the stored fly-tomorrow rule at 9 in 10 versions; **lower bar (B)** = the same at 6 in 10. **Watch** = Winter Storm Watch; **warning** = Winter Storm (or Blizzard / Heavy Snow) Warning; **advisory** = Winter Weather (before 2008: Snow) Advisory, all from NWS Hanford for the forecast zone that holds the valley. **Sent** = the time the product went out (not the start of the hazard it names). **First snow day** = the day before the first morning report of 1 in+ at the valley station or Hetch Hetchy (the project's convention: the report of day d+1 holds the snow of day d). **Last workable morning** = two mornings before the first snow day: decide at 7 AM Eastern (4 AM Pacific), fly the next day, be in the day before the snow. **Shot storm** = a storm with at least one camera-yes morning (camera table, 2009-2026). **5 in+** = the larger of the two station totals, as the camera study counts it.

## Summary

**Can NWS products add trips? No. Confirm the watcher's calls? No. Give an earlier heads-up? No. Are they worth showing as information? Yes, partly.**

1. **The stored lists reproduce first.** Strong rule 8 trips / 8 strict prizes / 7 with the park open / 7 with a camera shot morning; lower bar 15 / 12 / 9 / 13, trip for trip with `arrive.py`, in two harnesses (`s0_reproduce.py`, `s5_combined.py`).
2. **A watch is usually too late for a be-in-first trip.** Of 60 storms of 5 in+ since 2009, 41 had a watch at some point; it had been sent by 4 AM Pacific on the last workable morning for 18 (30%), a morning earlier for 4. Median lead to the first snow day 38 h (quartiles 24 to 62). In the ensemble winters (2017-2026, 33 storms of 5 in+): watch out on the last workable morning for 13, against the count at 6 in 10 for 18 and at 5 in 10 for 22. Where a storm had both a watch and a 6-in-10 morning (16 storms), the watch came later on 11, the same morning on 3, earlier on 2.
3. **As a requirement it would have cost most of the strong calls.** On the 8 strong-call mornings a watch was out on 4. The rule in the brief (count 5 in 10 or more AND a watch in effect with a text height at or under 4,500 ft, stored travel test) flies 4 trips, 2 strict prizes, and loses 6 of the 8 strong-call storms.
4. **As an extra trigger it adds nothing that pays.** "9 in 10, or 5 in 10 with a watch" (any reading of the watch: with or without the height test, with early warnings, with the park zone): 10 or 11 trips, 8 strict prizes, 7 with the park open, 8 with a camera shot. The 2 or 3 added trips are 24 Nov 2019 (snow, no view on paper; 2 camera-yes mornings), 26 Mar 2023 (part; no camera-yes morning) and, in one variant, 20 Mar 2018 (part). No added strict prize. Under 10 added cases by a wide margin: this says "no sign of a gain", not "proven useless".
5. **None of the 16 missed storms of 5 in+ is flown in time by a watch-gated rule that keeps the stored travel test.** Either no watch was out on the workable morning, or the forecast's own "tomorrow dry, snow the day after" test failed. Lowering the count alone to 5 in 10 (no NWS) flies 4 of them (3-6 and 9-11 Feb 2019 in one trip, 25-30 Dec 2021, 9 Nov 2022): that is the known 5-in-10 lead, not an NWS result.
6. **Using the NWS hazard start as the travel test does not rescue them either.** With "no NWS hazard before 6 PM tomorrow, and one starting within the day after" as the travel test, the combined rule flies 6 to 9 trips and 0 or 1 of the missed storms; the NWS start is later than the watcher's forecast start, so 4 strong calls move one or two days later and one flight lands in snow. Loosened to "after noon tomorrow" it covers 5 missed storms (11 trips, 8 strict prizes, 7 with the park open) but only 7 of the 11 trips are in before the snow: it buys trips by breaking the rule Phil set.
7. **The one positive lead is about timing, not triggering, and it is one case.** Keep the strong count (9 in 10) and let the NWS hazard start stand in for the travel test on mornings the stored test says LATE (variant U9): 9 trips, 9 strict prizes, 8 with the park open, 8 with a camera shot, all 9 in before the snow. The added trip is 8 Dec 2022 (30 of 31 versions; watch for the valley zone with the hazard from Friday 10 PM; 15 in at Hetch Hetchy): the same morning the snow-start study found with the forecast's own snow timing. So the two ideas are one idea ("late only by rain") and must not be added up. It supports an information line on a LATE message, not a rule.
8. **The watch alone (no ensemble) is a "possible"-grade bet with real false alarms.** Any watch: 21 trips, 9 strict prizes, 10 with nothing. With a text at or under 4,000 ft: 9 trips, 6 strict prizes, 5 with the park open, 7 camera, 1 nothing, 8 in first. On 2009-2016 (old zone, no ensemble needed): 5 trips, 2 prizes.
9. **As confirmation it does not separate the calls that paid.** Lower-bar trips that are not strong calls (8): watch out on 2, neither a strict prize (one had camera-yes mornings); no watch on 6, 5 strict prizes. All 5-in-10 trips under 9 in 10 (12): watch or early warning out on 3, 0 strict prizes; none out on 9, 8 strict prizes. If anything the sign is the wrong way, on 2 and 3 cases. The discussion's snow level (at or under 4,500 ft named: 8 trips, 6 prizes; not named: 4 trips, 2 prizes) is no better than chance at these counts.
10. **The forecast discussion, machine-read, is a weaker 4-7 day heads-up than the count.** On quiet mornings in 2017-2026 a discussion naming a snow level at or under 4,500 ft was followed by a 5 in+ storm 4-7 days later 17% of the time (base rate 7%); the ensemble count at 3 in 10 or more, 42%. When the count was under 3 in 10 the discussion flag was worth nothing (7% = the base rate). Yosemite Valley is named with snow in a discussion on 15 of 2,265 quiet mornings.
11. **The zone change makes the eras non-comparable, and the new zone is not what it looks like.** Until March 2019 the valley sat in one zone from Yosemite to Kings Canyon at all heights (9.9 watches a winter, 43% of watch episodes with under 1 in on the valley floor); from late 2021 it has its own zone (2.6 watches a winter). In its own zone a watch is credible when it comes (12 episodes: 10 with 1 in+ on the floor, 8 with 5 in+), but it is missing for 8 of 15 storms of 5 in+, including 14-16 Dec 2021 (13.7 in; an advisory two days in) and 15-19 Jan 2023 (14.5 in; nothing at all). The neighbouring park zone carried a watch for both.
12. **What is worth carrying in a message** (information only, section 7): the watch / warning state for the valley's zone and the park zone with the lowest height its text names, the hourly snow level and snowfall of the NWS grid cell (which sits 231 m, 757 ft, above the floor), and the age of each. Read once today: no alert for the valley, an advisory "above 6,000 ft" for the park zone, and a grid cell forecast of 3.6 in on Friday morning with the snow level crossing the floor: three NWS statements that do not agree, which is the reason to show them and not to act on them.

## 1. Inventory

Source: Iowa State IEM, events by point (37.745, -119.59), then one record per event with the send time and every text. 498 winter events from Nov 2005 to Feb 2026: **167 watches, 180 warnings** (177 winter storm, 2 heavy snow, 1 blizzard: 27 Feb - 1 Mar 2023), **151 advisories** (131 winter weather, 20 snow advisories before 2008).

Zone history at the point:

| Zone code at the valley point | Name | Events of any kind | First | Last | Winter events |
|---|---|---|---|---|---|
| CAC043 | (county or fire-weather zone) | 335 | 2005-02-21 | 2026-11-19 | 0 |
| CAZ096 | Sierra Nevada from Yosemite to Kings Canyon | 520 | 2005-11-29 | 2019-03-27 | 414 |
| CAZ296 | (county or fire-weather zone) | 18 | 2007-07-10 | 2018-11-11 | 0 |
| CAZ192 | Central Sierra | 74 | 2019-04-16 | 2021-07-30 | 54 |
| CAZ592 | (county or fire-weather zone) | 13 | 2019-10-27 | 2026-10-15 | 0 |
| CAZ324 | Yosemite Valley | 83 | 2021-09-08 | 2026-02-20 | 41 |

So: one big zone to March 2019 (CAZ096, "Sierra Nevada from Yosemite to Kings Canyon", every height), a renumbered big zone for two winters (CAZ192 "Central Sierra"), and from September 2021 the valley's own zone CAZ324 (CAZ323 = "Yosemite NP outside of the valley"). In the big-zone years a watch meant "somewhere between Yosemite and Kings Canyon, usually high up"; the only valley information is the lowest height the text names. In the valley-zone years the product is for the valley by construction, and a neighbouring zone often has one when the valley does not.

Per winter (a winter = July to June; counted by the hazard start). "Episodes" joins the watches of one weather system (hazard periods within 12 h); "under 1 in on the floor" uses the test's own snow reading (valley station, Hetch Hetchy where its report is missing) from the hazard's first day to the day after its end:

| Winter | Zone (CAZ) | Watches | Warnings | Advisories | Text names Yosemite Valley (watch / warning / advisory) | Text names a height at or under 4,500 ft (watch / warning / advisory) | Median hours from sent to hazard start (watch / warning) | Watch episodes / with under 1 in on the floor / with under 5 in |
|---|---|---|---|---|---|---|---|---|
| 2005-06 | 096 | 16 | 15 | 7 | 2 / 1 / 0 | 9 / 8 / 0 | 34.6 / 13.6 | 16 / 8 / 11 |
| 2006-07 | 096 | 9 | 9 | 8 | 0 / 1 / 1 | 7 / 7 / 4 | 37.0 / 15.5 | 8 / 3 / 5 |
| 2007-08 | 096 | 9 | 10 | 5 | 0 / 1 / 0 | 6 / 8 / 3 | 36.4 / 13.2 | 8 / 1 / 5 |
| 2008-09 | 096 | 14 | 13 | 10 | 0 / 0 / 0 | 7 / 8 / 6 | 33.9 / 15.5 | 12 / 3 / 7 |
| 2009-10 | 096 | 15 | 16 | 7 | 3 / 4 / 2 | 9 / 13 / 4 | 39.5 / 19.6 | 12 / 6 / 10 |
| 2010-11 | 096 | 20 | 20 | 12 | 13 / 12 / 7 | 12 / 12 / 8 | 37.9 / 16.3 | 16 / 3 / 7 |
| 2011-12 | 096 | 7 | 8 | 9 | 1 / 3 / 4 | 4 / 6 / 5 | 32.8 / 20.6 | 5 / 2 / 4 |
| 2012-13 | 096 | 3 | 4 | 7 | 2 / 1 / 5 | 2 / 1 / 5 | 47.1 / 17.3 | 3 / 1 / 2 |
| 2013-14 | 096 | 4 | 3 | 14 | 1 / 1 / 3 | 1 / 0 / 2 | 62.3 / 22.2 | 4 / 2 / 2 |
| 2014-15 | 096 | 5 | 5 | 6 | 0 / 0 / 1 | 0 / 0 / 4 | 40.5 / 22.9 | 3 / 2 / 3 |
| 2015-16 | 096 | 8 | 12 | 11 | 0 / 0 / 0 | 3 / 7 / 4 | 47.1 / 22.1 | 8 / 3 / 7 |
| 2016-17 | 096 | 8 | 14 | 4 | 0 / 0 / 0 | 2 / 8 / 0 | 50.9 / 23.6 | 8 / 5 / 7 |
| 2017-18 | 096 | 7 | 8 | 6 | 0 / 0 / 0 | 2 / 2 / 3 | 45.4 / 21.9 | 7 / 4 / 5 |
| 2018-19 | 096+192 | 14 | 15 | 16 | 0 / 0 / 0 | 3 / 3 / 2 | 39.7 / 16.1 | 11 / 7 / 7 |
| 2019-20 | 192 | 8 | 8 | 6 | 0 / 0 / 0 | 4 / 4 / 3 | 67.7 / 30.4 | 7 / 3 / 5 |
| 2020-21 | 192 | 7 | 4 | 11 | 0 / 0 / 0 | 4 / 3 / 2 | 56.4 / 22.8 | 7 / 3 / 6 |
| 2021-22 | 324 | 2 | 1 | 4 | 2 / 1 / 4 | 1 / 1 / 3 | 32.4 / 12.8 | 1 / 0 / 0 |
| 2022-23 | 324 | 5 | 9 | 1 | 2 / 4 / 0 | 5 / 9 / 1 | 57.6 / 31.4 | 5 / 0 / 2 |
| 2023-24 | 324 | 3 | 4 | 5 | 2 / 2 / 0 | 2 / 3 / 4 | 56.6 / 34.2 | 3 / 1 / 1 |
| 2024-25 | 324 | 2 | 1 | 2 | 2 / 1 / 1 | 1 / 1 / 1 | 55.7 / 34.5 | 2 / 1 / 1 |
| 2025-26 | 324 | 1 | 1 | 0 | 0 / 0 / 0 | 1 / 1 / 0 | 58.2 / 34.2 | 1 / 0 / 0 |

By era:

| Era | Product | Events | A winter | Name Yosemite Valley | Height at or under 4,500 ft | at or under 4,000 ft | No height named | 1 in+ on the floor during it | 5 in+ | Under 1 in | Median hours sent to start |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2006-2019 CAZ096 (Yosemite to Kings Canyon, all heights) | watch | 139 | 9.9 | 22 | 67 | 58 | 2 | 74 | 40 | 65 | 39.0 |
| 2006-2019 CAZ096 (Yosemite to Kings Canyon, all heights) | warning | 152 | 10.9 | 24 | 83 | 69 | 6 | 80 | 44 | 72 | 17.9 |
| 2006-2019 CAZ096 (Yosemite to Kings Canyon, all heights) | advisory | 122 | 8.7 | 23 | 50 | 44 | 4 | 49 | 18 | 73 | 15.7 |
| 2020-2021 CAZ192 | watch | 15 | 7.5 | 0 | 8 | 7 | 0 | 8 | 3 | 7 | 59.9 |
| 2020-2021 CAZ192 | warning | 12 | 6.0 | 0 | 7 | 6 | 0 | 7 | 4 | 5 | 28.9 |
| 2020-2021 CAZ192 | advisory | 17 | 8.5 | 0 | 5 | 4 | 1 | 3 | 0 | 14 | 33.7 |
| 2022-2026 CAZ324 Yosemite Valley | watch | 13 | 2.6 | 8 | 10 | 10 | 2 | 11 | 9 | 2 | 56.6 |
| 2022-2026 CAZ324 Yosemite Valley | warning | 16 | 3.2 | 8 | 15 | 15 | 0 | 15 | 12 | 1 | 32.8 |
| 2022-2026 CAZ324 Yosemite Valley | advisory | 12 | 2.4 | 5 | 9 | 9 | 1 | 10 | 4 | 2 | 28.6 |

Since the split, the park zone against the valley zone:

| Winter | Park zone CAZ323: watches / warnings / advisories | Valley zone CAZ324: watches / warnings / advisories | Park watch / warning events that also covered the valley zone |
|---|---|---|---|
| 2021-22 | 5 / 5 / 12 | 2 / 1 / 4 | 1 |
| 2022-23 | 16 / 20 / 3 | 5 / 9 / 1 | 14 |
| 2023-24 | 8 / 12 / 17 | 3 / 4 / 5 | 6 |
| 2024-25 | 7 / 10 / 11 | 2 / 1 / 2 | 3 |
| 2025-26 | 6 / 8 / 5 | 1 / 1 / 0 | 2 |
| 2026-27 | 3 / 3 / 5 | 0 / 0 / 0 | 0 |

Reading of it:
- **Counts are not comparable across the zone change.** 9.9 watches a winter became 2.6. The big-zone products name a height at or under 4,500 ft in about half the cases (watches 67 of 139, warnings 83 of 152); those are the ones that say anything about the floor.
- **Yosemite Valley is named in the body of the text in 30 of 167 watches and 32 of 180 warnings.** 2011 stands out (13 of 20 watches); no watch or warning names it from 2015 to 2021. Naming is a habit of the forecaster of the year, not a signal.
- **The first text of a watch sometimes names no height at all** (4 of the 29 watches of winters 2017-2019, 2 of 8 in 2019-20, 5 of the 13 since the valley has its own zone; almost never before 2017). The watch for the 1-3 March 2018 storm (20.9 in at the valley station) said "16 to 24 inches" and its warning "above 7000 feet"; the watches in effect on the strong-call mornings of 2 Mar 2017 and 13 Jan 2020 named none.
- **A watch now goes out earlier than it used to**: median 39 h from sent to hazard start in 2006-2019, 57 to 60 h since 2020.
- **False alarms of the watch for the valley floor** (watch episodes with under 1 in on the floor): 12 of 32 in 2006-2008, 38 of 89 in 2009-2019, 6 of 14 in 2020-2021, 2 of 12 in 2022-2026. Per winter in the table above and in section 5.

## 2. Storm by storm (camera table, 128 storms, winters 2009-2026)

The camera table's storms are the station storm list (1 in+ reported at either station, joined when 2 days or less apart): one list serves both. A product belongs to a storm when its hazard period overlaps the storm (first snow day 4 AM Pacific to the last report day 10 AM, 12 h either side). Lead = 4 AM Pacific on the first snow day minus the time sent; 48 h or more = out on the last workable morning. The full table is `storms_nws.csv` (every storm, every column); storms of 5 in+ here:

| Storm | Snow reports | Valley / Hetch Hetchy in | Shot morning | Watch lead h | Watch out on the last workable morning | Warning lead h | Lowest height in the text ft | Amount the text gives near that height, in (rough reading) | Park zone watch (2022 on) | Flown by |
|---|---|---|---|---|---|---|---|---|---|---|
| S001 | 14 Dec 2008 to 16 Dec | 14.6 / 11.5 | yes | -9 | no | -24 | 1000 | 12-24 |  |  |
| S003 | 25 Dec 2008 to 26 Dec | 0.0 / 10.0 | yes | 24 | no | 16 | 2000 | 12-24 |  |  |
| S005 | 9 Feb 2009 to 14 Feb | 9.5 / 27.5 | yes | 14 | no | 0 | 2000 | 12-18 |  |  |
| S006 | 17 Feb 2009 to 18 Feb | 0.0 / 12.0 | yes | 62 | yes | 26 | 3500 |  |  |  |
| S010 | 7 Dec 2009 to 8 Dec | 0.0 / 12.0 | yes | 14 | no | -6 | 1000 | 12-24 |  |  |
| S014 | 19 Jan 2010 to 23 Jan | 28.9 / 20.0 | no | 48 | no | 24 | 2000 | 4-6 |  |  |
| S016 | 4 Mar 2010 | 6.0 / 5.5 | yes |  | - |  |  |  |  |  |
| S020 | 5 Apr 2010 | 0.0 / 10.0 | no | 25 | no | 9 | 4000 |  |  |  |
| S022 | 20 Nov 2010 to 24 Nov | 0.0 / 30.0 | yes | 37 | no | 13 | 4000 | 12-24 |  |  |
| S023 | 28 Nov 2010 | 0.0 / 6.0 | yes | 38 | no | 25 | 5000 |  |  |  |
| S026 | 29 Dec 2010 to 2 Jan | 6.0 / 7.0 | no | 25 | no | 13 | 4000 | 12-12 |  |  |
| S028 | 17 Feb 2011 to 19 Feb | 20.5 / 27.5 | yes | 38 | no | 15 | 2000 | 6-12 |  |  |
| S029 | 25 Feb 2011 to 26 Feb | 10.0 / 7.5 | yes | 13 | no | 1 | 4000 | 36-36 |  |  |
| S030 | 18 Mar 2011 to 21 Mar | 28.5 / 0.0 | no | 9 | no | -34 | 2500 | 48-48 |  |  |
| S031 | 24 Mar 2011 to 25 Mar | 10.0 / 0.0 | no | 36 | no | 14 | 3000 | 36-36 |  |  |
| S033 | 4 Nov 2011 to 6 Nov | 4.5 / 5.5 | not seen |  | - |  |  |  |  |  |
| S034 | 13 Feb 2012 to 15 Feb | 10.0 / 3.0 | yes |  | - |  |  |  |  |  |
| S036 | 17 Mar 2012 to 21 Mar | 23.0 / 11.5 | yes | 38 | no | 16 | 2500 | 4-8 |  |  |
| S037 | 1 Apr 2012 | 2.5 / 5.0 | yes |  | - | 15 | 4000 | 3-6 |  |  |
| S039 | 9 Nov 2012 to 10 Nov | 6.5 / 6.0 | yes |  | - |  |  |  |  |  |
| S041 | 22 Dec 2012 to 26 Dec | 12.5 / 0.0 | yes | 60 | yes | 24 | 4000 |  |  |  |
| S045 | 7 Dec 2013 to 8 Dec | 10.0 / 6.0 | yes | 61 | yes |  | 1000 | 6-12 |  |  |
| S047 | 30 Mar 2014 to 2 Apr | 8.5 / 5.0 | yes | 0 | no | -35 | 5000 |  |  |  |
| S052 | 11 Dec 2015 | 2.2 / 7.5 | no | 48 | yes | 37 | 4000 | 2-4 |  |  |
| S055 | 24 Dec 2015 to 26 Dec | 11.1 / 5.0 | yes |  | - | 62 | 7000 |  |  |  |
| S056 | 6 Jan 2016 to 7 Jan | 9.1 / 10.0 | yes | 39 | no | 16 | 4000 | 8-16 |  |  |
| S058 | 31 Jan 2016 to 1 Feb | 5.8 / 6.0 | yes | 62 | yes | 40 | 2500 | 3-6 |  |  |
| S061 | 27 Nov 2016 | 0.5 / 6.0 | yes |  | - | 15 | 4000 |  |  |  |
| S064 | 11 Jan 2017 to 13 Jan | 11.0 / 4.0 | yes |  | - | 24 | 4000 | 12-12 |  |  |
| S065 | 20 Jan 2017 to 24 Jan | 39.6 / 27.5 | yes |  | - | 48 | 3000 |  |  | strong |
| S068 | 5 Mar 2017 to 6 Mar | 8.7 / 7.5 | no | 50 | yes | 15 | 3000 | 3-12 |  | strong |
| S071 | 23 Feb 2018 | 0.0 / 8.5 | no |  | - |  |  |  |  |  |
| S072 | 27 Feb 2018 to 4 Mar | 20.9 / 38.5 | yes | -33 | no | -48 | 7000 |  |  | strong |
| S073 | 15 Mar 2018 to 17 Mar | 9.0 / 4.5 | yes | 64 | yes | 48 | 4000 | 12-24 |  | 6 in 10 |
| S075 | 1 Dec 2018 to 2 Dec | 6.0 / 7.5 | yes | 86 | yes | 50 | 5000 |  |  |  |
| S077 | 3 Feb 2019 to 6 Feb | 25.5 / 19.0 | yes | 51 | yes | 25 | 4000 |  |  |  |
| S078 | 9 Feb 2019 to 11 Feb | 22.5 / 16.0 | yes | 24 | no | 4 | 3000 |  |  |  |
| S079 | 15 Feb 2019 to 18 Feb | 20.0 / 25.5 | yes | 63 | yes | 39 | 4500 |  |  |  |
| S082 | 27 Nov 2019 to 29 Nov | 26.0 / 16.0 | yes | 75 | yes | 38 | 1500 | 6-12 |  | 6 in 10 |
| S083 | 17 Jan 2020 | 4.5 / 8.5 | yes | 96 | yes | 40 | 4000 | 4-8 |  | strong |
| S085 | 25 Mar 2020 to 26 Mar | 0.1 / 6.0 | no |  | - |  |  |  |  |  |
| S086 | 6 Apr 2020 | 0.0 / 9.0 | yes | 64 | yes | 25 | 4500 | 12-24 |  |  |
| S088 | 25 Jan 2021 to 29 Jan | 1.0 / 27.0 | yes | 38 | no | -48 | 2000 | 4-12 |  | 6 in 10 |
| S090 | 10 Mar 2021 to 11 Mar | 8.0 / 7.0 | yes | 25 | no | 16 | 3000 | 3-9 |  |  |
| S091 | 15 Mar 2021 | 4.0 / 6.0 | yes | 23 | no |  | 4000 | 5-10 |  |  |
| S092 | 14 Dec 2021 to 16 Dec | 13.7 / 12.5 | yes |  | - |  |  |  | 72 h, 3000 ft | strong |
| S093 | 25 Dec 2021 to 30 Dec | 29.1 / 21.5 | no | -7 | no | -47 | 1500 | 6-6 | 111 h, 6000 ft |  |
| S095 | 5 Mar 2022 | 1.5 / 5.0 | not seen |  | - |  |  |  |  |  |
| S097 | 9 Nov 2022 | 0.0 / 5.0 | yes |  | - | 66 | 4000 | 12-24 | 112 h, 4000 ft |  |
| S099 | 11 Dec 2022 to 12 Dec | 0.0 / 15.0 | yes | 64 | yes | 39 | 3000 |  | 64 h, 3000 ft | 6 in 10 |
| S103 | 15 Jan 2023 to 19 Jan | 14.5 / 18.0 | yes |  | - |  |  |  | 63 h, 3500 ft |  |
| S106 | 22 Feb 2023 to 1 Mar | 47.0 / 51.0 | yes | 28 | no | 16 | 1000 | 24-60 | 28 h, 1000 ft | 6 in 10 |
| S107 | 5 Mar 2023 to 6 Mar | 0.0 / 16.0 | yes |  | - | 39 | 1000 |  | warning only, 1000 ft | 6 in 10 |
| S111 | 3 Jan 2024 | 0.0 / 6.0 | no |  | - | -8 | 4000 | 3-6 | warning only, 4000 ft |  |
| S112 | 7 Jan 2024 | 0.0 / 6.0 | yes | 51 | yes | 39 | 4000 | 6-12 | 51 h, 4000 ft |  |
| S114 | 8 Feb 2024 | 5.0 / 6.0 | yes |  | - |  |  |  |  |  |
| S116 | 3 Mar 2024 to 4 Mar | 7.0 / 9.0 | yes | 110 | yes | 86 | 2500 | 12-24 | 111 h, 2500 ft | strong |
| S119 | 6 Apr 2024 | 0.0 / 7.0 | no |  | - |  |  |  |  |  |
| S123 | 13 Mar 2025 to 18 Mar | 14.4 / 17.3 | yes | 63 | yes | 40 | 3000 | 48-48 | 63 h, 3000 ft | strong |
| S127 | 17 Feb 2026 to 20 Feb | 35.0 / 21.5 | yes | 64 | yes | 40 | 2000 | 12-24 | 64 h, 2000 ft | strong |

The 2x2 tables. A = predictor yes and outcome yes, B = predictor yes and outcome no, C = predictor no and outcome yes, D = neither. Precision = A / (A + B): of the storms with the product, the share with the outcome. Recall = A / (A + C): of the storms with the outcome, the share with the product. `*` = under 10 storms with the predictor. These tables are over STORMS (something did snow at a station); a product with no storm at all is in the episode table below, which is the honest precision.

Outcome = shot storm (115 storms the camera saw):

| Predictor | All 2009-2026: A / B / C / D | precision / recall | Big zone 2009-2021: A / B / C / D | precision / recall | Valley zone 2022-2026: A / B / C / D | precision / recall | Ensemble winters 2017-2026: A / B / C / D | precision / recall |
|---|---|---|---|---|---|---|---|---|
| Watch issued | 40 / 19 / 31 / 25 | 68% / 56% | 34 / 17 / 17 / 21 | 67% / 67% | 6 / 2 / 14 / 4* | 75% / 30% | 21 / 4 / 19 / 13 | 84% / 53% |
| Watch out on the last workable morning (48 h+) | 20 / 5 / 51 / 39 | 80% / 28% | 15 / 4 / 36 / 34 | 79% / 29% | 5 / 1 / 15 / 5* | 83% / 25% | 15 / 2 / 25 / 15 | 88% / 38% |
| Warning issued | 46 / 21 / 25 / 23 | 69% / 65% | 38 / 18 / 13 / 20 | 68% / 75% | 8 / 3 / 12 / 3 | 73% / 40% | 25 / 6 / 15 / 11 | 81% / 62% |
| Watch, warning or advisory | 58 / 34 / 13 / 10 | 63% / 82% | 47 / 29 / 4 / 9 | 62% / 92% | 11 / 5 / 9 / 1 | 69% / 55% | 30 / 10 / 10 / 7 | 75% / 75% |
| Watch / warning text names a height at or under 4,500 ft | 42 / 20 / 29 / 24 | 68% / 59% | 34 / 17 / 17 / 21 | 67% / 67% | 8 / 3 / 12 / 3 | 73% / 40% | 24 / 5 / 16 / 12 | 83% / 60% |
| ... at or under 4,000 ft | 38 / 18 / 33 / 26 | 68% / 54% | 30 / 15 / 21 / 23 | 67% / 59% | 8 / 3 / 12 / 3 | 73% / 40% | 22 / 5 / 18 / 12 | 81% / 55% |
| Watch / warning that speaks for the floor (4,500 ft, or the valley zone itself) | 42 / 20 / 29 / 24 | 68% / 59% | 34 / 17 / 17 / 21 | 67% / 67% | 8 / 3 / 12 / 3 | 73% / 40% | 24 / 5 / 16 / 12 | 83% / 60% |
| Watch or warning, valley or park zone | 55 / 24 / 16 / 20 | 70% / 77% | 40 / 20 / 11 / 18 | 67% / 78% | 15 / 4 / 5 / 2 | 79% / 75% | 33 / 7 / 7 / 10 | 82% / 82% |

Outcome = 5 in+ at either station (128 storms):

| Predictor | All 2009-2026: A / B / C / D | precision / recall | Big zone 2009-2021: A / B / C / D | precision / recall | Valley zone 2022-2026: A / B / C / D | precision / recall | Ensemble winters 2017-2026: A / B / C / D | precision / recall |
|---|---|---|---|---|---|---|---|---|
| Watch issued | 41 / 19 / 19 / 49 | 68% / 68% | 34 / 17 / 11 / 29 | 67% / 76% | 7 / 2 / 8 / 20* | 78% / 47% | 20 / 6 / 13 / 29 | 77% / 61% |
| Watch out on the last workable morning (48 h+) | 18 / 8 / 42 / 60 | 69% / 30% | 13 / 6 / 32 / 40 | 68% / 29% | 5 / 2 / 10 / 20* | 71% / 33% | 13 / 5 / 20 / 30 | 72% / 39% |
| Warning issued | 47 / 22 / 13 / 46 | 68% / 78% | 37 / 19 / 8 / 27 | 66% / 82% | 10 / 3 / 5 / 19 | 77% / 67% | 25 / 8 / 8 / 27 | 76% / 76% |
| Watch, warning or advisory | 56 / 42 / 4 / 26 | 57% / 93% | 43 / 35 / 2 / 11 | 55% / 96% | 13 / 7 / 2 / 15 | 65% / 87% | 30 / 14 / 3 / 21 | 68% / 91% |
| Watch / warning text names a height at or under 4,500 ft | 44 / 20 / 16 / 48 | 69% / 73% | 34 / 17 / 11 / 29 | 67% / 76% | 10 / 3 / 5 / 19 | 77% / 67% | 24 / 7 / 9 / 28 | 77% / 73% |
| ... at or under 4,000 ft | 42 / 16 / 18 / 52 | 72% / 70% | 32 / 13 / 13 / 33 | 71% / 71% | 10 / 3 / 5 / 19 | 77% / 67% | 22 / 7 / 11 / 28 | 76% / 67% |
| Watch / warning that speaks for the floor (4,500 ft, or the valley zone itself) | 44 / 20 / 16 / 48 | 69% / 73% | 34 / 17 / 11 / 29 | 67% / 76% | 10 / 3 / 5 / 19 | 77% / 67% | 24 / 7 / 9 / 28 | 77% / 73% |
| Watch or warning, valley or park zone | 51 / 35 / 9 / 33 | 59% / 85% | 39 / 21 / 6 / 25 | 65% / 87% | 12 / 14 / 3 / 8 | 46% / 80% | 28 / 19 / 5 / 16 | 60% / 85% |

Outcome = 5 in+ at the valley station itself (128 storms; 16 of the 23 storms that are 5 in+ only at Hetch Hetchy have valley reports missing, so this undercounts):

| Predictor | All 2009-2026: A / B / C / D | precision / recall | Big zone 2009-2021: A / B / C / D | precision / recall | Valley zone 2022-2026: A / B / C / D | precision / recall | Ensemble winters 2017-2026: A / B / C / D | precision / recall |
|---|---|---|---|---|---|---|---|---|
| Watch issued | 28 / 32 / 9 / 59 | 47% / 76% | 23 / 28 / 6 / 34 | 45% / 79% | 5 / 4 / 3 / 25* | 56% / 62% | 14 / 12 / 5 / 37 | 54% / 74% |
| Watch out on the last workable morning (48 h+) | 12 / 14 / 25 / 77 | 46% / 32% | 9 / 10 / 20 / 52 | 47% / 31% | 3 / 4 / 5 / 25* | 43% / 38% | 9 / 9 / 10 / 40 | 50% / 47% |
| Warning issued | 30 / 39 / 7 / 52 | 43% / 81% | 25 / 31 / 4 / 31 | 45% / 86% | 5 / 8 / 3 / 21 | 38% / 62% | 16 / 17 / 3 / 32 | 48% / 84% |
| Watch, warning or advisory | 35 / 63 / 2 / 28 | 36% / 95% | 28 / 50 / 1 / 12 | 36% / 97% | 7 / 13 / 1 / 16 | 35% / 88% | 18 / 26 / 1 / 23 | 41% / 95% |
| Watch / warning text names a height at or under 4,500 ft | 27 / 37 / 10 / 54 | 42% / 73% | 22 / 29 / 7 / 33 | 43% / 76% | 5 / 8 / 3 / 21 | 38% / 62% | 14 / 17 / 5 / 32 | 45% / 74% |
| ... at or under 4,000 ft | 26 / 32 / 11 / 59 | 45% / 70% | 21 / 24 / 8 / 38 | 47% / 72% | 5 / 8 / 3 / 21 | 38% / 62% | 13 / 16 / 6 / 33 | 45% / 68% |
| Watch / warning that speaks for the floor (4,500 ft, or the valley zone itself) | 27 / 37 / 10 / 54 | 42% / 73% | 22 / 29 / 7 / 33 | 43% / 76% | 5 / 8 / 3 / 21 | 38% / 62% | 14 / 17 / 5 / 32 | 45% / 74% |
| Watch or warning, valley or park zone | 33 / 53 / 4 / 38 | 38% / 89% | 26 / 34 / 3 / 28 | 43% / 90% | 7 / 19 / 1 / 10 | 27% / 88% | 18 / 29 / 1 / 20 | 38% / 95% |

Among storms of 5 in+ only (58 the camera saw): does the product tell the shot storms from the others?

| Predictor | All 2009-2026: A / B / C / D | precision / recall | Big zone 2009-2021: A / B / C / D | precision / recall | Valley zone 2022-2026: A / B / C / D | precision / recall | Ensemble winters 2017-2026: A / B / C / D | precision / recall |
|---|---|---|---|---|---|---|---|---|
| Watch issued | 33 / 8 / 13 / 4 | 80% / 72% | 27 / 7 / 8 / 2 | 79% / 77% | 6 / 1 / 5 / 2* | 86% / 55% | 18 / 2 / 8 / 4 | 90% / 69% |
| Watch out on the last workable morning (48 h+) | 16 / 2 / 30 / 10 | 89% / 35% | 11 / 2 / 24 / 7 | 85% / 31% | 5 / 0 / 6 / 3* | 100% / 45% | 12 / 1 / 14 / 5 | 92% / 46% |
| Warning issued | 38 / 9 / 8 / 3 | 81% / 83% | 30 / 7 / 5 / 2 | 81% / 86% | 8 / 2 / 3 / 1 | 80% / 73% | 22 / 3 / 4 / 3 | 88% / 85% |
| Watch, warning or advisory | 44 / 11 / 2 / 1 | 80% / 96% | 34 / 8 / 1 / 1 | 81% / 97% | 10 / 3 / 1 / 0 | 77% / 91% | 25 / 5 / 1 / 1 | 83% / 96% |
| Watch / warning text names a height at or under 4,500 ft | 35 / 9 / 11 / 3 | 80% / 76% | 27 / 7 / 8 / 2 | 79% / 77% | 8 / 2 / 3 / 1 | 80% / 73% | 21 / 3 / 5 / 3 | 88% / 81% |
| ... at or under 4,000 ft | 33 / 9 / 13 / 3 | 79% / 72% | 25 / 7 / 10 / 2 | 78% / 71% | 8 / 2 / 3 / 1 | 80% / 73% | 19 / 3 / 7 / 3 | 86% / 73% |
| Watch / warning that speaks for the floor (4,500 ft, or the valley zone itself) | 35 / 9 / 11 / 3 | 80% / 76% | 27 / 7 / 8 / 2 | 79% / 77% | 8 / 2 / 3 / 1 | 80% / 73% | 21 / 3 / 5 / 3 | 88% / 81% |
| Watch or warning, valley or park zone | 42 / 9 / 4 / 3 | 82% / 91% | 32 / 7 / 3 / 2 | 82% / 91% | 10 / 2 / 1 / 1 | 83% / 91% | 25 / 3 / 1 / 3 | 89% / 96% |

By episode (the honest precision: every watch / warning system of November to April, whether or not a storm reached the stations):

| Product | Era | Episodes | 1 in+ on the floor | 5 in+ | Under 1 in | With a shot storm | Text at or under 4,500 ft | ... of them 1 in+ | ... 5 in+ | ... shot storm |
|---|---|---|---|---|---|---|---|---|---|---|
| watch | 2006-2008 (before the camera table) | 32 | 20 | 11 | 12 | - | 22 | 17 | 10 | - |
| watch | 2009-2019 CAZ096 | 89 | 51 | 28 | 38 | 31 | 43 | 32 | 19 | 19 |
| watch | 2020-2021 CAZ192 | 14 | 8 | 3 | 6 | 8 | 8 | 8 | 3 | 8 |
| watch | 2022-2026 CAZ324 | 12 | 10 | 8 | 2 | 7 | 10 | 10 | 8 | 7 |
| watch | 2017-2026 | 52 | 28 | 18 | 24 | 23 | 25 | 23 | 15 | 19 |
| warning | 2006-2008 (before the camera table) | 32 | 18 | 10 | 14 | - | 23 | 17 | 9 | - |
| warning | 2009-2019 CAZ096 | 98 | 55 | 30 | 43 | 36 | 55 | 43 | 24 | 27 |
| warning | 2020-2021 CAZ192 | 11 | 7 | 4 | 4 | 7 | 7 | 7 | 4 | 7 |
| warning | 2022-2026 CAZ324 | 15 | 14 | 11 | 1 | 9 | 14 | 14 | 11 | 9 |
| warning | 2017-2026 | 58 | 35 | 24 | 23 | 28 | 33 | 31 | 21 | 25 |
| watch or warning | 2006-2008 (before the camera table) | 34 | 20 | 11 | 14 | - | 24 | 18 | 10 | - |
| watch or warning | 2009-2019 CAZ096 | 102 | 58 | 31 | 44 | 38 | 63 | 48 | 26 | 31 |
| watch or warning | 2020-2021 CAZ192 | 15 | 9 | 4 | 6 | 9 | 9 | 9 | 4 | 9 |
| watch or warning | 2022-2026 CAZ324 | 16 | 14 | 11 | 2 | 9 | 14 | 14 | 11 | 9 |
| watch or warning | 2017-2026 | 63 | 37 | 24 | 26 | 30 | 37 | 34 | 22 | 28 |
| advisory | 2006-2008 (before the camera table) | 17 | 11 | 4 | 6 | - | 6 | 5 | 2 | - |
| advisory | 2009-2019 CAZ096 | 78 | 34 | 12 | 44 | 20 | 39 | 24 | 8 | 15 |
| advisory | 2020-2021 CAZ192 | 17 | 3 | 0 | 14 | 2 | 5 | 3 | 0 | 2 |
| advisory | 2022-2026 CAZ324 | 12 | 10 | 4 | 2 | 3 | 9 | 8 | 4 | 1 |
| advisory | 2017-2026 | 47 | 18 | 7 | 29 | 9 | 19 | 14 | 5 | 5 |

What the tables say:
- **A warning was issued for about 8 in 10 storms of 5 in+ in the big-zone years (37 of 45), a watch for 3 in 4 (34 of 45); in the valley-zone years a warning for 10 of 15 and a watch for 7 of 15.** Recall fell with the zone change because the valley zone needs the floor itself to qualify. Counting the park zone as well brings it back (12 of 15).
- **Precision as a storm detector is about the same for 5 in+ and for a shot storm, in every era**, when measured over storms (2 in 3 to 3 in 4). Measured over episodes it is lower in the big-zone years (watch: 28 of 89 episodes had 5 in+ on the floor, 31 a shot storm) and high in the valley-zone years (8 and 7 of 12).
- **The height test helps in the big-zone years, where it has to**: watch episodes with a text at or under 4,500 ft, 43, of which 32 had 1 in+ on the floor and 19 had 5 in+ (against 51 and 28 of all 89). It still leaves 11 of 43 with under an inch.
- **Among storms of 5 in+, no product separates shot storms from the rest** (precision 77 to 89% with the product, and the base rate is already 46 of 58 = 79%).
- **"5 in+ at the valley station" is predicted worst** (precision 36 to 47%): the products are written for a zone, not the gauge, and the gauge has gaps.

## 3. Timing against the travel constraint

| Storms | Era | n | Watch ever | Watch out 1 morning before the snow (too late) | 2 mornings (last workable) | 3 mornings | 4 mornings | Watch or warning out: 2 / 3 mornings | With a text at or under 4,500 ft: 2 / 3 mornings | Watch lead h: median (quartiles) | Measured to the first 3 in+ day: 2 / 3 mornings |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all storms | All 2009-2026 | 128 | 60 | 48 | 26 | 8 | 1 | 29 / 8 | 14 / 4 | 39 (25 to 62) | 30 / 12 |
| all storms | Big zone 2009-2021 | 91 | 51 | 40 | 19 | 5 | 0 | 21 / 5 | 7 / 2 | 38 (24 to 61) | 23 / 9 |
| all storms | Valley zone 2022-2026 | 37 | 9 | 8 | 7 | 3 | 1 | 8 / 3 | 7 / 2 | 64 (51 to 86) | 7 / 3 |
| all storms | Ensemble winters 2017-2026 | 68 | 26 | 23 | 18 | 7 | 1 | 20 / 7 | 11 / 4 | 63 (28 to 75) | 18 / 10 |
| storms of 5 in+ | All 2009-2026 | 60 | 41 | 33 | 18 | 4 | 1 | 21 / 4 | 12 / 2 | 38 (24 to 62) | 22 / 8 |
| storms of 5 in+ | Big zone 2009-2021 | 45 | 34 | 27 | 13 | 3 | 0 | 15 / 3 | 6 / 1 | 38 (24 to 61) | 17 / 7 |
| storms of 5 in+ | Valley zone 2022-2026 | 15 | 7 | 6 | 5 | 1 | 1 | 6 / 1 | 6 / 1 | 63 (28 to 64) | 5 / 1 |
| storms of 5 in+ | Ensemble winters 2017-2026 | 33 | 20 | 18 | 13 | 4 | 1 | 15 / 4 | 9 / 2 | 63 (28 to 64) | 13 / 7 |
| shot storms of 5 in+ | All 2009-2026 | 46 | 33 | 27 | 16 | 4 | 1 | 19 / 4 | 11 / 2 | 39 (24 to 63) | 19 / 7 |
| shot storms of 5 in+ | Big zone 2009-2021 | 35 | 27 | 21 | 11 | 3 | 0 | 13 / 3 | 5 / 1 | 38 (23 to 62) | 14 / 6 |
| shot storms of 5 in+ | Valley zone 2022-2026 | 11 | 6 | 6 | 5 | 1 | 1 | 6 / 1 | 6 / 1 | 64 (51 to 64) | 5 / 1 |
| shot storms of 5 in+ | Ensemble winters 2017-2026 | 26 | 18 | 17 | 12 | 4 | 1 | 14 / 4 | 9 / 2 | 63 (28 to 64) | 12 / 6 |

Columns 5 to 8 count storms whose watch had been SENT by 4 AM Pacific that many mornings before the first snow day. 14 of the 60 storms of 5 in+ open with a light day (for example 27 Feb 2018: 1 in, then 20 in from 1 March); the last column measures to the first day of 3 in+ instead, which is kinder to the watch.

- **Storms of 5 in+, 2009-2026 (60): watch ever 41; out the morning before the snow (too late to be in first) 33; out on the last workable morning 18; a morning earlier 4; two mornings earlier 1.** Measured to the first 3 in+ day: 22 and 8.
- **Shot storms of 5 in+ (46): 33 ever, 16 on the last workable morning, 4 a morning earlier.**
- **Valley-zone years (15 storms of 5 in+): watch out on the last workable morning for 5; valley or park zone, 9.**
- **Lead from sent to the first snow day: median 38 h, quartiles 24 to 62 h, range -33 to +110 h.** Warnings: median 16 h.
- **Three of the 18 "in time" watches had been out for under 3 hours** at 4 AM Pacific (0.4, 1.9 and 2.6 h). Hanford sends 35 of its 167 watches between midnight and 4 AM Pacific and 8 more between 4 and 6 AM: a decision an hour or two earlier would lose some, an hour later would gain some.

Against the ensemble count (winters 2017-2026, storms of 5 in+; "mornings before the snow": 2 = the last workable morning, larger = earlier; the count is the best count for a clear day of that storm, whatever the travel timing):

| Storm | First snow report | Valley / Hetch Hetchy in | Shot | Flown by, or why not | Watch first out (mornings before the snow) | Watch or warning | Count first at 5 in 10 | 6 in 10 | 9 in 10 | Mornings the count AND the timing worked: 5 / 6 / 9 in 10 | Lowest height in the text ft |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S061 | 27 Nov 2016 | 0.5 / 6.0 | yes | no_forecast | - | 0 | - | - | - | 0 / 0 / 0 | 4000 |
| S064 | 11 Jan 2017 | 11.0 / 4.0 | yes | late | - | 1 | 4 | 2 | 2 | 0 / 0 / 0 | 4000 |
| S065 | 20 Jan 2017 | 39.6 / 27.5 | yes | strong | - | 2 | 5 | 5 | 3 | 1 / 1 / 1 | 3000 |
| S068 | 5 Mar 2017 | 8.7 / 7.5 | no | strong | 2 | 2 | 3 | 3 | 3 | 1 / 1 / 1 | 3000 |
| S071 | 23 Feb 2018 | 0.0 / 8.5 | no | wet_spell | - | - | - | - | - | 0 / 0 / 0 | - |
| S072 | 27 Feb 2018 | 20.9 / 38.5 | yes | strong | -2 | -2 | 2 | 2 | 1 | 1 / 1 / 1 | 7000 |
| S073 | 15 Mar 2018 | 9.0 / 4.5 | yes | 6 in 10 | 2 | 2 | 3 | 3 | - | 1 / 1 / 0 | 4000 |
| S075 | 1 Dec 2018 | 6.0 / 7.5 | yes | rain | 3 | 3 | 3 | 3 | - | 0 / 0 / 0 | 5000 |
| S077 | 3 Feb 2019 | 25.5 / 19.0 | yes | rain | 2 | 2 | 2 | 1 | 1 | 0 / 0 / 0 | 4000 |
| S078 | 9 Feb 2019 | 22.5 / 16.0 | yes | late | 1 | 1 | 2 | 1 | 0 | 1 / 0 / 0 | 3000 |
| S079 | 15 Feb 2019 | 20.0 / 25.5 | yes | late | 2 | 2 | 2 | 1 | - | 0 / 0 / 0 | 4500 |
| S082 | 27 Nov 2019 | 26.0 / 16.0 | yes | 6 in 10 | 3 | 3 | 4 | 3 | 1 | 1 / 1 / 0 | 1500 |
| S083 | 17 Jan 2020 | 4.5 / 8.5 | yes | strong | 3 | 3 | 6 | 5 | 4 | 2 / 2 / 1 | 4000 |
| S085 | 25 Mar 2020 | 0.1 / 6.0 | no | weak | - | - | - | - | - | 0 / 0 / 0 | - |
| S086 | 6 Apr 2020 | 0.0 / 9.0 | yes | wet_spell | 2 | 2 | - | - | - | 0 / 0 / 0 | 4500 |
| S088 | 25 Jan 2021 | 1.0 / 27.0 | yes | 6 in 10 | 1 | 1 | 3 | 3 | - | 1 / 1 / 0 | 2000 |
| S090 | 10 Mar 2021 | 8.0 / 7.0 | yes | weak | 1 | 1 | 1 | - | - | 0 / 0 / 0 | 3000 |
| S091 | 15 Mar 2021 | 4.0 / 6.0 | yes | weak | 1 | 1 | - | - | - | 0 / 0 / 0 | 4000 |
| S092 | 14 Dec 2021 | 13.7 / 12.5 | yes | strong | - | - | 6 | 6 | 3 | 1 / 1 / 1 | - |
| S093 | 25 Dec 2021 | 29.1 / 21.5 | no | late | -1 | -1 | 4 | 2 | - | 1 / 0 / 0 | 1500 |
| S095 | 5 Mar 2022 | 1.5 / 5.0 | no | weak | - | - | - | - | - | 0 / 0 / 0 | - |
| S097 | 9 Nov 2022 | 0.0 / 5.0 | yes | rain | - | 2 | 6 | 5 | 2 | 1 / 0 / 0 | 4000 |
| S099 | 11 Dec 2022 | 0.0 / 15.0 | yes | 6 in 10 | 2 | 2 | 4 | 4 | 3 | 1 / 1 / 0 | 3000 |
| S103 | 15 Jan 2023 | 14.5 / 18.0 | yes | rain | - | - | 0 | 0 | 0 | 0 / 0 / 0 | - |
| S106 | 22 Feb 2023 | 47.0 / 51.0 | yes | 6 in 10 | 1 | 1 | 2 | 2 | - | 1 / 1 / 0 | 1000 |
| S107 | 5 Mar 2023 | 0.0 / 16.0 | yes | 6 in 10 | - | 1 | 2 | 2 | 1 | 1 / 1 / 0 | 1000 |
| S111 | 3 Jan 2024 | 0.0 / 6.0 | no | weak | - | -1 | - | - | - | 0 / 0 / 0 | 4000 |
| S112 | 7 Jan 2024 | 0.0 / 6.0 | yes | weak | 2 | 2 | 6 | - | - | 0 / 0 / 0 | 4000 |
| S114 | 8 Feb 2024 | 5.0 / 6.0 | yes | wet_spell | - | - | - | - | - | 0 / 0 / 0 | - |
| S116 | 3 Mar 2024 | 7.0 / 9.0 | yes | strong | 4 | 4 | 7 | 7 | 5 | 1 / 1 / 1 | 2500 |
| S119 | 6 Apr 2024 | 0.0 / 7.0 | no | wet_spell | - | - | - | - | - | 0 / 0 / 0 | - |
| S123 | 13 Mar 2025 | 14.4 / 17.3 | yes | strong | 2 | 2 | 7 | 6 | 2 | 2 / 2 / 1 | 3000 |
| S127 | 17 Feb 2026 | 35.0 / 21.5 | yes | strong | 2 | 2 | 5 | 5 | 3 | 1 / 1 / 1 | 2000 |

- 33 storms: watch for 20; count at 6 in 10 at some point for 22, at 9 in 10 for 16.
- **Out on the last workable morning or earlier: watch 13, watch or warning 15, count at 5 in 10: 22, at 6 in 10: 18, at 9 in 10: 10.** A morning earlier still: watch 4, 6 in 10: 13, 9 in 10: 7.
- **Both a watch and a 6-in-10 morning (16 storms): watch later on 11, same morning on 3, earlier on 2** (3-6 Feb 2019 and 15-18 Feb 2019, by one morning each). A watch but never 6 in 10: 4 storms (6 Apr 2020, 10 and 15 Mar 2021, 7 Jan 2024: 6 to 9 in at Hetch Hetchy or the valley). 6 in 10 but no watch: 6.
- **The 19 storms the lower bar did not fly: watch out on the last workable morning for 5** (1 Dec 2018 at 7,000 ft; 3 Feb 2019 at 4,000 ft; 15 Feb 2019 at 5,000 ft; 6 Apr 2020; 7 Jan 2024), a morning earlier for 1. The count had reached 6 in 10 by then for 4 and 5 in 10 for 8.
- So the watch is, on this record, a slower version of what the count already shows. It does not see the storms the ensembles agree on late any earlier: NWS issues it from the same guidance at about the same time.

## 4. Confirmation of the watcher's own calls

Every morning of 2017-2026 on which the stored travel test worked and the count was 5 in 10 or more: 23 mornings. 19 are the decision mornings of the 5-in-10 rule's trips (they include 7 strong-call mornings and 14 lower-bar ones); the other four are 10 Mar 2025 (the strong call, a day after the lower-bar call of 9 Mar), 14 Jan 2020 (already on site) and 19 and 21 Dec 2025 (not graded: station reports missing). "Watch at 4 AM Pacific" = a watch (or a warning already sent for a hazard not yet started) in effect for the valley's zone. The discussion is the newest AFDHNX sent before 4 AM Pacific (it was 0 to 15 h old; on 6 of the 23 mornings it was the previous afternoon's):

| Decision morning | Count | Trip | Valley-zone watch at 4 AM Pacific | Lowest height in its text ft | Park zone CAZ323 (2022 on) | Discussion: lowest snow level named ft | Discussion: heavy-snow words | Outcome on paper | Prize with the park open | Camera shot mornings / days seen |
|---|---|---|---|---|---|---|---|---|---|---|
| 16 Jan 2017 | 19 of 21 | A0 trip | none | - |  | - | no | prize | yes | 3 of 8 |
| 2 Mar 2017 | 21 of 21 | A0 trip | watch, sent 1.9 h before | - |  | 3000 | no | prize | yes | 0 of 4 |
| 26 Feb 2018 | 21 of 21 | A0 trip | none | - |  | - | no | prize | yes | 1 of 5 |
| 11 Mar 2018 | 13 of 21 | B trip | none | - |  | 7000 | no | prize | yes | 1 of 6 |
| 20 Mar 2018 | 12 of 21 | 5-in-10 trip | early warning, sent 0.8 h before | 8000 |  | - | no | part | no | 0 of 0 |
| 6 Feb 2019 | 12 of 21 | 5-in-10 trip | none | - |  | 2000 | no | prize | yes | 2 of 5 |
| 24 Nov 2019 | 17 of 21 | B trip | watch, sent 27 h before | 1500 |  | 3000 | no | snow no view | no | 2 of 7 |
| 13 Jan 2020 | 19 of 21 | A0 trip | watch, sent 24 h before | - |  | 4000 | no | prize | yes | 1 of 3 |
| 14 Jan 2020 | 15 of 21 | on site / merged into the trip before | watch, sent 48 h before | - |  | 4000 | no | not graded |  |  |
| 22 Jan 2021 | 19 of 31 | B trip | none | - |  | 4000 | no | prize | no | 2 of 8 |
| 10 Dec 2021 | 30 of 31 | A0 trip | none | - | out 24 min, 5000 ft | 5000 | yes | prize | yes | 2 of 5 |
| 20 Dec 2021 | 16 of 31 | 5-in-10 trip | none | - | out 15 h, no height | 3000 | no | prize | yes | 0 of 1 |
| 4 Nov 2022 | 17 of 31 | 5-in-10 trip | none | - | out 16 h, 8000 ft | 3000 | yes | prize | yes | 1 of 2 |
| 6 Dec 2022 | 21 of 31 | B trip | none | - | none | - | no | prize | yes | 2 of 6 |
| 19 Feb 2023 | 23 of 31 | B trip | none | - | none | 1000 | no | snow no view | no | 3 of 9 |
| 2 Mar 2023 | 19 of 31 | B trip | none | - | none | 2500 | yes | prize | no | 1 of 4 |
| 26 Mar 2023 | 20 of 31 | B trip | watch, sent 40 h before | 3000 | out 40 h, 3000 ft | - | yes | part | no | 0 of 4 |
| 27 Feb 2024 | 28 of 31 | A0 trip | watch, sent 14 h before | 2500 | out 15 h, 4000 ft | 2500 | yes | prize | yes | 1 of 5 |
| 9 Mar 2025 | 26 of 31 | B trip | none | - | none | 2800 | yes | prize | yes | 1 of 5 |
| 10 Mar 2025 | 29 of 31 | A0 trip | watch, sent 15 h before | 4000 | out 15 h, 4000 ft | 3000 | yes | prize | yes | 1 of 4 |
| 19 Dec 2025 | 17 of 31 | not graded (station reports missing) | none | - | none | 7000 | yes | not graded |  |  |
| 21 Dec 2025 | 16 of 31 | not graded (station reports missing) | none | - | none | 6000 | yes | not graded |  |  |
| 13 Feb 2026 | 29 of 31 | A0 trip | none | - | none | - | no | prize | no | 2 of 6 |

Does it separate the calls that paid?

| Trips | NWS statement on the decision morning | Yes: trips: strict prize / park open / camera shot | No: trips: strict prize / park open / camera shot |
|---|---|---|---|
| the 8 strong-call trips (A0) | a watch out (hazard not started) | 4: 4 / 4 / 3 | 4: 4 / 3 / 4 |
| the 8 strong-call trips (A0) | a watch / early warning for the valley OR the park zone | 5: 5 / 5 / 4 | 3: 3 / 2 / 3 |
| the 8 strong-call trips (A0) | watch / warning text names a height <= 4,500 ft | 2: 2 / 2 / 2 | 6: 6 / 5 / 5 |
| the 8 strong-call trips (A0) | discussion names a snow level <= 4,500 ft | 4: 4 / 4 / 3 | 4: 4 / 3 / 4 |
| the 8 strong-call trips (A0) | discussion uses heavy-snow / winter-storm words | 3: 3 / 3 / 3 | 5: 5 / 4 / 4 |
| the 8 strong-call trips (A0) | discussion names Yosemite Valley / valley floor with snow | 0: 0 / 0 / 0 | 8: 8 / 7 / 7 |
| the 15 lower-bar trips (B) | a watch out (hazard not started) | 5: 3 / 3 / 3 | 10: 9 / 6 / 10 |
| the 15 lower-bar trips (B) | a watch / early warning for the valley OR the park zone | 6: 4 / 4 / 4 | 9: 8 / 5 / 9 |
| the 15 lower-bar trips (B) | watch / warning text names a height <= 4,500 ft | 3: 1 / 1 / 2 | 12: 11 / 8 / 11 |
| the 15 lower-bar trips (B) | discussion names a snow level <= 4,500 ft | 8: 6 / 4 / 7 | 7: 6 / 5 / 6 |
| the 15 lower-bar trips (B) | discussion uses heavy-snow / winter-storm words | 5: 4 / 3 / 4 | 10: 8 / 6 / 9 |
| the 15 lower-bar trips (B) | discussion names Yosemite Valley / valley floor with snow | 0: 0 / 0 / 0 | 15: 12 / 9 / 13 |
| B trips that are not strong calls (6 to 8 in 10) | a watch out (hazard not started) | 2: 0 / 0 / 1 | 6: 5 / 3 / 6 |
| B trips that are not strong calls (6 to 8 in 10) | a watch / early warning for the valley OR the park zone | 2: 0 / 0 / 1 | 6: 5 / 3 / 6 |
| B trips that are not strong calls (6 to 8 in 10) | watch / warning text names a height <= 4,500 ft | 2: 0 / 0 / 1 | 6: 5 / 3 / 6 |
| B trips that are not strong calls (6 to 8 in 10) | discussion names a snow level <= 4,500 ft | 5: 3 / 1 / 5 | 3: 2 / 2 / 2 |
| B trips that are not strong calls (6 to 8 in 10) | discussion uses heavy-snow / winter-storm words | 3: 2 / 1 / 2 | 5: 3 / 2 / 5 |
| B trips that are not strong calls (6 to 8 in 10) | discussion names Yosemite Valley / valley floor with snow | 0: 0 / 0 / 0 | 8: 5 / 3 / 7 |
| 5-in-10 trips (E5), all | a watch out (hazard not started) | 5: 3 / 3 / 3 | 14: 12 / 9 / 12 |
| 5-in-10 trips (E5), all | a watch / early warning for the valley OR the park zone | 9: 6 / 6 / 5 | 10: 9 / 6 / 10 |
| 5-in-10 trips (E5), all | watch / warning text names a height <= 4,500 ft | 3: 1 / 1 / 2 | 16: 14 / 11 / 13 |
| 5-in-10 trips (E5), all | discussion names a snow level <= 4,500 ft | 11: 9 / 7 / 9 | 8: 6 / 5 / 6 |
| 5-in-10 trips (E5), all | discussion uses heavy-snow / winter-storm words | 6: 5 / 4 / 5 | 13: 10 / 8 / 10 |
| 5-in-10 trips (E5), all | discussion names Yosemite Valley / valley floor with snow | 1: 1 / 1 / 1 | 18: 14 / 11 / 14 |
| 5-in-10 trips below 9 in 10 | a watch out (hazard not started) | 2: 0 / 0 / 1 | 10: 8 / 6 / 8 |
| 5-in-10 trips below 9 in 10 | a watch / early warning for the valley OR the park zone | 5: 2 / 2 / 2 | 7: 6 / 4 / 7 |
| 5-in-10 trips below 9 in 10 | watch / warning text names a height <= 4,500 ft | 2: 0 / 0 / 1 | 10: 8 / 6 / 8 |
| 5-in-10 trips below 9 in 10 | discussion names a snow level <= 4,500 ft | 8: 6 / 4 / 7 | 4: 2 / 2 / 2 |
| 5-in-10 trips below 9 in 10 | discussion uses heavy-snow / winter-storm words | 4: 3 / 2 / 3 | 8: 5 / 4 / 6 |
| 5-in-10 trips below 9 in 10 | discussion names Yosemite Valley / valley floor with snow | 1: 1 / 1 / 1 | 11: 7 / 5 / 8 |

- **Strong calls (8, all strict prizes): a watch was out on 4** (2 Mar 2017, 13 Jan 2020, 27 Feb 2024, 10 Mar 2025), not on 4 (16 Jan 2017, 26 Feb 2018, 10 Dec 2021, 13 Feb 2026). On 13 Feb 2026 the watch went out 7.8 hours after the decision time; on 26 Feb 2018, 33 hours after.
- **Lower-bar trips below 9 in 10 (8): the 2 with a watch out were the 2 that were not strict prizes for other reasons too** (24 Nov 2019 snow, no view: the camera has 2 yes mornings; 26 Mar 2023 part: no yes morning). The 6 without a watch: 5 strict prizes. **A watch did not mark the lower-bar calls that paid.** Two cases: no conclusion beyond "no sign of help".
- **The discussion's lowest snow level** was at or under 4,500 ft on 11 of the 19 five-in-10 trips (9 prizes) and not on 8 (6 prizes): no separation. It never named Yosemite Valley on a strong-call morning. On 4 Nov 2022 (17 of 31) it did: "snow levels dropping ... to as low as 3000 feet by mid morning Wednesday, which could bring a couple of inches of snow across Yosemite Valley" (a prize).
- **One contradiction worth keeping.** On 19 and 21 Dec 2025 the count stood at 17 and 16 of 31 with the timing working; the discussions said "snow levels will be above 8,000 feet until at least Monday and lower to about 7,000 feet for Tuesday onward" and "gradually lower to 6,000 feet by the evening of Christmas Day". The trip is ungraded (station reports missing 26-27 Dec); the valley station reported no new snow on the days it did report (20-25 and 28-30 Dec). One case; it is the kind of line a human would want beside a 5-in-10 call.
- The sentences themselves are in `afd_extracts_calls.md`.

## 5. Second trigger for the missed storms

The 16 storms of 5 in+ that no lower-bar stay covered (winters 2017-2026, forecast in the test, April left out). For each of the three mornings up to the last workable one: the count for that storm and the watcher's level, the NWS state at 4 AM Pacific with the lowest height in its text, and the lowest snow level in the newest discussion:

| Storm | First snow report | Valley / Hetch Hetchy in | Shot | Why the rules did not fly | Watch lead h | 4 mornings before the snow: count; NWS; discussion snow level | 3 mornings before | 2 mornings before (last workable) | Variants whose stay covers it |
|---|---|---|---|---|---|---|---|---|---|
| S064 | 11 Jan 2017 | 11.0 / 4.0 | yes | late | none | 12 of 21 HEADS-UP; no watch; discussion 6000 | 9 of 21 low; no watch; discussion 6000 | 21 of 21 LATE; no watch; discussion 5500 | none |
| S071 | 23 Feb 2018 | 0.0 / 8.5 | no | wet_spell | none | 4 of 21 low; no watch; discussion no level | 1 of 21 low; no watch; discussion no level | 3 of 21 low; no watch; discussion 2000 | none |
| S075 | 1 Dec 2018 | 6.0 / 7.5 | yes | rain | 86 | 10 of 21 low; no watch; discussion 5500 | 13 of 21 LATE; watch 7000 ft; discussion 6000 | 15 of 21 LATE; early warning 7000 ft; discussion no level | E3, T6w, T5w, WA, WAa |
| S077 | 3 Feb 2019 | 25.5 / 19.0 | yes | rain | 51 | 5 of 21 low; no watch; discussion no level | 10 of 21 low; no watch; discussion 5000 | 12 of 21 HEADS-UP; watch 4000 ft; discussion no level | E5, E3, SB5d, C5d, S5d, T5wl12, T5p12, WAl12, WAp12 |
| S078 | 9 Feb 2019 | 22.5 / 16.0 | yes | late | 24 | 1 of 21 low; no watch; discussion 4000 | 9 of 21 low; no watch; discussion 2000 | 12 of 21 HEADS-UP; no watch; discussion 2000 | E5, E3, SB5d, C5d, S5d, T5wl12, T5p12, WAl12, WAp12 |
| S079 | 15 Feb 2019 | 20.0 / 25.5 | yes | late | 63 | 7 of 21 low; no watch; discussion no level | 6 of 21 low; no watch; discussion 5500 | 11 of 21 HEADS-UP; watch 5000 ft; discussion 5000 | E3 |
| S085 | 25 Mar 2020 | 0.1 / 6.0 | no | weak | none | 4 of 21 low; no watch; discussion 6000 | 1 of 21 low; no watch; discussion no level | 1 of 21 low; no watch; discussion 3000 | none |
| S090 | 10 Mar 2021 | 8.0 / 7.0 | yes | weak | 25 | 4 of 31 low; no watch; discussion no level | 2 of 31 low; no watch; discussion no level | 11 of 31 low; no watch; discussion 2500 | E3, T5wl12, T5p12, WAl12, WAp12 |
| S091 | 15 Mar 2021 | 4.0 / 6.0 | yes | weak | 23 | 5 of 31 low; no watch; discussion 2500 | 1 of 31 low; no watch; discussion no level | 4 of 31 low; no watch; discussion 2500 | E3, T5wl12, T5p12, WA, WAl, WAl4, WAlA, WAl12, WAp, WAp12, WAa |
| S093 | 25 Dec 2021 | 29.1 / 21.5 | no | late | -7 | 16 of 31 HEADS-UP; no watch; park zone product, no height; discussion 3000 | 13 of 31 low; no watch; park zone product, no height; discussion 3500 | 19 of 31 LATE; no watch; park zone product, no height; discussion 3000 | E5, E3, C5pA, SB5d, C5d, S5d, T5wl12, T5p12, WAl12, WAp12 |
| S095 | 5 Mar 2022 | 1.5 / 5.0 | no | weak | none | 1 of 31 low; no watch; discussion 6000 | 6 of 31 low; no watch; discussion no level | 3 of 31 low; no watch; discussion 4000 | none |
| S097 | 9 Nov 2022 | 0.0 / 5.0 | yes | rain | none | 17 of 31 HEADS-UP; no watch; park zone 8000 ft; discussion 3000 | 21 of 31 LATE; no watch; park zone 8000 ft; discussion 3000 | 29 of 31 LATE; early warning 4000 ft; park zone 4000 ft; discussion 4000 | E5, E3, C5pA, SB5d, C5d, S5d |
| S103 | 15 Jan 2023 | 14.5 / 18.0 | yes | rain | none | 15 of 31 low; no watch; discussion 4000 | 12 of 31 low; no watch; discussion no level | 13 of 31 low; no watch; park zone 4000 ft; discussion no level | E3, T3p, WAp, WAp12 |
| S111 | 3 Jan 2024 | 0.0 / 6.0 | no | weak | none | 0 of 31 low; no watch; discussion 6000 | 0 of 31 low; no watch; discussion no level | 0 of 31 low; no watch; discussion 4500 | none |
| S112 | 7 Jan 2024 | 0.0 / 6.0 | yes | weak | 51 | 6 of 31 low; no watch; discussion 3000 | 4 of 31 low; no watch; discussion 4000 | 8 of 31 low; watch 4000 ft; park zone 4000 ft; discussion 2500 | T3p, T3wl, WA, WAl, WAl4, WAlA, WAl12, WAp, WAp12, WAa |
| S114 | 8 Feb 2024 | 5.0 / 6.0 | yes | wet_spell | none | 4 of 31 low; no watch; park zone 5000 ft; discussion no level | 1 of 31 low; no watch; discussion no level | 2 of 31 low; no watch; discussion no level | none |

What the discussions said 4, 3 and 2 mornings before the named storms (`afd_extracts_missed.md` has every sentence):
- **3-6 Feb 2019 (25.5 in).** 30 Jan: "Snow levels look to be around 7000-8000 feet with the front ... will drop to around 5000 feet behind the front on Saturday". 31 Jan (the last workable morning): "confidence is high in the chances of measurable precipitation, but low on this storm able to produce significant rain/snow amounts". The watch that morning (sent 3 hours earlier) named 4,000 ft; the count was 12 of 21 with tomorrow forecast wet.
- **9-11 Feb 2019 (22.5 in).** The discussions of 4 to 6 Feb talk about the storm then under way (snow level 2,000 to 4,000 ft); the watch for the next one went out on 7 Feb at 3:47 AM Pacific, the morning before the snow. The count was 12 of 21 on 6 Feb with the timing working: the 5-in-10 rule flies it, the watch does not.
- **15-18 Feb 2019 (20 in).** 11 Feb: "a much warmer airmass which will push snow levels above 8000 feet ... lowers the snow level to 5500 to 6000 feet". 12 Feb: "colder air ... will bring down snow levels to around 5000 feet"; the watch of that morning starts its hazard the next day at 4 AM. Neither NWS nor the count called valley-floor snow in time.
- **25-30 Dec 2021 (29.1 in).** 20 Dec: "Snow levels ... around 7000 feet through Wednesday, but will lower to around 5000 feet on Thursday and possibly 3000 feet on Friday". 21-22 Dec: 3,000 to 4,000 ft by Friday and Saturday. A park-zone watch was out from 20 Dec; the valley zone got its watch on 24 Dec, after the first snow day's 4 AM. The count was 16 of 31 on 20 Dec with the timing working (the 5-in-10 rule flies it).
- **15-19 Jan 2023 (14.5 in).** 10 Jan: "the snow level is progged to plunge to around 4000 feet over Yosemite Park" (for the front of the 10th). 11 and 12 Jan: no snow level named. No valley-zone product at all; the park zone had a watch on 12 Jan naming 4,000 ft. The count never passed 15 of 31.
- **11-13 Jan 2017 (11 in).** No watch (the warning was issued directly on 9 Jan); discussions of 6 to 8 Jan named 5,500 to 6,000 ft. **1-2 Dec 2018 (6 in).** Watch out three mornings before, at 7,000 ft; discussions 5,500 to 6,000 ft. **10-11 and 15 Mar 2021 (8 and 4 in).** Watch out one morning before each; the discussion named 2,500 ft two mornings before.

The simulation (big forecasts, Jan 2017 - Mar 2026, the project's travel logic, every variant; "camera: shot / none / cannot say" = trips with a camera-yes morning / without one / with under half of the stay days seen):

| Variant | Trips | Strict prize | Park open | Camera: shot / none / cannot say | Nothing | In first | Days on site | Trips on storms A0 did not fly | on storms B did not fly | A0 storms lost | Missed storms of 5 in+ covered (with a shot morning inside) | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0  9 in 10 (stored strong rule) | 8 | 8 | 7 | 7 / 1 / 0 | 0 | 8 | 40 | 0 | 0 | 0 | 0 (0) | under 10 trips |
| B   6 in 10 (stored lower bar) | 15 | 12 | 9 | 13 / 2 / 0 | 0 | 15 | 88 | 7 | 0 | 0 | 0 (0) |  |
| E5  5 in 10 alone | 19 | 15 | 12 | 15 / 2 / 2 | 0 | 19 | 113 | 11 | 4 | 0 | 4 (2) S077, S078, S093, S097 |  |
| E3  3 in 10 alone | 30 | 20 | 17 | 21 / 2 / 7 | 4 | 30 | 194 | 22 | 14 | 0 | 9 (7) S075, S077, S078, S079, S090, S091, S093, S097, S103 |  |
| C5a  5 in 10 + watch | 6 | 4 | 4 | 4 / 2 / 0 | 0 | 6 | 30 | 2 | 0 | 4 | 0 (0) | under 10 trips |
| C5al 5 in 10 + watch + text <= 4,500 ft  (the brief's rule) | 4 | 2 | 2 | 3 / 1 / 0 | 0 | 4 | 23 | 2 | 0 | 6 | 0 (0) | under 10 trips |
| C5w  5 in 10 + watch or early warning | 7 | 4 | 4 | 4 / 2 / 1 | 0 | 7 | 38 | 3 | 1 | 4 | 0 (0) | under 10 trips |
| C5wl 5 in 10 + watch or early warning + text <= 4,500 ft | 4 | 2 | 2 | 3 / 1 / 0 | 0 | 4 | 23 | 2 | 0 | 6 | 0 (0) | under 10 trips |
| C6w  6 in 10 + watch or early warning | 6 | 4 | 4 | 4 / 2 / 0 | 0 | 6 | 30 | 2 | 0 | 4 | 0 (0) | under 10 trips |
| C6wl 6 in 10 + watch or early warning + text <= 4,500 ft | 4 | 2 | 2 | 3 / 1 / 0 | 0 | 4 | 23 | 2 | 0 | 6 | 0 (0) | under 10 trips |
| S6w  9 in 10, or 6 in 10 + watch or early warning | 10 | 8 | 7 | 8 / 2 / 0 | 0 | 10 | 54 | 2 | 0 | 0 | 0 (0) |  |
| S6wl 9 in 10, or 6 in 10 + watch or early warning + text <= 4,500 ft | 10 | 8 | 7 | 8 / 2 / 0 | 0 | 10 | 54 | 2 | 0 | 0 | 0 (0) |  |
| S5w  9 in 10, or 5 in 10 + watch or early warning | 11 | 8 | 7 | 8 / 2 / 1 | 0 | 11 | 62 | 3 | 1 | 0 | 0 (0) |  |
| S5wl 9 in 10, or 5 in 10 + watch or early warning + text <= 4,500 ft | 10 | 8 | 7 | 8 / 2 / 0 | 0 | 10 | 54 | 2 | 0 | 0 | 0 (0) |  |
| C3wl 3 in 10 + watch or early warning + text <= 4,500 ft (exploratory) | 5 | 2 | 2 | 3 / 1 / 1 | 1 | 5 | 30 | 3 | 1 | 6 | 0 (0) | under 10 trips |
| C5wA 5 in 10 + watch or early warning + (text <= 4,500 ft or discussion snow level <= 4,500 ft) | 6 | 4 | 4 | 4 / 2 / 0 | 0 | 6 | 30 | 2 | 0 | 4 | 0 (0) | under 10 trips |
| C5pA 5 in 10 + watch / early warning for the valley OR the park zone + (text or discussion <= 4,500 ft) | 8 | 6 | 6 | 5 / 2 / 1 | 0 | 8 | 42 | 4 | 2 | 4 | 2 (1) S093, S097 | under 10 trips |
| C5p  5 in 10 + watch / early warning for the valley OR the park zone + text <= 4,500 ft | 4 | 2 | 2 | 3 / 1 / 0 | 0 | 4 | 23 | 2 | 0 | 6 | 0 (0) | under 10 trips |
| C6p  6 in 10 + watch / early warning for the valley OR the park zone + text <= 4,500 ft | 4 | 2 | 2 | 3 / 1 / 0 | 0 | 4 | 23 | 2 | 0 | 6 | 0 (0) | under 10 trips |
| S5p  9 in 10, or 5 in 10 + watch / early warning (valley or park zone) + text <= 4,500 ft | 10 | 8 | 7 | 8 / 2 / 0 | 0 | 10 | 54 | 2 | 0 | 0 | 0 (0) |  |
| SB5p 6 in 10, or 5 in 10 + watch / early warning (valley or park zone) + text <= 4,500 ft | 15 | 12 | 9 | 13 / 2 / 0 | 0 | 15 | 88 | 7 | 0 | 0 | 0 (0) |  |
| SB3p 6 in 10, or 3 in 10 + watch / early warning (valley or park zone) + text <= 4,500 ft (exploratory) | 16 | 12 | 9 | 13 / 2 / 1 | 1 | 16 | 95 | 8 | 1 | 0 | 0 (0) |  |
| SB5d 6 in 10, or 5 in 10 + discussion snow level <= 4,500 ft | 18 | 15 | 12 | 15 / 2 / 1 | 0 | 18 | 105 | 10 | 3 | 0 | 4 (2) S077, S078, S093, S097 |  |
| C5d  5 in 10 + discussion names a snow level <= 4,500 ft (no watch needed) | 11 | 9 | 7 | 9 / 1 / 1 | 0 | 11 | 62 | 7 | 3 | 4 | 4 (2) S077, S078, S093, S097 |  |
| S5d  9 in 10, or 5 in 10 + discussion snow level <= 4,500 ft | 15 | 13 | 10 | 13 / 1 / 1 | 0 | 15 | 86 | 7 | 3 | 0 | 4 (2) S077, S078, S093, S097 |  |
| T6w  6 in 10 + watch or early warning, NWS timing (hazard starts after 6 PM tomorrow) | 9 | 7 | 6 | 7 / 2 / 0 | 0 | 8 | 42 | 4 | 1 | 3 | 1 (1) S075 | under 10 trips |
| T5w  5 in 10 + watch or early warning, NWS timing | 9 | 7 | 6 | 7 / 2 / 0 | 0 | 8 | 42 | 4 | 1 | 3 | 1 (1) S075 | under 10 trips |
| T5wl 5 in 10 + watch or early warning + text <= 4,500 ft, NWS timing | 6 | 4 | 3 | 5 / 1 / 0 | 0 | 6 | 31 | 3 | 0 | 5 | 0 (0) | under 10 trips |
| T5wl12 as T5wl, hazard starts after NOON tomorrow | 11 | 8 | 7 | 9 / 1 / 1 | 0 | 7 | 59 | 8 | 4 | 5 | 5 (4) S077, S078, S090, S091, S093 |  |
| T5wA 5 in 10 + watch or early warning + (text or discussion <= 4,500 ft), NWS timing | 8 | 6 | 5 | 6 / 2 / 0 | 0 | 7 | 37 | 3 | 0 | 3 | 0 (0) | under 10 trips |
| T5p  5 in 10 + watch / early warning (valley or park zone) + text <= 4,500 ft, NWS timing | 6 | 4 | 3 | 5 / 1 / 0 | 0 | 6 | 32 | 3 | 0 | 5 | 0 (0) | under 10 trips |
| T5p12 as T5p, hazard starts after NOON tomorrow | 11 | 8 | 7 | 9 / 1 / 1 | 0 | 7 | 60 | 8 | 4 | 5 | 5 (4) S077, S078, S090, S091, S093 |  |
| T3p  3 in 10 + watch / early warning (valley or park zone) + text <= 4,500 ft, NWS timing (exploratory) | 9 | 6 | 5 | 7 / 1 / 1 | 1 | 9 | 51 | 6 | 3 | 5 | 2 (2) S103, S112 | under 10 trips |
| T3wl 3 in 10 + watch or early warning + text <= 4,500 ft, NWS timing (exploratory) | 8 | 5 | 4 | 6 / 1 / 1 | 1 | 8 | 46 | 5 | 2 | 5 | 1 (1) S112 | under 10 trips |
| WA   watch (or early warning) alone, NWS timing | 21 | 9 | 8 | 9 / 2 / 10 | 10 | 19 | 115 | 16 | 12 | 3 | 3 (3) S075, S091, S112 |  |
| WAl  watch alone + text <= 4,500 ft | 11 | 6 | 5 | 7 / 1 / 3 | 3 | 10 | 59 | 8 | 5 | 5 | 2 (2) S091, S112 |  |
| WAl4 watch alone + text <= 4,000 ft | 9 | 6 | 5 | 7 / 1 / 1 | 1 | 8 | 46 | 6 | 3 | 5 | 2 (2) S091, S112 | under 10 trips |
| WAlA watch alone + (text or discussion <= 4,500 ft) | 13 | 8 | 7 | 8 / 2 / 3 | 3 | 11 | 65 | 8 | 5 | 3 | 2 (2) S091, S112 |  |
| WAl12 watch alone + text <= 4,500 ft, hazard starts after NOON tomorrow | 16 | 9 | 8 | 11 / 1 / 4 | 3 | 11 | 86 | 13 | 9 | 5 | 6 (5) S077, S078, S090, S091, S093, S112 |  |
| WAp  watch alone (valley or park zone) + text <= 4,500 ft | 13 | 7 | 6 | 8 / 1 / 4 | 3 | 11 | 73 | 10 | 7 | 5 | 3 (3) S091, S103, S112 |  |
| WAp12 watch alone (valley or park zone) + text <= 4,500 ft, hazard starts after NOON tomorrow | 18 | 10 | 9 | 12 / 1 / 5 | 3 | 12 | 99 | 15 | 11 | 5 | 7 (6) S077, S078, S090, S091, S093, S103, S112 |  |
| WAa  Winter Storm Watch only (no early warning) alone | 20 | 8 | 7 | 8 / 2 / 10 | 10 | 18 | 111 | 16 | 12 | 4 | 3 (3) S075, S091, S112 |  |
| U5wl 5 in 10 + watch or early warning + text <= 4,500 ft, either timing | 6 | 4 | 3 | 5 / 1 / 0 | 0 | 6 | 32 | 3 | 0 | 5 | 0 (0) | under 10 trips |
| U9B  9 in 10 with the stored timing, or 5 in 10 + watch (<= 4,500 ft) with either timing | 11 | 9 | 8 | 9 / 2 / 0 | 0 | 11 | 58 | 3 | 0 | 0 | 0 (0) |  |
| U9   9 in 10, stored timing OR a floor-level watch / early warning whose hazard starts after 6 PM tomorrow | 9 | 9 | 8 | 8 / 1 / 0 | 0 | 9 | 44 | 1 | 0 | 0 | 0 (0) | under 10 trips |
| U9a  9 in 10, stored timing OR any watch / early warning whose hazard starts after 6 PM tomorrow | 9 | 9 | 8 | 8 / 1 / 0 | 0 | 9 | 44 | 1 | 0 | 0 | 0 (0) | under 10 trips |
| U9x  as U9, but NOT asking that no earlier floor-level hazard is in effect (first version of the NWS travel test) | 10 | 10 | 9 | 9 / 1 / 0 | 0 | 10 | 48 | 2 | 1 | 0 | 0 (0) |  |
| U6   6 in 10, stored timing OR a floor-level watch / early warning whose hazard starts after 6 PM tomorrow | 15 | 12 | 9 | 13 / 2 / 0 | 0 | 15 | 88 | 7 | 0 | 0 | 0 (0) |  |
| WA   watch (or early warning) alone, winters 2009-2016 (old big zone) | 16 | 7 | - | 8 / 3 / 5 | 4 | 14 | 91 | 16 | 16 | - | 0 (0) |  |
| WAl  watch alone + text <= 4,500 ft, winters 2009-2016 | 6 | 2 | - | 2 / 3 / 1 | 2 | 5 | 36 | 6 | 6 | - | 0 (0) | under 10 trips |
| WAl4 watch alone + text <= 4,000 ft, winters 2009-2016 | 5 | 2 | - | 2 / 3 / 0 | 1 | 4 | 30 | 5 | 5 | - | 0 (0) | under 10 trips |

Names: a = a watch only; w = a watch, or a warning already sent for a hazard not yet started; l = the newest text speaks for the floor (a height at or under 4,500 ft, or a product of the valley's own zone that names no height); p = the valley or the park zone; A / d = the discussion names a snow level at or under 4,500 ft; C = count AND NWS; S = the strong rule OR the lower count with NWS; SB = the lower bar OR; T = the travel test taken from the NWS hazard start (hazard starts after 6 PM tomorrow, `12` = after noon); U = either travel test, the stored one or the NWS hazard start (U9, U9a, U6: the count alone decides and the watch only supplies the second travel test); W = the watch alone, no ensemble. E5 and E3 are the count alone at 5 and 3 in 10, for reference.

Reading of it:
- **The rule in the brief (C5al / C5wl): 4 trips, 2 strict prizes, 2 with the park open, 3 with a camera shot. It keeps 2 of the 8 strong calls.** It cannot stand alone.
- **As an OR on the strong rule (S5w, S5wl, S5p, S6w, S6wl): 10 or 11 trips, 8 strict prizes, 7 with the park open, 8 camera.** Plus 2 or 3 trips, plus 0 strict prizes, plus 1 camera-shot trip. "6 in 10 + watch = strong" (S6w) is exactly that: it would have promoted 24 Nov 2019 and 26 Mar 2023, the two lower-bar trips that were not strict prizes.
- **As an OR on the lower bar (SB5p): identical to the lower bar, 15 trips.** A watch never coincided with a 5-in-10 morning that the lower bar did not already fly, except 20 Mar 2018 (an early warning naming 8,000 ft; a "part").
- **The discussion as the gate (S5d, SB5d, C5d)** keeps more: "9 in 10, or 5 in 10 with a discussion snow level at or under 4,500 ft" = 15 trips, 13 strict prizes, 10 with the park open, 13 camera, against the lower bar's 15 / 12 / 9 / 13. One prize more on the same number of trips, from dropping 4 of the 5-in-10 rule's 19 trips of which 2 were prizes and 2 were not. That is inside the noise of one or two trips and the flag is a regular expression over free text: a lead to keep on paper, not a result.
- **NWS timing (T variants)**: 6 PM reading 6 to 9 trips with 4 to 7 prizes, at most one flight in snow (decided 3 Mar 2017, a day later than the strong call); noon reading 11 trips, 8 strict prizes, 7 with the park open, but in first on 7 of 11. One trip in the noon reading is worth naming: decided 31 Jan 2019 (12 of 21, watch 3 hours old naming 4,000 ft), fly 1 Feb, in before the snow, prize: the 3-6 Feb 2019 storm (25.5 in). One case, in a variant that puts 4 other flights into snow.
- **The count with the NWS start as a second travel test (U9, U9a, U6).** At 9 in 10: 9 trips, 9 strict prizes, 8 with the park open, 8 camera, 9 in first; the height test makes no difference. Added: decided 8 Dec 2022 (30 of 31; stored level LATE; valley-zone watch 16 h old, hazard Fri 10 PM to Mon 4 AM; 15 in at Hetch Hetchy, valley reports missing; prize, park open, 2 camera-yes mornings of 4 seen, in before the snow). At 6 in 10 (U6) it is the lower bar exactly, 15 trips. One added case, already found by the snow-start study: a lead, and the same lead. The first version of this travel test (U9x) also passed 14 Mar 2020 (20 of 21; prize, in first) on a watch for the Monday while a warning for that same evening was in effect; that is not NWS saying "the snow starts after tomorrow evening", so the test now also asks that no floor-level hazard is in effect before then.
- **Watch alone (W variants)**: see the false alarms below.

Every trip these variants add on storms the lower bar did not fly (ensemble variants):

| Variant | Decided | Fly | Stay | Count | Storm (valley / Hetch Hetchy) | Outcome on paper | Prize with the park open | Camera shot mornings / days seen | In before the snow |
|---|---|---|---|---|---|---|---|---|---|
| E5 | 20 Mar 2018 | 21 Mar | 22 Mar to 29 Mar | 0.57 | no storm in the table | part | no | 0 of 0 (cannot say) | yes |
| E5 | 6 Feb 2019 | 7 Feb | 8 Feb to 12 Feb | 0.57 | S077 (26 / 19 in), S078 (22 / 16 in) | prize | yes | 2 of 5 | yes |
| E5 | 20 Dec 2021 | 21 Dec | 22 Dec to 28 Dec | 0.52 | S093 (29 / 22 in) | prize | yes | 0 of 1 (cannot say) | yes |
| E5 | 4 Nov 2022 | 5 Nov | 6 Nov to 10 Nov | 0.55 | S097 (0 / 5 in) | prize | yes | 1 of 2 | yes |
| S5w | 20 Mar 2018 | 21 Mar | 22 Mar to 29 Mar | 0.57 | no storm in the table | part | no | 0 of 0 (cannot say) | yes |
| C5pA | 20 Dec 2021 | 21 Dec | 22 Dec to 28 Dec | 0.52 | S093 (29 / 22 in) | prize | yes | 0 of 1 (cannot say) | yes |
| C5pA | 4 Nov 2022 | 5 Nov | 6 Nov to 10 Nov | 0.55 | S097 (0 / 5 in) | prize | yes | 1 of 2 | yes |
| S5d | 6 Feb 2019 | 7 Feb | 8 Feb to 12 Feb | 0.57 | S077 (26 / 19 in), S078 (22 / 16 in) | prize | yes | 2 of 5 | yes |
| S5d | 20 Dec 2021 | 21 Dec | 22 Dec to 28 Dec | 0.52 | S093 (29 / 22 in) | prize | yes | 0 of 1 (cannot say) | yes |
| S5d | 4 Nov 2022 | 5 Nov | 6 Nov to 10 Nov | 0.55 | S097 (0 / 5 in) | prize | yes | 1 of 2 | yes |
| T6w | 27 Nov 2018 | 28 Nov | 29 Nov to 3 Dec | 0.62 | S075 (6 / 8 in) | prize | yes | 1 of 3 | yes |
| T5wl12 | 31 Jan 2019 | 1 Feb | 2 Feb to 6 Feb | 0.57 | S077 (26 / 19 in) | prize | yes | 1 of 5 | yes |
| T5wl12 | 7 Feb 2019 | 8 Feb | 9 Feb to 12 Feb | 0.86 | S078 (22 / 16 in) | prize | yes | 2 of 4 | no |
| T5wl12 | 8 Mar 2021 | 9 Mar | 10 Mar to 16 Mar | 0.55 | S090 (8 / 7 in), S091 (4 / 6 in) | prize | yes | 2 of 6 | no |
| T5wl12 | 25 Dec 2021 | 26 Dec | 27 Dec to 30 Dec | 0.94 | S093 (29 / 22 in) | prize | yes | 0 of 0 (cannot say) | no |

Watch-alone variants, trips on storms the lower bar did not fly (these are the "watch + trip" false alarms where the outcome is nothing or part):

| Variant | Decided | Fly | Stay | Count | Storm (valley / Hetch Hetchy) | Outcome on paper | Prize with the park open | Camera shot mornings / days seen | In before the snow |
|---|---|---|---|---|---|---|---|---|---|
| WAl | 7 Jan 2018 | 8 Jan | 9 Jan to 14 Jan | - | no storm in the table | nothing | no | 0 of 0 (cannot say) | yes |
| WAl | 3 Jan 2019 | 4 Jan | 5 Jan to 11 Jan | - | no storm in the table | nothing | no | 0 of 0 (cannot say) | yes |
| WAl | 13 Mar 2021 | 14 Mar | 15 Mar to 17 Mar | - | S091 (4 / 6 in) | prize | yes | 1 of 3 | no |
| WAl | 19 Mar 2023 | 20 Mar | 21 Mar to 27 Mar | - | S108 (2 / 0 in) | nothing | no | 0 of 2 (cannot say) | yes |
| WAl | 4 Jan 2024 | 5 Jan | 6 Jan to 9 Jan | - | S112 (0 / 6 in) | prize | yes | 1 of 2 | yes |
| WAl4 | 13 Mar 2021 | 14 Mar | 15 Mar to 17 Mar | - | S091 (4 / 6 in) | prize | yes | 1 of 3 | no |
| WAl4 | 19 Mar 2023 | 20 Mar | 21 Mar to 27 Mar | - | S108 (2 / 0 in) | nothing | no | 0 of 2 (cannot say) | yes |
| WAl4 | 4 Jan 2024 | 5 Jan | 6 Jan to 9 Jan | - | S112 (0 / 6 in) | prize | yes | 1 of 2 | yes |
| WAp | 7 Jan 2018 | 8 Jan | 9 Jan to 14 Jan | - | no storm in the table | nothing | no | 0 of 0 (cannot say) | yes |
| WAp | 3 Jan 2019 | 4 Jan | 5 Jan to 11 Jan | - | no storm in the table | nothing | no | 0 of 0 (cannot say) | yes |
| WAp | 13 Mar 2021 | 14 Mar | 15 Mar to 17 Mar | - | S091 (4 / 6 in) | prize | yes | 1 of 3 | no |
| WAp | 12 Jan 2023 | 13 Jan | 14 Jan to 19 Jan | - | S103 (14 / 18 in) | prize | yes | 4 of 5 | yes |
| WAp | 3 Feb 2023 | 4 Feb | 5 Feb to 10 Feb | - | S105 (2 / 0 in) | part | no | 0 of 0 (cannot say) | no |
| WAp | 19 Mar 2023 | 20 Mar | 21 Mar to 27 Mar | - | S108 (2 / 0 in) | nothing | no | 0 of 2 (cannot say) | yes |
| WAp | 4 Jan 2024 | 5 Jan | 6 Jan to 9 Jan | - | S112 (0 / 6 in) | prize | yes | 1 of 2 | yes |
| WAl12 | 7 Jan 2018 | 8 Jan | 9 Jan to 14 Jan | - | no storm in the table | nothing | no | 0 of 0 (cannot say) | yes |
| WAl12 | 3 Jan 2019 | 4 Jan | 5 Jan to 11 Jan | - | no storm in the table | nothing | no | 0 of 0 (cannot say) | yes |
| WAl12 | 31 Jan 2019 | 1 Feb | 2 Feb to 6 Feb | - | S077 (26 / 19 in) | prize | yes | 1 of 5 | yes |
| WAl12 | 7 Feb 2019 | 8 Feb | 9 Feb to 12 Feb | - | S078 (22 / 16 in) | prize | yes | 2 of 4 | no |
| WAl12 | 8 Mar 2021 | 9 Mar | 10 Mar to 15 Mar | - | S090 (8 / 7 in), S091 (4 / 6 in) | part | no | 2 of 5 | no |
| WAl12 | 13 Mar 2021 | 14 Mar | 15 Mar to 17 Mar | - | S091 (4 / 6 in) | prize | yes | 1 of 3 | no |
| WAl12 | 25 Dec 2021 | 26 Dec | 27 Dec to 30 Dec | - | S093 (29 / 22 in) | prize | yes | 0 of 0 (cannot say) | no |
| WAl12 | 19 Mar 2023 | 20 Mar | 21 Mar to 27 Mar | - | S108 (2 / 0 in) | nothing | no | 0 of 2 (cannot say) | yes |
| WAl12 | 4 Jan 2024 | 5 Jan | 6 Jan to 9 Jan | - | S112 (0 / 6 in) | prize | yes | 1 of 2 | yes |

False alarms of the watch itself (a watch with no storm reaching the valley floor), per winter:

| Winter | Watch episodes | Under 1 in on the valley floor | Under 5 in | No shot storm (camera, 2009 on) |
|---|---|---|---|---|
| 2005-06 | 16 | 8 | 11 |  |
| 2006-07 | 8 | 3 | 5 |  |
| 2007-08 | 8 | 1 | 5 |  |
| 2008-09 | 12 | 3 | 7 | 5 |
| 2009-10 | 12 | 6 | 10 | 11 |
| 2010-11 | 16 | 3 | 7 | 8 |
| 2011-12 | 5 | 2 | 4 | 4 |
| 2012-13 | 3 | 1 | 2 | 2 |
| 2013-14 | 4 | 2 | 2 | 2 |
| 2014-15 | 3 | 2 | 3 | 3 |
| 2015-16 | 8 | 3 | 7 | 5 |
| 2016-17 | 8 | 5 | 7 | 7 |
| 2017-18 | 7 | 4 | 5 | 4 |
| 2018-19 | 11 | 7 | 7 | 7 |
| 2019-20 | 7 | 3 | 5 | 3 |
| 2020-21 | 7 | 3 | 6 | 3 |
| 2021-22 | 1 | 0 | 0 | 1 |
| 2022-23 | 5 | 0 | 2 | 2 |
| 2023-24 | 3 | 1 | 1 | 1 |
| 2024-25 | 2 | 1 | 1 | 1 |
| 2025-26 | 1 | 0 | 0 | 0 |

- 2017-2026: 52 watch episodes, 24 with under 1 in on the floor, 34 with under 5 in, 29 without a shot storm.
- Valley-zone years: 12 episodes, 2 with under 1 in (11-13 Jan 2024 and 14-16 Nov 2024, the second naming 5,000 ft), 4 under 5 in.
- The watch-alone trips with nothing: 7 Jan 2018 and 3 Jan 2019 (both big zone, text 4,500 ft), 19 Mar 2023 (valley zone, 4,000 ft, 2 in at the station), plus 7 more when the height test is dropped.

**Would "count 5 in 10 or more AND a watch in effect with a snow level at or under 4,500 ft" have flown the missed storms in time? No: 0 of 16.** With the park zone and the discussion allowed to supply the height (C5pA): 2 of 16 (25-30 Dec 2021, 9 Nov 2022), both of which the count alone at 5 in 10 also flies.

## 6. Forecast discussions as an early heads-up

12,694 discussions, Oct 2008 to Dec 2026 (2 to 5 a day). Each morning's reading is the newest one sent before 4 AM Pacific; flags are read by rule from its snow sentences (`nwlib.afd_facts`). For each storm of 5 in+, the share with the flag k mornings before the first snow day (a morning that belongs to an earlier storm is not counted for the flag), and how many storms had an unbroken run of mornings with the flag up to the snow:

| Storms | Discussion flag | 1 morning before the snow | 2 | 3 | 4 | 5 | 6 | 7 | Unbroken run of 2+ / 3+ / 4+ mornings |
|---|---|---|---|---|---|---|---|---|---|
| all storms of 5 in+ 2009-2026 | snow level at or under 4,500 ft | 32 of 60 | 31 of 60 | 15 of 60 | 16 of 60 | 10 of 60 | 6 of 60 | 6 of 60 | 22 / 10 / 7 |
| all storms of 5 in+ 2009-2026 | heavy-snow / winter-storm words | 26 of 60 | 20 of 60 | 14 of 60 | 11 of 60 | 11 of 60 | 6 of 60 | 6 of 60 | 12 / 6 / 3 |
| all storms of 5 in+ 2009-2026 | names the valley floor with snow | 3 of 60 | 0 of 60 | 1 of 60 | 3 of 60 | 0 of 60 | 1 of 60 | 0 of 60 | 0 / 0 / 0 |
| shot storms of 5 in+ | snow level at or under 4,500 ft | 24 of 46 | 23 of 46 | 11 of 46 | 13 of 46 | 9 of 46 | 5 of 46 | 6 of 46 | 15 / 6 / 4 |
| shot storms of 5 in+ | heavy-snow / winter-storm words | 22 of 46 | 16 of 46 | 11 of 46 | 10 of 46 | 7 of 46 | 4 of 46 | 5 of 46 | 9 / 4 / 3 |
| shot storms of 5 in+ | names the valley floor with snow | 3 of 46 | 0 of 46 | 1 of 46 | 3 of 46 | 0 of 46 | 1 of 46 | 0 of 46 | 0 / 0 / 0 |
| 5 in+ at the valley station | snow level at or under 4,500 ft | 20 of 37 | 15 of 37 | 9 of 37 | 12 of 37 | 9 of 37 | 4 of 37 | 4 of 37 | 11 / 5 / 5 |
| 5 in+ at the valley station | heavy-snow / winter-storm words | 19 of 37 | 12 of 37 | 10 of 37 | 8 of 37 | 9 of 37 | 4 of 37 | 4 of 37 | 9 / 5 / 3 |
| 5 in+ at the valley station | names the valley floor with snow | 1 of 37 | 0 of 37 | 1 of 37 | 2 of 37 | 0 of 37 | 1 of 37 | 0 of 37 | 0 / 0 / 0 |
| 12 in+ (larger total) | snow level at or under 4,500 ft | 14 of 25 | 11 of 25 | 7 of 25 | 8 of 25 | 4 of 25 | 2 of 25 | 3 of 25 | 8 / 5 / 4 |
| 12 in+ (larger total) | heavy-snow / winter-storm words | 14 of 25 | 8 of 25 | 5 of 25 | 4 of 25 | 4 of 25 | 3 of 25 | 3 of 25 | 5 / 3 / 1 |
| 12 in+ (larger total) | names the valley floor with snow | 1 of 25 | 0 of 25 | 0 of 25 | 2 of 25 | 0 of 25 | 0 of 25 | 0 of 25 | 0 / 0 / 0 |
| winters 2017-2026 | snow level at or under 4,500 ft | 20 of 33 | 20 of 33 | 9 of 33 | 8 of 33 | 6 of 33 | 4 of 33 | 4 of 33 | 14 / 6 / 4 |
| winters 2017-2026 | heavy-snow / winter-storm words | 16 of 33 | 14 of 33 | 11 of 33 | 8 of 33 | 8 of 33 | 4 of 33 | 2 of 33 | 8 / 5 / 3 |
| winters 2017-2026 | names the valley floor with snow | 1 of 33 | 0 of 33 | 0 of 33 | 1 of 33 | 0 of 33 | 0 of 33 | 0 of 33 | 0 / 0 / 0 |
| 2017-2026, not flown by the 6-in-10 rule | snow level at or under 4,500 ft | 9 of 19 | 11 of 19 | 3 of 19 | 3 of 19 | 2 of 19 | 1 of 19 | 0 of 19 | 7 / 2 / 2 |
| 2017-2026, not flown by the 6-in-10 rule | heavy-snow / winter-storm words | 8 of 19 | 8 of 19 | 7 of 19 | 4 of 19 | 6 of 19 | 2 of 19 | 0 of 19 | 5 / 2 / 1 |
| 2017-2026, not flown by the 6-in-10 rule | names the valley floor with snow | 1 of 19 | 0 of 19 | 0 of 19 | 1 of 19 | 0 of 19 | 0 of 19 | 0 of 19 | 0 / 0 / 0 |

- **The morning before the snow, 32 of 60 discussions name a snow level at or under 4,500 ft; two mornings before 31; three 15; four 16; five 10; six and seven 6 each.** An unbroken run of 4 or more mornings: 7 of 60 storms. Heavy-snow wording is no earlier (26, 20, 14, 11 of 60).
- **Yosemite Valley or "the valley floor" with snow: 3 of 60 on the last morning, 0 to 3 before.** The discussion is written for the San Joaquin Valley and the Sierra as a whole.
- Winters 2017-2026 (33 storms): a snow-level run of 4+ mornings for 4 storms; the count at 5 in 10 four or more mornings ahead for 12, at 6 in 10 for 8. The discussion's run is shorter than the count's 5-in-10 lead for 16 storms, longer for 7, equal for 10.

What a flag is worth on an ordinary morning. Quiet mornings of Nov-Mar with no storm starting in the next 3 days (1978 mornings, a 5 in+ storm starting 4-7 days later on 150 (7.6%)):

| Flag on a quiet morning (no storm starting in the next 3 days) | Mornings | A 5 in+ storm starts 4-7 days later | Of all such storm-ahead mornings it catches |
|---|---|---|---|
| snow level at or under 4,500 ft | 177 | 31 (18%) | 31 of 150 |
| snow level at or under 5,000 ft | 247 | 40 (16%) | 40 of 150 |
| heavy-snow words | 203 | 30 (15%) | 30 of 150 |
| both | 44 | 12 (27%) | 12 of 150 |
| names the valley floor with snow | 10 | 4 (40%) | 4 of 150 |
| any sentence about snow | 1081 | 117 (11%) | 117 of 150 |

Against the count on the same kind of morning, winters 2017-2026 (1064 mornings, 75 with a 5 in+ storm starting 4-7 days later (7.0%)):

| Signal on a quiet morning, winters 2017-2026 | Mornings | A 5 in+ storm starts 4-7 days later | Catches |
|---|---|---|---|
| discussion: snow level <= 4,500 ft | 99 | 17 (17%) | 17 of 75 |
| discussion: snow level <= 5,000 ft | 145 | 21 (14%) | 21 of 75 |
| discussion: heavy-snow words | 142 | 19 (13%) | 19 of 75 |
| discussion: names the valley with snow | 5 | 1 (20%) | 1 of 75 |
| ensemble best count >= 3 in 10 | 73 | 31 (42%) | 31 of 75 |
| ensemble best count >= 5 in 10 | 37 | 21 (57%) | 21 of 75 |
| ensemble >= 3 in 10 OR discussion snow level <= 4,500 | 146 | 36 (25%) | 36 of 75 |
| ensemble < 3 in 10 AND discussion snow level <= 4,500 | 73 | 5 (7%) | 5 of 75 |
| ensemble < 3 in 10 AND discussion heavy-snow words | 113 | 7 (6%) | 7 of 75 |
| ensemble >= 3 in 10 AND discussion snow level <= 4,500 | 26 | 12 (46%) | 12 of 75 |
| ensemble >= 3 in 10 AND NOT discussion snow level <= 4,500 | 47 | 19 (40%) | 19 of 75 |

- **A low snow level in the discussion roughly doubles the odds of a 5 in+ storm 4-7 days out (18% against 7.6%) and catches about 1 in 5 of them.** The count at 3 in 10 or more is at 42% and catches 31 of 75; at 5 in 10, 57%.
- **With the count under 3 in 10, a discussion flag is worth the base rate (5 of 73 = 7%).** With the count at 3 in 10 or more, the flag moves 40% to 46% (12 of 26 against 19 of 47): nothing.
- **Is there a usable 4-7 day signal the count lacks? Not in what a rule can read.** A person reading the long-term paragraph may do better; in storm trains (Feb 2019, Jan 2023) the snow-level sentences are about the storm already under way and a rule cannot tell.

## 7. What could go into the live watcher as information (no rule change)

What api.weather.gov returned on 24 Dec 2026 at 20:00 UTC (`cache/live/`, digest `out_s7_live.txt`); a `User-Agent` header is required, no key:

| Call | Returns | Today |
|---|---|---|
| `https://api.weather.gov/alerts/active?point=37.745,-119.59` | active alerts covering the point: `event`, `sent`, `onset` (hazard start), `ends`, `parameters.VTEC`, `description` (WHAT / WHERE / WHEN) | none |
| `https://api.weather.gov/alerts/active/zone/CAZ324` | the same for the valley's zone | none |
| `https://api.weather.gov/alerts/active/zone/CAZ323` | the park outside the valley | Winter Weather Advisory, sent 1:27 AM PST, hazard 10 PM Thu to 4 PM Fri: "Above 6000 feet, total snow accumulations between 3 and 5 inches" |
| `https://api.weather.gov/points/37.745,-119.59` | grid HNX 67,143; forecast zone CAZ324; county CAC043; fire zone CAZ592 | |
| `https://api.weather.gov/gridpoints/HNX/67,143` | the forecaster's grid for that cell: `snowLevel` (metres, hourly then 3-hourly, 7.5 days), `snowfallAmount` (mm per 6 h), `quantitativePrecipitation`, `weather`, `hazards`; `elevation` 1,450.8 m = 4,760 ft | cell is 231 m (757 ft) above the floor. Fri 25 Dec 4-10 AM: 10.7 mm of water, 3.6 in of snow at the cell, snow level 3,300 ft rising to 4,500 ft. Sat 26: 37 mm, snow level 5,100-5,700 ft. Tue 29 - Thu 31 Dec: about 200 mm, snow level 5,500-7,000 ft |
| `https://api.weather.gov/products/types/AFD/locations/HNX` then `/products/<id>` | the last 20 discussions and their text | 4:29 AM PST: "The lowest elevations for a trace of snow with the first storm system would be around 4000 feet in elevation, while with the second storm system the lowest values would be around 5000 feet" |

Today's three NWS statements do not agree with each other: the advisory starts at 6,000 ft, the discussion says a trace at 4,000 ft, the grid cell has 3.6 in at 4,760 ft with the snow level under the floor at the start of the period. The snowfall field is for the cell's own height; the floor gets less, or rain, whenever the snow level sits between 4,000 and 4,760 ft.

Lines a message could carry (information; never a veto, never a trigger; fail soft when the host is down):

1. **Alert line.** "NWS: Winter Storm Watch for Yosemite Valley, sent Fri 11:46 AM PST, from Sun 10 PM to Wed 10 PM: '1 to 2 feet down to 4,000 feet'." or "NWS: no watch or warning for Yosemite Valley. Park zone above it: Winter Weather Advisory tonight 10 PM to Fri 4 PM, above 6,000 ft." Read both zones; quote the WHAT sentence; show the lowest height by the same rule as here (`nwlib.parse_text`).
2. **What the record says about that line**, as a fixed footnote: "A watch for the valley's own zone was followed by 5 in+ on the floor 8 times in 12 and by under an inch twice (2022-2026). No watch says little: 8 of 15 storms of 5 in+ had none, and it usually arrives after the watcher's own count."
3. **Grid line.** "NWS grid (4,760 ft, 760 ft above the floor): snow level 3,300 ft Fri 4 AM, 4,500 ft by 10 AM; 3.6 in at the cell Fri 4-10 AM." Show the snow level at the start and end of each 6-hour period with precipitation and say whether it is under the floor (4,000 ft), between the floor and the cell, or above the cell. This is the same family as the NBM line already proposed (the grid starts from the NBM and is edited by the forecaster), so it is not a second independent opinion.
4. **On a LATE message at 9 in 10: the NWS hazard start.** "NWS has no snow hazard for the valley before Fri 10 PM: a flight tomorrow is in before it." The one time in the record that a 9-in-10 morning was LATE while NWS had no floor-level hazard before the next evening and a watch starting after it (8 Dec 2022), a flight the next day was in before the snow and the prize followed. One case; it belongs with the "what kind of late" line already proposed, as a second source for it.
5. **On a 5-in-10 or lower-bar call only: the discussion's snow-level sentences**, quoted with the product's age ("discussion of Thu 10:53 PM PST, 5 h old"). The Dec 2025 case is why: a human would have wanted "snow levels 7,000 ft" beside that count.
6. **Closure hint.** The only Blizzard Warning in the record (27 Feb - 1 Mar 2023) fell inside the park closure of 25 Feb - 17 Mar 2023. The earlier proposal to flag a blizzard warning as "the park may close" costs nothing to keep; one case.
7. **Keep on paper, in the scoreboard:** for every FLY TOMORROW, POSSIBLE and HEADS-UP morning, whether a watch was out for the valley and for the park zone, its lowest height, and the discussion's lowest snow level. A few winters of live cases in the valley-zone era can settle what 12 episodes cannot.

Not worth doing: any gate or trigger on a watch; a count of "days since the discussion first said snow"; a line that the valley is named in a product.

## What looked wrong, and what was done about it

- **Iowa State's by-point list gives `issue` = the start of the hazard and `expire` = when the event ended**, not when it was sent: a watch that was upgraded "expires" before it "issues". Every lead here uses `utc_product_issue` from the per-event record. (The lead figures quoted in `more_options/TRUTH_AND_SIGNALS.md`, 110 / 58 / 58 h, are sent-to-hazard-start and are right as that; measured to the first snow day the same three are 110 / 63 / 64 h.)
- **The by-point list repeats 9 events and holds one placeholder (2009, advisory number 10000) with no record behind it.** The 170 / 181 / 133 quoted earlier are 167 / 177 (+2 heavy snow, +1 blizzard) / 131 (+20 snow advisories).
- **Two of the biggest valley-floor storms of the valley-zone era had no valley-zone watch or warning** (14-16 Dec 2021, 15-19 Jan 2023). Checked against the zone's own event list: correct, not a matching error. The park zone list (CAZ323) was fetched because of it.
- **Texts without a height** break a plain "at or under 4,500 ft" test in opposite directions: a big-zone watch without one says nothing about the floor, a valley-zone watch without one is about the floor. The combined-rule runs use "names a height at or under 4,500 ft, or is a product of the valley's own zone that names none"; the plain test is reported beside it.
- **The storm list joins a light opening day to the main storm** (14 of 60 storms of 5 in+); the lead to the first snow day then understates the watch (27 Feb 2018: -33 h). Both readings are in the timing table.
- **Send times cluster just before the decision time.** 3 of the 18 in-time watches were under 3 hours old; one park-zone watch (10 Dec 2021) was 24 minutes old; the warning of 17 Jan 2017 26 minutes. The counts would move with the decision time.
- **The first version of the discussion reader dropped everything after an aviation section**, which comes first in 109 of 12,694 products (updates with the forecast under ".PREV DISCUSSION"). Fixed; the trip lists and the confirmation table did not change, the discussion tables moved by one or two mornings.
- **The NWS hazard start is later than the watcher's forecast start** (which counts rain and dustings): taking the travel day from it moved four strong calls one or two days later.
- **The first NWS travel test looked only for a watch starting the day after tomorrow** and passed 14 Mar 2020 while a warning for that same evening was in effect. It now also asks that no floor-level hazard is in effect before tomorrow evening; every T, U and W number here is from the corrected test (U9x keeps the first version for the record: 10 trips, 10 prizes).
- **Camera coverage of new trips.** Trips that no earlier rule flew were not in the camera's day list; "cannot say" marks them. Camera counts for the added trips are a floor.
- **An independent recount** from the raw files with separate code gives the same headline counts (128 storms, 60 with a watch, 26 with it out two mornings before; 5 in+: 60, 41, 18; shot storms of 5 in+: 46, 16).

## Limits

- **Few cases everywhere it matters.** 8 strong calls, 15 lower-bar trips, 2 to 4 added trips per variant, 12 watch episodes in the valley's own zone. No variant is called a winner. 51 variants were run on the same ten winters every earlier test used; some look good by luck.
- **The eras are not comparable.** 2009-2019 is a zone from Yosemite to Kings Canyon at all heights, 2020-2021 a renumbered big zone, 2022-2026 the valley's own zone. Pooled numbers ("all 2009-2026") mix three different products; the valley-zone columns are the only ones that describe today's product and they rest on 5 winters.
- **Text parsing is by rule.** Heights are read from "N feet / N to M feet / N thousand ft"; an amount is attached to the lowest height by nearness in the clause; the lowest height may belong to another part of a multi-zone segment (Kern County passes, foothills). Spot-checked on about 30 of the 3,320 product texts.
- **The discussion flags are regular expressions over free text**; they cannot tell which storm a sentence is about. Section 6 is a floor for what a human reader gets from the same text.
- **Matching products to storms is by overlap of the hazard period with the storm (12 h either side)**; a long watch can count for two storms and a watch for a system that never reached the stations counts for none.
- **"First snow day" is a daily convention** (the day before the first morning report of 1 in+); the snow may have started that evening or the next morning, so "the last workable morning" is conservative by up to a day for some storms. The noon variants show what a looser reading buys and costs.
- **Truth and grading are the project's own** (strict prize, closures list, camera labels) with their own stated limits; closures before 2017 are unknown, so the 2009-2016 watch-alone runs have no park-open column.
- **Only the valley point and the park zone were read.** Other neighbouring zones, WPC products, the NWS probabilistic snow pages and the hourly grid's own archive (which does not exist at api.weather.gov: it serves the current forecast only) were not tested.
- **The decision time is fixed at 4 AM Pacific.** Nothing here was run for a later decision.
- **The live read in section 7 is one afternoon.**

## Files (all in `tools/yose_storm/studies/nws_watch/`)

| File | What |
|---|---|
| `f1_fetch_events.py`, `f2_fetch_afd.py` | fetch and cache: every winter event at the point and in the park zone (618 records), every AFDHNX of Oct-Apr 2008-2026 (129 months). One request at a time, re-runnable |
| `nwlib.py` | reading: events, send times, texts, heights, snow levels, storms, discussions |
| `simlib.py` | the travel simulator: `arrive.simulate` policy "last" with plug-in points; grading is the project's own |
| `s0_reproduce.py` | reproduces the 8 and 15 trips and the camera counts; ensemble mornings per storm |
| `s1_inventory.py` | question 1 |
| `s2_storms.py` | questions 2 and 3; `storms_nws.csv` |
| `s4_confirm.py` | question 4; `afd_extracts_calls.md` |
| `s5_combined.py` | question 5 |
| `s6_afd.py` | question 6; `afd_extracts_missed.md` |
| `s7_live.py` | question 7 (reads `cache/live/` only) |
| `s9_report.py` | builds this file from `RESULTS.tmpl.md` and the results; writes `CACHE_LISTING.txt` |
| `results_inventory.json`, `results_storms.json`, `results_confirm.json`, `results_combined.json`, `results_afd.json`, `results_live.json`, `out_s0_*.json` | every number |
| `out_s*.txt` | the scripts' printed output |
| `cache/` | not committed (`.gitignore`); listed in `CACHE_LISTING.txt` |

Run order: `f1_fetch_events.py`, `f2_fetch_afd.py`, then `s0`, `s1`, `s2`, `s4`, `s5`, `s6`, `s7`, `s9` (each `PYTHONDONTWRITEBYTECODE=1 python3 <file>`; `s0` first, the others read its output). `wclib` needs its forecast cache (`ARRIVE_CACHE`, default the session scratchpad `wc_cache`).
