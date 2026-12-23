# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Tue 22 Dec 2026, afternoon ET. Every item has a fixed number (#1, #2 ...), the same as on the backlog page; numbers never change, new items get the next one (#41 on).
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on
- **#56 Map out the shots for Mon 28 Dec** (you, 22 Dec): TO DO. A map of the shots you plan for the 28th: Glacier View 1:00, Teton Point 1:35, Snake River 2:05, then the Moulton barns from 3:00 until dark (snowshoe in); each stop's shots with where you stand, what you aim at, lens.
- **#55 'Chance of an opening today' number** (22 Dec, you: "Sure let's test it"): TESTED, adds nothing over T's own number (124 past winter days, by TetonCam; worse 3 days ahead), so not built. Days T averaged under 40%: peaks still out an hour or more on 14 of 64; under 20%, 3 of 23. Script `tools/resort_votes/opening.py`.
- **#54 Test T without the two resort cameras' votes** (22 Dec): DONE, a tie (good shots a week 9.96 now / 10.05 without; GOD 2.54 / 2.55; three checkers agree). My pick: leave T as is. T unchanged. `docs/tests/resort_votes_2026-12-22.md`.
- **#53 3D framer: 5x7 and 8x10 backs**: SHIPPED to the TEST app 21 Dec evening (your OK; app code = `claude/big-backs`). Camera row 4x5 / 5x7 / 8x10 / 6x17 / 6x9; lenses that don't cover crossed out (5x7: 75 no, 90 just covers, 135 at the edge; 8x10: only the 300). 3D emulator freezes are not from this change (2 of 4 new vs 3 of 4 old).

| # | Item | Status |
|---|------|--------|
| Y44 | Yosemite after the snow: how the valley looks (you, 19 Dec) | First read done 22 Dec: snow stayed on the trees all through the first clear day, clear from 8 AM, no valley fog, cloud on El Capitan's top from 2 PM. T had Tuesday right (98%), but was too hopeful for Monday afternoon (89% at Valley View, it snowed). Second read Thu 24 Dec evening: how long the snow lasts. |
| Y45 | Storm watch: review the tests (you, 22 Dec) | AUDITED 23 Dec, for you to review: https://claude.ai/artifact/JESXUWGb9KoF6doXZSjRhT . Five independent checks. The rule stands, but "8 in 10" was flattering: plan on about 7 in 10 for fresh snow on the first clear day (44 of 64 test trips), about 8 in 10 for a clear day with snow on the ground, about 1 in 12 nothing. A held-out exam written down beforehand passed (10 of 11). Two of 43 prizes were false, 5 doubtful (Hetch Hetchy standing in for the valley). Records `docs/tests/yose_storm_audit_2026-12-23.md`, `docs/tests/yose_storm_chase_2026-12-22.md`. |
| Y48 | Storm watch: make sure the warning is good (you, 22 Dec) | DONE, re-checked 23 Dec. The live watcher decides exactly as the test did (506 days, 0 differences). The audit found it read a failed download as "no storm": fixed, it now says ERROR. GO now fires when 9 in 10 versions of either forecast (European or American) call 5 in+ with a dry day after. The "drop the trip two days before" message is gone (it did not hold up); you get the count instead. First live case: it read GO on Sun 20 Dec for Tue 22 Dec, which was cloudless with snow on the trees. Today: watching Sat-Sun 26-27 Dec only, mostly rain on the floor. |
| Y46 | How far ahead a storm is sure enough to book (you, 22 Dec) | DECIDED 23 Dec (you): fly on GO only; LIKELY means get ready (free-to-cancel room and car holds, no flight yet). GO shows about 4 days ahead, 1-2 times a winter, and gets fresh snow on the first clear day about 7 times in 10. Be there the night the snow stops, 2 full days; Dec-Jan best. |
| Y47 | Storm chase plan: flight, room, car (you, 22 Dec) | SETTLED 23 Dec (you: stay in the park, risk one night; book the room with the flight). GET READY: hold a refundable Turo AWD with chains (free to cancel until 24 h before), look at valley rooms but do not book. GO: buy the flight and book the valley room together; from then one night's rate is at risk (no valley room is free to cancel inside 7 days). Miles are the cheapest flight to undo; a normal fare comes back as airline credit. Plan: `docs/trips/yosemite/storm_chase_plan.md`. Airline rules are second-hand: read the fare rules on the booking screen. |
| Y49 | Storm watcher: A/B tuning and full gauntlet (you, 23 Dec) | RUNNING 23 Dec (you: "Run more tests a b testing a full scope gamut tuning and testing"; "No changes until I approve ... to the final watcher"). Plan and pass marks written before any variant ran (`docs/tests/yose_storm_ab_prereg.md` on branch `claude/yose-storm`). Done so far: 21 single changes and a grid of 864 rules, each against today's rule; the gauntlet; the live watcher's own code replayed on 385 stored days (0 differences). Three independent checkers are on the results now. Nothing on the live watcher changes until you say so. |

Yosemite, good to know (a note, not a task; you, 22 Dec): if a storm comes through, wait it out near Half Dome (Ahwahnee or Stoneman Meadow). On 21 Dec it came out around noon and was gone by 1 PM, El Capitan hidden all day. First clear morning after a storm: El Capitan before lunch.

Shipped 11 Dec ~10:50 AM ET: #18 Jenny Lake fixes live in T on every trip (version BS, your yes; bench tie, live test identical, first robot re-plan clean).

