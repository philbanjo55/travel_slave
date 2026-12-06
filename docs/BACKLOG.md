# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Sun 6 Dec 2026, evening ET.
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on

| # | Item | Status |
|---|------|--------|
| 0 | **T builds the day around photos, not the ski outing** (you, 6 Dec; no stop before sunrise; hedge toward the nearest weather; Jenny Lake now 5 h) | **Tested on 76 past weeks, three checkers agree (6 Dec ~2:30 PM ET). Your call.** (1) Count each place once (the confirmed bug) + nothing rated A / B / C before sunrise, Jenny Lake may start at first light: GOD and S unchanged, about 0.2 more good shots a week, 25 weeks better / 9 worse, A / B / C stops before sunrise 130 days -> 0, no rule break, light on the server. My pick. (2) The hedge on top: no gain over the weeks; the measured one is neutral, the steeper one costs about a quarter good shot a week (Taggart & Bradley dropped in 10 more weeks). On this week it does use the clear Sunday harder (Jenny Lake + both roadside GOD places, barns Monday instead of Tuesday). (3) GOD places are already got about as often as the weather allows: the barns were missed in 16 weeks and in 15 of them they never had a clear spell inside the ski-rental window. (4) 'Photos first' as new planning rules: dropped (lost the barns in 3-4 more weeks, too heavy for the server). **You (6 Dec): why Jenny Lake over the barns on a 9 day; treat the ski outings and photo places the same.** Found: the barns were never an option for a day (only ski outings are), T assumed it could do them later. Tested (76 weeks, three checkers agree, 6 Dec evening): making the barns a day option gains nothing. The barns were got in 60 of 76 weeks before and 59 with it; the 16 weeks without them are the same either way (no clear spell inside the snowshoe-rental window). It lost one week (21 Dec 2024: picked Jenny Lake on the only clear morning). Other tiers a tie. Gauntlet: 24 scenarios, no real rule break. **Fix tested 6 Dec night (76 weeks, three checkers agree):** #1 (count once, no A/B/C before sunrise) + #3 (tomorrow's options built from what's still wanted, incl. the best day holding every GOD; a clear-day GOD first). Clear days in the snowshoe window: the barns are never skipped any more (old 10-11), and come earlier in the week; GOD totals the same (weather-limited); cost Taggart & Bradley 10 fewer good weeks of 76, Swan Lake 5. About 3x the planning computer time: needs a time guard before live. Weather odds for your week: https://claude.ai/artifact/4EvX4aWjz9kK3zmFVM8bHm. **You (6 Dec night): gear all week, the barns need none.** Fixed in T on the real trip, Teton Live and the robot trip (skis / snowshoes from day 1 to the last day; Skinny Skis pickup / return no longer pinned to Wed / Sun; the stops stay on your itinerary as reminders). The earlier numbers assumed the Wed-Sun rental: rerunning today's T, #1 and #1 + #3 on 76 weeks with it. Weather odds page redone with gear all week (6 Dec ~6:25 PM ET): 7 of 10 years had a day that could hold all three GODs, 9 of 10 a 3-hour clear spell for the barns (only 2024 none), 3 of 10 (2020, 2022, 2024) no day for all three. Still to run before anything goes live: the Faroes weeks, rolled-back live tests. Nothing into live T without your OK. |

## Next

