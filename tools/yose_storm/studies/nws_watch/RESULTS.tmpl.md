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

{{ZONES}}

So: one big zone to March 2019 (CAZ096, "Sierra Nevada from Yosemite to Kings Canyon", every height), a renumbered big zone for two winters (CAZ192 "Central Sierra"), and from September 2021 the valley's own zone CAZ324 (CAZ323 = "Yosemite NP outside of the valley"). In the big-zone years a watch meant "somewhere between Yosemite and Kings Canyon, usually high up"; the only valley information is the lowest height the text names. In the valley-zone years the product is for the valley by construction, and a neighbouring zone often has one when the valley does not.

Per winter (a winter = July to June; counted by the hazard start). "Episodes" joins the watches of one weather system (hazard periods within 12 h); "under 1 in on the floor" uses the test's own snow reading (valley station, Hetch Hetchy where its report is missing) from the hazard's first day to the day after its end:

{{INV}}

By era:

{{ERA}}

Since the split, the park zone against the valley zone:

{{PARK}}

Reading of it:
- **Counts are not comparable across the zone change.** 9.9 watches a winter became 2.6. The big-zone products name a height at or under 4,500 ft in about half the cases (watches 67 of 139, warnings 83 of 152); those are the ones that say anything about the floor.
- **Yosemite Valley is named in the body of the text in 30 of 167 watches and 32 of 180 warnings.** 2011 stands out (13 of 20 watches); no watch or warning names it from 2015 to 2021. Naming is a habit of the forecaster of the year, not a signal.
- **The first text of a watch sometimes names no height at all** (4 of the 29 watches of winters 2017-2019, 2 of 8 in 2019-20, 5 of the 13 since the valley has its own zone; almost never before 2017). The watch for the 1-3 March 2018 storm (20.9 in at the valley station) said "16 to 24 inches" and its warning "above 7000 feet"; the watches in effect on the strong-call mornings of 2 Mar 2017 and 13 Jan 2020 named none.
- **A watch now goes out earlier than it used to**: median 39 h from sent to hazard start in 2006-2019, 57 to 60 h since 2020.
- **False alarms of the watch for the valley floor** (watch episodes with under 1 in on the floor): 12 of 32 in 2006-2008, 38 of 89 in 2009-2019, 6 of 14 in 2020-2021, 2 of 12 in 2022-2026. Per winter in the table above and in section 5.

## 2. Storm by storm (camera table, 128 storms, winters 2009-2026)

The camera table's storms are the station storm list (1 in+ reported at either station, joined when 2 days or less apart): one list serves both. A product belongs to a storm when its hazard period overlaps the storm (first snow day 4 AM Pacific to the last report day 10 AM, 12 h either side). Lead = 4 AM Pacific on the first snow day minus the time sent; 48 h or more = out on the last workable morning. The full table is `storms_nws.csv` (every storm, every column); storms of 5 in+ here:

{{STORMS5}}

The 2x2 tables. A = predictor yes and outcome yes, B = predictor yes and outcome no, C = predictor no and outcome yes, D = neither. Precision = A / (A + B): of the storms with the product, the share with the outcome. Recall = A / (A + C): of the storms with the outcome, the share with the product. `*` = under 10 storms with the predictor. These tables are over STORMS (something did snow at a station); a product with no storm at all is in the episode table below, which is the honest precision.

Outcome = shot storm (115 storms the camera saw):

{{TWO_SHOT}}

Outcome = 5 in+ at either station (128 storms):

{{TWO_5}}

Outcome = 5 in+ at the valley station itself (128 storms; 16 of the 23 storms that are 5 in+ only at Hetch Hetchy have valley reports missing, so this undercounts):

{{TWO_5_VALLEY}}

Among storms of 5 in+ only (58 the camera saw): does the product tell the shot storms from the others?

{{TWO_SHOT_AMONG}}

By episode (the honest precision: every watch / warning system of November to April, whether or not a storm reached the stations):

{{EPIS}}

