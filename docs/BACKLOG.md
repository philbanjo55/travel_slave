# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Sat 5 Dec 2026, ~12:40 PM ET.
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on

| # | Item | Status |
|---|------|--------|
| 0 | **T builds the day around photos, not the ski outing** (you, 6 Dec; no stop before sunrise; Jenny Lake now 5 h) | First bench done (76 weeks, 6 Dec ~11 AM ET), second round running. Cause confirmed by three checkers: T counted a place with several entries (Snake River, Glacier View) once per entry when comparing days. **Count each place once:** GOD and S unchanged, A +0.18 a week, good shots +0.28, 23 weeks better / 6 worse: a clean small win. **Sunrise rule:** A / B / C stops before sunrise 169 days -> 0 (Emily's Pond before sunrise 48 -> 0). **Photos first, round 1:** a C / B outing on the week's clearest day 18 -> 7, same place twice 48 -> 29 days, long mid-day waits 88 -> 59 days; but the barns were got in 3 fewer weeks (it saved them for a later day that turned grey while Jenny Lake / Taggart took the clear days) and Jenny Lake lost its first-light start on the ski-return morning. Also 11 of 152 weeks ran past the server's time limit (finished locally): must be made lighter before it could go live. **Round 2:** the barns taking the first good day did not help; Jenny Lake starting at first light did (never got 25 -> 21 weeks). **Deeper cause:** later days look better to T than they are (far forecasts have no rain / wind markdown, ~25% rosy; and T assumes a perfect moment everywhere on a later day), so 'save the barns for later' wins. **You (6 Dec): T should hedge, the weather closest to today takes priority.** Round 3 running: later days marked down two ways, plus your hedge (tomorrow 100%, then 90 / 80 / 70 / 65 / 60%). Then three checkers, then your call. Nothing into live T without your OK. |

## Next

| # | Item | Status |
|---|------|--------|
| 4a | **End-of-day review** (new, 5 Dec) | After the last stop or a 'Day done' tap: walk each stop, mark Nailed / Go back for better / Missed, photos, a note; T re-plans from the marks. Before / after drawn 6 Dec: https://claude.ai/artifact/6QNDBWcp7hu7YQnu4ZFb8t. You OK'd it 6 Dec ("End of day review looks good"). Being built on a side branch; then the emulator, then your TEST app. |
| 5 | **Light tie-break off on every trip: bench test** | Running since 5 Dec ~9:30 PM ET: on vs off, 76 Teton weeks, graded per place; Faroes pair re-graded per place. Report only. |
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

Nothing right now.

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