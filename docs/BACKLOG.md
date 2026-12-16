# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Mon 7 Dec 2026, evening ET. Every item has a fixed number (#1, #2 ...), the same as on the backlog page; numbers never change, new items get the next one (#41 on).
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on
- **No-signal check of the TEST app (15 Dec):** fix #1 sent to your TEST app 15 Dec: the Stops page and 'Review this day' work with no signal. #2-#5 next, one at a time.

| # | Item | Status |
|---|------|--------|

Shipped 11 Dec ~10:50 AM ET: #18 Jenny Lake fixes live in T on every trip (version BS, your yes; bench tie, live test identical, first robot re-plan clean).

Yosemite tab, 13 Dec: all 16 places signed off with you and every shot framed (El Capitan river reflections merged into El Capitan Meadow and river; Swinging Bridge lost S11; Cathedral Beach gained C10 and C11; every parking pin on an NPS lot). Hikes (13 Dec): AllTrails links on every hike shot and a walking route in the app from parking to every stand spot over about 250 m (11 new, from the NPS trail map). One GPX per stop (one line past every shot) for your AllTrails custom maps and the app's map: Tunnel View, Sentinel Bridge, Ahwahnee Meadow, El Capitan Meadow, Lower Yosemite Fall, Vernal Fall, Mirror Lake, Columbia Rock, Cathedral Beach done with your links (all done 14 Dec). AllTrails maps downloaded offline (you, 13 Dec). T rules checked (no once-only, no keep-together). Real trip's live T run created (run 19573). Test run started: T as live on 78 past 5-day periods (winters 2024-25 and 2025-26), judged by the camera vote; results to come. 20-winter Half Dome camera measure done (only 2023 on has real picture times). 3D (14 Dec): sun check vs the Turtleback camera done (3 checkers: sun maths right to ~30 s, shadows within about ±10 min; the camera can't measure finer than ~±5 min). You: do all five look fixes (Typical snow first, granite on steep cliffs, one sharp box for El Cap + Half Dome, finer near trees, short 'leafless' plants as shrubs) plus camera record fixes. All five built (not on your phone); before / after sent 14 Dec; sun times unchanged. Sent to the TEST app 14 Dec without the granite (you: "Send now mark done and if emulator fails we open it back up"); emulator on that build: 9 of 12 runs drew (2 app hangs, 1 test miss) vs the current app 10 of 10, not a clear difference, so it stays closed. Camera fixes checked by 3 checkers (all hold); one small gap fixed 14 Dec (a picture's sun height now also updates when its label arrives later). Camera record fixes live (Turtleback camera position, picture sun height from each picture's own time). Buildings (Y11) done 14 Dec: all 34 laser tiles in, 861 of 2,219 with measured heights (Village and Valley Lodge added).

- **Sun times on clear days (Yosemite, exploration) — parked 15 Dec (you: "Park it sure"):** strong test: clear-day visits within an hour of your time 19% -> 43%, GOD a tie, S slight lean down, no rule breaks. Stays in the test lane; recheck in February.
- **Clyde Butcher's Inspiration Point photos (Yosemite, 15 Dec):** both matched to the 3D terrain: taken at Tunnel View level, not from either Inspiration Point on the trail (Inspiration Point 26 at the lot's edge, Inspiration Point Fog at the lot's east end). Added as two new Tunnel View shots with his photos as references; star, tier and your other shots unchanged. Yours to frame in the app if you like.
- **Camera search, Yosemite, Faroes, Tetons (done 15 Dec):** Yosemite: added Signal Peak, Mt. Conness, Mammoth summit (not voting). Faroes: all 37 Faroe Islands Live cameras added (your OK), saved hourly, not read till spring. Tetons: 4 voting cameras had been stuck for days on old YouTube pictures (kept out of T's vote by the stuck check); East Gros Ventre Butte, Lost Creek, Targhee summit and Golf & Tennis moved to SeeJH's live timed pictures; Moran's stream is black, no other address. Added, not voting: Spring Creek Ranch, The Bird, Driggs, Heart Six, Beringia South (Kelly). Next: decide voters once each has clear and cloudy hours.
- **Cameras fix themselves when stuck (16 Dec):** you said no alarm, self-heal. Being built: when a camera's last 3 daylight pictures are stuck (or black in daylight), it re-finds the owner's current stream or switches to a backup address on its own. T unchanged.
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

- **Teton odds recheck (#30), 5% cap test (you, 13 Dec):** gauntlet passed (24 scenarios, no real rule break, GOD within ±0.08 a week, S costs inside rerun noise); robot-trip copy keeps T's GOD / S stops, grey days read lower (Mon 27% -> 16%). Faroes pair still running on the server (about 1.5-2 days), then three checkers, then your OK. Fixed on the way: the stop chart could show a lab copy's curve instead of T's. Bench pause raised to 3,000 MB (you, 14 Dec).

Nothing right now.

## Later (parked)

- #11 App walk-through, next sweep: `docs/tests/app_sense_tour/PARKED.md`.
- #17 Ideal light / sunrise-sunset per shot (parked 19 Nov).