What the tables say:
- **A warning was issued for about 8 in 10 storms of 5 in+ in the big-zone years (37 of 45), a watch for 3 in 4 (34 of 45); in the valley-zone years a warning for 10 of 15 and a watch for 7 of 15.** Recall fell with the zone change because the valley zone needs the floor itself to qualify. Counting the park zone as well brings it back (12 of 15).
- **Precision as a storm detector is about the same for 5 in+ and for a shot storm, in every era**, when measured over storms (2 in 3 to 3 in 4). Measured over episodes it is lower in the big-zone years (watch: 28 of 89 episodes had 5 in+ on the floor, 31 a shot storm) and high in the valley-zone years (8 and 7 of 12).
- **The height test helps in the big-zone years, where it has to**: watch episodes with a text at or under 4,500 ft, 43, of which 32 had 1 in+ on the floor and 19 had 5 in+ (against 51 and 28 of all 89). It still leaves 11 of 43 with under an inch.
- **Among storms of 5 in+, no product separates shot storms from the rest** (precision 77 to 89% with the product, and the base rate is already 46 of 58 = 79%).
- **"5 in+ at the valley station" is predicted worst** (precision 36 to 47%): the products are written for a zone, not the gauge, and the gauge has gaps.

## 3. Timing against the travel constraint

{{TIMING}}

Columns 5 to 8 count storms whose watch had been SENT by 4 AM Pacific that many mornings before the first snow day. 14 of the 60 storms of 5 in+ open with a light day (for example 27 Feb 2018: 1 in, then 20 in from 1 March); the last column measures to the first day of 3 in+ instead, which is kinder to the watch.

- **Storms of 5 in+, 2009-2026 (60): watch ever 41; out the morning before the snow (too late to be in first) 33; out on the last workable morning 18; a morning earlier 4; two mornings earlier 1.** Measured to the first 3 in+ day: 22 and 8.
- **Shot storms of 5 in+ (46): 33 ever, 16 on the last workable morning, 4 a morning earlier.**
- **Valley-zone years (15 storms of 5 in+): watch out on the last workable morning for 5; valley or park zone, 9.**
- **Lead from sent to the first snow day: median 38 h, quartiles 24 to 62 h, range -33 to +110 h.** Warnings: median 16 h.
- **Three of the 18 "in time" watches had been out for under 3 hours** at 4 AM Pacific (0.4, 1.9 and 2.6 h). Hanford sends 35 of its 167 watches between midnight and 4 AM Pacific and 8 more between 4 and 6 AM: a decision an hour or two earlier would lose some, an hour later would gain some.

Against the ensemble count (winters 2017-2026, storms of 5 in+; "mornings before the snow": 2 = the last workable morning, larger = earlier; the count is the best count for a clear day of that storm, whatever the travel timing):

{{VSENS}}

- 33 storms: watch for 20; count at 6 in 10 at some point for 22, at 9 in 10 for 16.
- **Out on the last workable morning or earlier: watch 13, watch or warning 15, count at 5 in 10: 22, at 6 in 10: 18, at 9 in 10: 10.** A morning earlier still: watch 4, 6 in 10: 13, 9 in 10: 7.
- **Both a watch and a 6-in-10 morning (16 storms): watch later on 11, same morning on 3, earlier on 2** (3-6 Feb 2019 and 15-18 Feb 2019, by one morning each). A watch but never 6 in 10: 4 storms (6 Apr 2020, 10 and 15 Mar 2021, 7 Jan 2024: 6 to 9 in at Hetch Hetchy or the valley). 6 in 10 but no watch: 6.
- **The 19 storms the lower bar did not fly: watch out on the last workable morning for 5** (1 Dec 2018 at 7,000 ft; 3 Feb 2019 at 4,000 ft; 15 Feb 2019 at 5,000 ft; 6 Apr 2020; 7 Jan 2024), a morning earlier for 1. The count had reached 6 in 10 by then for 4 and 5 in 10 for 8.
- So the watch is, on this record, a slower version of what the count already shows. It does not see the storms the ensembles agree on late any earlier: NWS issues it from the same guidance at about the same time.

## 4. Confirmation of the watcher's own calls

