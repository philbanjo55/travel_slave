# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Mon 7 Dec 2026, evening ET. Every item has a fixed number (#1, #2 ...), the same as on the backlog page; numbers never change, new items get the next one (#41 on).
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on

| # | Item | Status |
|---|------|--------|
| #45 | **Yosemite Winter 2027: finish the trip setup** | Done: 14 places (one per parking), ratings (suggested), shots, lodge row, cameras, same refreshes as the Tetons. Tunnel View viewpoints set with you 9 Dec (wall, Perch, Idiot's View, Inspiration Point, Old Inspiration Point, Artist Point); Artist Point Trail on the overhead map; Valley View set 9 Dec (park-and-shoot: classic shoreline, El Capitan rocks 45 m south, Bridalveil 90 m upstream); AllTrails GPX step in the new-trip checklist. 3D live on the TEST app 9 Dec (39 of 39 shots in a 1 m close-up; trees from a satellite model, brush waits for an app update). Snow: you picked a snowy day (9 Dec), recolouring from the snowiest clear late-Feb to mid-Mar satellite pass (the 6 Mar 2026 picture had a bare valley floor). Laser trees: the USGS host is slow (~59 h for the close-ups), testing one tile first, then your call. Stop link stays Inspiration Point. Turtleback Dome set 9 Dec (stand spot at the second sheds, trailhead confirmed by two guides); Half Dome Overlook set 9 Dec (was Big Oak Flat Road overlook: your lot pin, stand spot at the lot's east edge; both GOD stand pins had been saved on the summits). 3D snow (9 Dec): deep-snow look live on every view (Sentinel-2 7 Mar 2023); you're going in March (a full winter next year if needed); snow toggle (no snow / typical early March / deep) being built, goes straight to the TEST app with a check on the next emulator pass, plus the 'no 3D terrain' fix. Next: Sentinel Bridge's 9 shots, then the A / B stops one by one; AllTrails GPX per hike; airport backup; T's odds; live T run; practice copy. Laser test live on Tunnel View's west part (48% more trees, taller than the satellite model); the rest (28 tiles, 13 GB) downloading unattended since 9 Dec 12:05 AM ET, plain script; 1 of 28 done, USGS has answered 'too many requests' since 12:08 AM ET, moved to GitHub's machines 9 Dec ~8:05 AM ET; batch 2 live 9 Dec ~4:20 PM ET: 12 of 28 tiles in the app (6 close-up views: Tunnel View, Valley View, Turtleback Dome, Half Dome Overlook, Bridalveil Fall, Cascade Creek; 3 tree areas); the rest next batch. Sentinel Bridge pins written 9 Dec (notes: docs/trips/yosemite/sentinel_bridge_20261209.md); with you 9 Dec evening: shot 1 (bridge deck, Half Dome mirrored) kept, your photo is its target; a walk from the lodge (1.4 km, 20 min), lot lines dropped; south-bank shot dropped (same picture; bank noted on shot 1 for when the deck shakes); the elm moved to your pin (50 m west-north-west of the tree), reference photo added; boardwalk oaks dropped (no confirmed photo); rule: every shot comes with a confirmed reference photo; meadow Yosemite Falls: your photo, on your pin (Yosemite Falls Vantage Point; the 3D match agrees within ~30 m); Sentinel Bridge parking noted as the drive option; next: the chapel shots. Snow toggle on the TEST app, check on the next emulator pass. Typical early March look built for the toggle. GPX loaded 9 Dec for Inspiration Point and Turtleback Dome (their viewpoints now set the shots); AllTrails done for the first 4 stops. Lodge booked 9 Dec (confirmation 1794QB). Practice copy made 9 Dec (10-14 Dec) and set up like Teton Live: T settings, live T run (first plan tonight 8:45 PM PT = 11:45 PM ET), past winters' forecasts downloading; airport = Mammoth (east of the crest; Mariposa sends no reports); odds = simple cloud rule until we have past winters' camera pictures. Bridalveil Fall done 9 Dec: two shots, through the trees up the creek (your pin) and the base platform; parking = your lot pin; 5 reference photos (yours + 3 found). Ahwahnee Meadow done 9 Dec (your shot and framing; pin = the shot, a walk). Walk stops marked in their notes (Phil: drive times stay): Lower Yosemite Fall, Ahwahnee Meadow, Sentinel Bridge, Swinging Bridge. Your wide Bridalveil photo with Leaning Tower is likely a long lens from Tunnel View (3D check offered). Cameras checked 9 Dec (first daylight pictures, 8 AM PT): all 7 saved, none stuck, all read; each reading matches its view (El Capitan and Half Dome from Turtleback, Yosemite Falls, Half Dome from Ahwahnee Meadow, Half Dome / Clouds Rest from Sentinel Dome, the west fire cams), clear morning. Lower Yosemite Fall done 9 Dec: walk from the lodge, footbridge shot (your 3 photos are the target), AllTrails link saved; GPX later to pin the bridge exactly; Columbia Rock trail offered. 3D: the fall doesn't draw yet: add Yosemite Creek and the falls as water in the Sentinel Bridge close-up when laser tile 11SKB7181 lands. Rule from 9 Dec: each stop goes by a target photo (find the pictures that fit the spot first, then pin where they were taken). With you, stop by stop: pins for Sentinel Bridge and the 9 A / B stops, and confirm the AllTrails trail for every hike stop (then the GPX). Yours: ratings, T's rules (bookings, once-only, keep-together). |
| #18 | **Things the emulator found** | Jenny Lake fixes (you: Yes, 8 Dec), test lane only. Replay of this week: fix 1 puts Jenny Lake Wed 9:15 AM, fix 2 Thu 7:15 AM, today's T leaves it out. 76 past weeks: a tie (fix 1 good shots +0.07 +/- 0.06 a week, 6 better / 4 worse; GOD 0, all-GOD weeks 65 in every arm; no rule breaks). Gauntlet done 8 Dec ~9:20 PM ET: 0 rule breaks, 0 notes broken, 0 route-less nights in all 72 runs, changes inside the noise. Faroes test restarted 9 Dec ~12:15 AM ET, then again ~2:55 AM ET (a container restart at 2:48 AM stopped the local test runner; 55 periods failed without starting and were requeued; moved to the cloud server ~8 AM ET because the local runner only works while this session is awake, 2 at a time; 40 of 66 done by 4 PM ET, failed ones rescued locally); then rolled-back live tests and 3 checkers. Nothing into T without your OK. Shane Cabins two numbers = not a bug; robot test = two test misses + one wording clash. |
| #44 | **Go through every stuck camera and find out why** | Fixes A, B, C live and checked 8 Dec ~1:45 PM ET: the 1 PM pictures were read right (SeeJH views read normally, Moran's dark repeat marked stuck and not paid for, Dornan's stuck until SeeJH brings it back). 16 good pictures from the last 3 weeks count again, 4 with peaks out. Not ours: resort Summit / Rendezvous down at the resort, Moran's stream black at SeeJH. |
| #6 | **Camera-look margin** on Teton Live | Watching. 5-7 Dec checked (3 checkers agree): same plans as T every morning, no clear-leaning split yet, so no evidence either way. Test copy re-made 7 Dec on T BR + the rule (run 18095); report on the next mixed morning. T unchanged. |