| # | Item | Status |
|---|------|--------|
| 4a | **End-of-day review** (new, 5 Dec) | After the last stop or a 'Day done' tap: walk each stop, mark Nailed / Go back for better / Missed, photos, a note; T re-plans from the marks. Before / after drawn 6 Dec: https://claude.ai/artifact/6QNDBWcp7hu7YQnu4ZFb8t. You OK'd it 6 Dec ("End of day review looks good"). Built and passed the emulator (every review check, online and offline; two small bugs it found fixed). Before / after from the real app: https://claude.ai/artifact/AiyrbthMzfWQSRwKtzAXjN. You OK'd it 6 Dec evening; sent to your TEST app (instant update). Wording of the top line to tidy in the next batch. |
| 7 | **Camera-look margin** on Teton Live | Running since the 4 Dec roll; compare on mixed mornings, then report. |
| 8a | **Re-check morning odds** after a week of the copy filter | ~10 Dec, on winter-odds days (you OK'd leaving T as is, 5 Dec). If still hopeful: bench-test an hour-of-day term. |
| 9 | **Test tool fix**: "nailed again" flag from a rounded number | Not started. Test lane only. |
| 9a | **Backup airport (Driggs) quiet since 2 Dec** | Not started. Jackson is fine; Driggs is only the fallback. |
| 9b | **Which app you carry on the trip** (you) | By 21 Dec. Everything since 16 Nov is TEST-app only. |
| 9b2 | **Two park calls** (you, weekdays; not done yet) | Ranger 307-739-3399: Signal Mountain / Colter Bay lots plowed, Taggart trails open for skiing. Teton County Parks 307-733-5056: Emily Stevens lot plowed, levee groomed. |
| 9c | **Call the park road line 307-739-3682** (you) | Mid-December, then the night before each ski day. |
| 10 | **Pre-trip readiness check** | Week of 21 Dec. |
| 11 | **The real trip** | 29 Dec - 4 Jan. Watchdogs set; T plans each evening from 28 Dec. |

## Decision needed (you)

**Light tie-break: turn it off on every trip?** (test you OK'd 5 Dec; 76 Teton weeks, three checkers agree, 6 Dec ~7 PM ET.) Off vs on, a week: GOD the same (+0.03 +/- 0.03; all three GODs 57 vs 59 weeks, within noise), S the same, A +0.26 good shots, all good shots +0.32 +/- 0.13, sunrise / sunset good shots +1.4; on mostly adds midday repeat visits to places already shot. No rule breaks. My pick: off, every trip. Then the Faroes weeks and the clear-day fix rerun with it off before anything goes live.

### Item 6 explained

What happens today: "Use T's plan" applies T's whole week to your itinerary. Any rated stop T's week leaves out is
set aside (taken off its day). That's how Taggart & Bradley disappeared from Teton Live twice.

What the held fix did: leave a skipped rated stop on its day, so T can still use it in a later re-plan. Tested on
Teton Live (rolled back after): Taggart stayed on Tue at 6:30 AM, rated B, nothing lost. Two side effects:

1. **Leave-motel time follows the skipped stop.** Accept sets "Leave motel" from the first stop on the day. Taggart
   (6:30 AM) is first, so it says leave at 6:01 AM, though T's first real stop is Swan Lake at 7:45 AM.
2. **A clash warning.** Taggart runs 6:30 AM to 1:10 PM, over the top of T's Tuesday stops, so Accept lists it as a
   clash, even though T isn't planning it that day.

Ways to fix it:

- **Option 1 (my pick): skipped stops are ignored for times.** Leave-motel and back-at-motel times follow T's
  planned stops only; a skipped stop keeps its own time, shows faded ("T skips this"), and isn't counted as a clash.
  Smallest change, nothing else moves.
- **Option 2: move skipped stops to the end of the day**, after T's stops, keeping their time label. Times stay
  right, but the day list gets out of clock order.
- **Option 3: a "wanted, not today" list.** Skipped stops leave the day but stay rated in a list T plans from.
  Cleanest picture, but a bigger change to the app and to T.

## Later (parked)

- Look-around leftovers: "Not in T's week" lists could show each place's best %; old Planner screens and the main
  app's stop section still show words (left on purpose).
- Stops page "Best: Sat · 72%": every place shares one sky, so "best day" is mostly T's pick for that place. Wording may
  need a rethink.
- App walk-through, next sweep: `docs/tests/app_sense_tour/PARKED.md`.
- Trip note, Moulton barn (park, 1 Dec): most construction fencing gone; reach the viewing area over a bridge near the entrance; stay inside the lowered rope fence.
- Jenny Lake never fits a day after a 9 AM start (sleep-in days only).
- Teton shot questions: Bradley Lake 'east shore' is a map guess; one uncropped 4x5 scan with the lens noted settles the 3D frame size.
- Turn off the old comparison planners (after the trip).
- Watch on your phone: Jenny Lake 3D with the split map (froze on the emulator sometimes; if it hangs, I undo the split view); about 1 in 4 no-signal starts flashed "Not planned yet" for a second.
- Faroes Live: stop weather not refreshing on most days (Teton fine).
- Places page + Itinerary page (the app redesign), after the Teton trip.
- 3D view: tidy the look.
- Ideal light / sunrise-sunset per shot (parked 19 Nov).
- Faroes items (Teton only for now): shot review (22 doubtful), shots off your AllTrails routes, clear-day hold for hikes, days 8-15 forecast, spring cameras + cloud rule + Climbers' Ranch camera, book the boat trips and send their times, days 8-15 forecast, spring camera reading.

| - | **Two things the emulator found** (6 Dec, not from the Wanted change) | 1. A moved stop shows two numbers for your time: Details 47% (your start) vs stop page 59% (best of your stay), Shane Cabins Mon 7 Dec. 2. Robot trip: T's week once left Jenny Lake (S) out (server check). Look into later. |