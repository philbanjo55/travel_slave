# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Fri 4 Dec 2026, ~10:25 PM ET. This is the one list (the old Planner Tracker is history). The live page: https://claude.ai/artifact/VkQUAzvQkHiBLKsWkonQKH Times are US Eastern.
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on

| # | Item | Status |
|---|------|--------|
| 1 | **Look-around fixes** (numbers instead of words in 9 places) + **green box = the day you opened** | On your TEST app since ~9 PM. Emulator running (no-signal part passed, 5 parts still going). Anything it breaks gets undone. |
| 2 | **White "T 3:00 PM" tag** on T's days (option A) | On your TEST app since ~10 PM. Emulator next. |
| 3 | **Before / after page** for tonight's app changes | After both emulator runs. |
| 4a | **Nightly review of the practice trips** | Every night 7:41 PM ET, pings your phone. |
| 4 | **Why morning odds run hopeful** | Working on it. Lead: odds learned from the high cameras; valley cameras see the peaks less in the morning. Then three independent checks, then to you. |

## Next

| # | Item | Status |
|---|------|--------|
| 5 | **Light tie-break off on every trip: bench test** | Not started (you said yes). |
| 5a | **Two shots inside the winter closure** (we'll go through it together) | Park said no entry to the Snake River floodplain 15 Dec - 1 Apr; S10 (Snake River 'Grand (your photo)') and B2 (Blacktail 'river foreground') stand inside it. |
| 6 | **Accept never removes a rated stop** (held, off) | Needs your pick (see below). Until then, don't tap "Use T's plan" on Teton Live. |
| 7 | **Camera-look margin** on Teton Live | Running since the 4 Dec roll; compare on mixed mornings, then report. |
| 8 | **Re-plan before dawn**, first real check | Scheduled, Sat 5 Dec ~7:30 AM. |
| 8a | **Re-check morning odds** after a week of the copy filter | ~10 Dec. |
| 9 | **Test tool fix**: "nailed again" flag from a rounded number | Not started. Test lane only. |
| 9a | **Backup airport (Driggs) quiet since 2 Dec** | Not started. Jackson is fine; Driggs is only the fallback. |
| 9b | **Which app you carry on the trip** (you) | By 21 Dec. Everything since 16 Nov is TEST-app only. |
| 9c | **Call the park road line 307-739-3682** (you) | Mid-December, then the night before each ski day. |
| 10 | **Pre-trip readiness check** | Week of 21 Dec. |
| 11 | **The real trip** | 29 Dec - 4 Jan. Watchdogs set; T plans each evening from 28 Dec. |

## Decision needed (you)

| # | Item |
|---|------|
| A | **How Accept should treat a rated stop T skips** (item 6). See below. |
| C | Did you make the 23 Nov calls? Ranger 307-739-3399 (Signal Mountain / Colter Bay lots plowed, Taggart trails open for skiing); Teton County Parks 307-733-5056 (Emily Stevens lot plowed, levee groomed). |
| B | Optional: Emily's Pond to Wednesday morning (frees Tuesday sunrise, 87%, for a GOD). One Tell T note does it. |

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