Every morning of 2017-2026 on which the stored travel test worked and the count was 5 in 10 or more: 23 mornings. 19 are the decision mornings of the 5-in-10 rule's trips (they include 7 strong-call mornings and 14 lower-bar ones); the other four are 10 Mar 2025 (the strong call, a day after the lower-bar call of 9 Mar), 14 Jan 2020 (already on site) and 19 and 21 Dec 2025 (not graded: station reports missing). "Watch at 4 AM Pacific" = a watch (or a warning already sent for a hazard not yet started) in effect for the valley's zone. The discussion is the newest AFDHNX sent before 4 AM Pacific (it was 0 to 15 h old; on 6 of the 23 mornings it was the previous afternoon's):

{{CONFIRM}}

Does it separate the calls that paid?

{{SEP}}

- **Strong calls (8, all strict prizes): a watch was out on 4** (2 Mar 2017, 13 Jan 2020, 27 Feb 2024, 10 Mar 2025), not on 4 (16 Jan 2017, 26 Feb 2018, 10 Dec 2021, 13 Feb 2026). On 13 Feb 2026 the watch went out 7.8 hours after the decision time; on 26 Feb 2018, 33 hours after.
- **Lower-bar trips below 9 in 10 (8): the 2 with a watch out were the 2 that were not strict prizes for other reasons too** (24 Nov 2019 snow, no view: the camera has 2 yes mornings; 26 Mar 2023 part: no yes morning). The 6 without a watch: 5 strict prizes. **A watch did not mark the lower-bar calls that paid.** Two cases: no conclusion beyond "no sign of help".
- **The discussion's lowest snow level** was at or under 4,500 ft on 11 of the 19 five-in-10 trips (9 prizes) and not on 8 (6 prizes): no separation. It never named Yosemite Valley on a strong-call morning. On 4 Nov 2022 (17 of 31) it did: "snow levels dropping ... to as low as 3000 feet by mid morning Wednesday, which could bring a couple of inches of snow across Yosemite Valley" (a prize).
- **One contradiction worth keeping.** On 19 and 21 Dec 2025 the count stood at 17 and 16 of 31 with the timing working; the discussions said "snow levels will be above 8,000 feet until at least Monday and lower to about 7,000 feet for Tuesday onward" and "gradually lower to 6,000 feet by the evening of Christmas Day". The trip is ungraded (station reports missing 26-27 Dec); the valley station reported no new snow on the days it did report (20-25 and 28-30 Dec). One case; it is the kind of line a human would want beside a 5-in-10 call.
- The sentences themselves are in `afd_extracts_calls.md`.

## 5. Second trigger for the missed storms

The 16 storms of 5 in+ that no lower-bar stay covered (winters 2017-2026, forecast in the test, April left out). For each of the three mornings up to the last workable one: the count for that storm and the watcher's level, the NWS state at 4 AM Pacific with the lowest height in its text, and the lowest snow level in the newest discussion:

{{MISSED}}

What the discussions said 4, 3 and 2 mornings before the named storms (`afd_extracts_missed.md` has every sentence):
- **3-6 Feb 2019 (25.5 in).** 30 Jan: "Snow levels look to be around 7000-8000 feet with the front ... will drop to around 5000 feet behind the front on Saturday". 31 Jan (the last workable morning): "confidence is high in the chances of measurable precipitation, but low on this storm able to produce significant rain/snow amounts". The watch that morning (sent 3 hours earlier) named 4,000 ft; the count was 12 of 21 with tomorrow forecast wet.
- **9-11 Feb 2019 (22.5 in).** The discussions of 4 to 6 Feb talk about the storm then under way (snow level 2,000 to 4,000 ft); the watch for the next one went out on 7 Feb at 3:47 AM Pacific, the morning before the snow. The count was 12 of 21 on 6 Feb with the timing working: the 5-in-10 rule flies it, the watch does not.
- **15-18 Feb 2019 (20 in).** 11 Feb: "a much warmer airmass which will push snow levels above 8000 feet ... lowers the snow level to 5500 to 6000 feet". 12 Feb: "colder air ... will bring down snow levels to around 5000 feet"; the watch of that morning starts its hazard the next day at 4 AM. Neither NWS nor the count called valley-floor snow in time.
- **25-30 Dec 2021 (29.1 in).** 20 Dec: "Snow levels ... around 7000 feet through Wednesday, but will lower to around 5000 feet on Thursday and possibly 3000 feet on Friday". 21-22 Dec: 3,000 to 4,000 ft by Friday and Saturday. A park-zone watch was out from 20 Dec; the valley zone got its watch on 24 Dec, after the first snow day's 4 AM. The count was 16 of 31 on 20 Dec with the timing working (the 5-in-10 rule flies it).
- **15-19 Jan 2023 (14.5 in).** 10 Jan: "the snow level is progged to plunge to around 4000 feet over Yosemite Park" (for the front of the 10th). 11 and 12 Jan: no snow level named. No valley-zone product at all; the park zone had a watch on 12 Jan naming 4,000 ft. The count never passed 15 of 31.
- **11-13 Jan 2017 (11 in).** No watch (the warning was issued directly on 9 Jan); discussions of 6 to 8 Jan named 5,500 to 6,000 ft. **1-2 Dec 2018 (6 in).** Watch out three mornings before, at 7,000 ft; discussions 5,500 to 6,000 ft. **10-11 and 15 Mar 2021 (8 and 4 in).** Watch out one morning before each; the discussion named 2,500 ft two mornings before.

The simulation (big forecasts, Jan 2017 - Mar 2026, the project's travel logic, every variant; "camera: shot / none / cannot say" = trips with a camera-yes morning / without one / with under half of the stay days seen):

{{VARIANTS}}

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

{{ADDED_ENS}}

Watch-alone variants, trips on storms the lower bar did not fly (these are the "watch + trip" false alarms where the outcome is nothing or part):

{{ADDED_WATCH}}

False alarms of the watch itself (a watch with no storm reaching the valley floor), per winter:

{{WATCHFA}}

- 2017-2026: 52 watch episodes, 24 with under 1 in on the floor, 34 with under 5 in, 29 without a shot storm.
- Valley-zone years: 12 episodes, 2 with under 1 in (11-13 Jan 2024 and 14-16 Nov 2024, the second naming 5,000 ft), 4 under 5 in.
- The watch-alone trips with nothing: 7 Jan 2018 and 3 Jan 2019 (both big zone, text 4,500 ft), 19 Mar 2023 (valley zone, 4,000 ft, 2 in at the station), plus 7 more when the height test is dropped.

**Would "count 5 in 10 or more AND a watch in effect with a snow level at or under 4,500 ft" have flown the missed storms in time? No: 0 of 16.** With the park zone and the discussion allowed to supply the height (C5pA): 2 of 16 (25-30 Dec 2021, 9 Nov 2022), both of which the count alone at 5 in 10 also flies.

## 6. Forecast discussions as an early heads-up

12,694 discussions, Oct 2008 to Dec 2026 (2 to 5 a day). Each morning's reading is the newest one sent before 4 AM Pacific; flags are read by rule from its snow sentences (`nwlib.afd_facts`). For each storm of 5 in+, the share with the flag k mornings before the first snow day (a morning that belongs to an earlier storm is not counted for the flag), and how many storms had an unbroken run of mornings with the flag up to the snow:

{{AFDK}}

- **The morning before the snow, 32 of 60 discussions name a snow level at or under 4,500 ft; two mornings before 31; three 15; four 16; five 10; six and seven 6 each.** An unbroken run of 4 or more mornings: 7 of 60 storms. Heavy-snow wording is no earlier (26, 20, 14, 11 of 60).
- **Yosemite Valley or "the valley floor" with snow: 3 of 60 on the last morning, 0 to 3 before.** The discussion is written for the San Joaquin Valley and the Sierra as a whole.
- Winters 2017-2026 (33 storms): a snow-level run of 4+ mornings for 4 storms; the count at 5 in 10 four or more mornings ahead for 12, at 6 in 10 for 8. The discussion's run is shorter than the count's 5-in-10 lead for 16 storms, longer for 7, equal for 10.

What a flag is worth on an ordinary morning. Quiet mornings of Nov-Mar with no storm starting in the next 3 days ({{AFDBASE_N}}):

{{AFDBASE}}

Against the count on the same kind of morning, winters 2017-2026 ({{AFDVS_N}}):

{{AFDVS}}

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

- **Few cases everywhere it matters.** 8 strong calls, 15 lower-bar trips, 2 to 4 added trips per variant, 12 watch episodes in the valley's own zone. No variant is called a winner. {{NVAR}} variants were run on the same ten winters every earlier test used; some look good by luck.
- **The eras are not comparable.** 2009-2019 is a zone from Yosemite to Kings Canyon at all heights, 2020-2021 a renumbered big zone, 2022-2026 the valley's own zone. Pooled numbers ("all 2009-2026") mix three different products; the valley-zone columns are the only ones that describe today's product and they rest on 5 winters.
- **Text parsing is by rule.** Heights are read from "N feet / N to M feet / N thousand ft"; an amount is attached to the lowest height by nearness in the clause; the lowest height may belong to another part of a multi-zone segment (Kern County passes, foothills). Spot-checked on about 30 of the {{NPROD}} product texts.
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