Yosemite tab, 13 Dec: all 16 places signed off with you and every shot framed (El Capitan river reflections merged into El Capitan Meadow and river; Swinging Bridge lost S11; Cathedral Beach gained C10 and C11; every parking pin on an NPS lot). Hikes (13 Dec): AllTrails links on every hike shot and a walking route in the app from parking to every stand spot over about 250 m (11 new, from the NPS trail map). One GPX per stop (one line past every shot) for your AllTrails custom maps and the app's map: Tunnel View, Sentinel Bridge, Ahwahnee Meadow, El Capitan Meadow, Lower Yosemite Fall, Vernal Fall, Mirror Lake, Columbia Rock, Cathedral Beach done with your links (all done 14 Dec). AllTrails maps downloaded offline (you, 13 Dec). T rules checked (no once-only, no keep-together). Real trip's live T run created (run 19573). Test run started: T as live on 78 past 5-day periods (winters 2024-25 and 2025-26), judged by the camera vote; results to come. 20-winter Half Dome camera measure done (only 2023 on has real picture times). 3D (14 Dec): sun check vs the Turtleback camera done (3 checkers: sun maths right to ~30 s, shadows within about ±10 min; the camera can't measure finer than ~±5 min). You: do all five look fixes (Typical snow first, granite on steep cliffs, one sharp box for El Cap + Half Dome, finer near trees, short 'leafless' plants as shrubs) plus camera record fixes. All five built (not on your phone); before / after sent 14 Dec; sun times unchanged. Sent to the TEST app 14 Dec without the granite (you: "Send now mark done and if emulator fails we open it back up"); emulator on that build: 9 of 12 runs drew (2 app hangs, 1 test miss) vs the current app 10 of 10, not a clear difference, so it stays closed. Camera fixes checked by 3 checkers (all hold); one small gap fixed 14 Dec (a picture's sun height now also updates when its label arrives later). Camera record fixes live (Turtleback camera position, picture sun height from each picture's own time). Buildings (Y11) done 14 Dec: all 34 laser tiles in, 861 of 2,219 with measured heights (Village and Valley Lodge added).

- **Sun times on clear days (Yosemite, exploration) — parked 15 Dec (you: "Park it sure"):** strong test: clear-day visits within an hour of your time 19% -> 43%, GOD a tie, S slight lean down, no rule breaks. Stays in the test lane; recheck in February.
- **Clyde Butcher's Inspiration Point photos (Yosemite, 15 Dec):** both matched to the 3D terrain: taken at Tunnel View level, not from either Inspiration Point on the trail (Inspiration Point 26 at the lot's edge, Inspiration Point Fog at the lot's east end). Added as two new Tunnel View shots with his photos as references; star, tier and your other shots unchanged. Yours to frame in the app if you like.
- **Yosemite stop lengths (you, 14 Dec: "If it's just a place I pull off and don't need to hike it shouldn't be more than 45 min"):** 45 min on the real trip and its practice copy for the stops with no walking route: Half Dome Overlook (was 150), Valley View (80), Stoneman Meadow (60), Swinging Bridge (50), plus Ahwahnee Meadow (60; 0.8 mi walk). Sentinel Bridge 90, El Capitan Meadow 90 and Cathedral Beach 60 put back (they have 2-4 mi walks; my mistake). Hikes kept. Tunnel View 270 and Lower Yosemite Fall 35 (1.8 mi loop): your review.
- **Lower Yosemite Fall, new shot L2 (14 Dec):** 'Fall through the trees on the loop trail' from garretgetsaround's storm photo (stop's first photo and the shot's reference photo). Spot found by matching 3D renders to the photo, then you framed it (about 540 m out on the loop trail's west leg, 300 mm portrait). Lower Yosemite Fall now S (was B).

Closed 10 Dec: #14 old comparison planners (you: keep them on), #16 Places / Itinerary redesign (you: happy with the app as is). #45 Yosemite setup (now the Yosemite tab on the backlog page). #7 and #8 park / road calls (you: no calls, taken off). #6 camera-look margin (no mixed morning in 5 days, too late for the trip; test copy stopped), #9 and #10 wording leftovers (not needed), #13 Jenny Lake after a 9 AM start (fixed by Jenny Lake at 5 h: the 8 Dec sleep-in test planned it in 12 of 12 weeks, starting 10:30-11:15 AM). #12 and #15 Faroes items moved to their own list: https://claude.ai/artifact/JWSJKn39a4MENFBD6fk3DP #44 stuck cameras (fixes A, B, C live since 8 Dec; A and B work on every trip, e.g. Yosemite's frozen Turtleback air-quality camera is marked stuck).

Shipped 8 Dec: #42 stop page day cards show T's own % in the white tag (~1:30 AM ET, work branch 354f2c0), #43 fold the day card to one line (~11:35 AM ET, work branch d120b95 = tested build).

Shipped 7 Dec evening: #41 Tell T resent-request guard (t-notes, live ~9:15 PM ET, sha 92338ddc = repo; migration 20261208010000 t_notes_reqs), #1 T fix + A (live in T 6:55 PM ET), #2 bug hunt round 2 fixes, #3 weather grid stop tap, #4 review top line, #5 score check (TEST app ~8:45 PM ET; solver-actions mark time deployed, sha 2d12971c = repo).

| # | Item | Status |
|---|------|--------|

## Next

| # | Item | Status |
|---|------|--------|

## Decision needed (you)

Nothing right now.

## Later (parked)
- **#52 Trip note: metering snow (TMax 100 / 400):** spot the sunlit snow, open up 2 stops (Zone VII), shoot; bracket the same shot at +3. Normal development for both, pick the better one at the scan. Phone: tap the snow, +1 to +1.5.
- **F7 Faroes Live planner stuck:** its live T run has been in error since 15 Dec (statement timeout), weather refresh last ran 14 Dec. Parked until Teton work is done.

- #11 App walk-through, next sweep: `docs/tests/app_sense_tour/PARKED.md`.
- #17 Ideal light / sunrise-sunset per shot (parked 19 Nov).