Shipped 8 Dec: #42 stop page day cards show T's own % in the white tag (~1:30 AM ET, work branch 354f2c0), #43 fold the day card to one line (~11:35 AM ET, work branch d120b95 = tested build).

Shipped 7 Dec evening: #41 Tell T resent-request guard (t-notes, live ~9:15 PM ET, sha 92338ddc = repo; migration 20261208010000 t_notes_reqs), #1 T fix + A (live in T 6:55 PM ET), #2 bug hunt round 2 fixes, #3 weather grid stop tap, #4 review top line, #5 score check (TEST app ~8:45 PM ET; solver-actions mark time deployed, sha 2d12971c = repo).

| # | Item | Status |
|---|------|--------|

## Next

| # | Item | Status |
|---|------|--------|
| #7 | **Two park calls** (you, weekdays; not done yet) | Ranger 307-739-3399: Signal Mountain / Colter Bay lots plowed, Taggart trails open for skiing. Teton County Parks 307-733-5056: Emily Stevens lot plowed, levee groomed. |
| #8 | **Call the park road line 307-739-3682** (you) | Mid-December, then the night before each ski day. |

## Decision needed (you)

Nothing right now.

## Later (parked)

- #10 Look-around leftovers: "Not in T's week" lists could show each place's best %; old Planner screens and the main
  app's stop section still show words (left on purpose).
- #9 Stops page "Best: Sat · 72%": every place shares one sky, so "best day" is mostly T's pick for that place. Wording may
  need a rethink.
- #11 App walk-through, next sweep: `docs/tests/app_sense_tour/PARKED.md`.
- #13 Jenny Lake never fits a day after a 9 AM start (sleep-in days only).
- #14 Turn off the old comparison planners (after the trip).
- #15 Faroes Live: stop weather not refreshing on most days (Teton fine).
- #16 Places page + Itinerary page (the app redesign), after the Teton trip.
- #17 Ideal light / sunrise-sunset per shot (parked 19 Nov).
- #12 Faroes items (Teton only for now): shot review (22 doubtful), shots off your AllTrails routes, clear-day hold for hikes, days 8-15 forecast, spring cameras + cloud rule + Climbers' Ranch camera, book the boat trips and send their times, days 8-15 forecast, spring camera reading.
