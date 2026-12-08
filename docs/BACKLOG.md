# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Mon 7 Dec 2026, evening ET. Every item has a fixed number (#1, #2 ...), the same as on the backlog page; numbers never change, new items get the next one (#41 on).
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on

| # | Item | Status |
|---|------|--------|
| #41 | **Tell T note can be read twice on a dropped connection** (emulator, 7 Dec) | The app sends once; the phone's network layer resends when the connection drops mid-send (function logs: two full t-notes calls, one gateway entry). Phil's current app can do it too. Fix: t-notes ignores a repeat (request key + table `t_notes_reqs`), needs a t-notes deploy. Building (Phil: "Go", 7 Dec ~8:50 PM ET): server only, t-notes answers a repeat of the same request (3 min) with the first note; tested on a t-notes-test copy, then live. |

Shipped 7 Dec evening: #1 T fix + A (live in T 6:55 PM ET), #2 bug hunt round 2 fixes, #3 weather grid stop tap, #4 review top line, #5 score check (TEST app ~8:45 PM ET; solver-actions mark time deployed, sha 2d12971c = repo).

| # | Item | Status |
|---|------|--------|

## Next

| # | Item | Status |
|---|------|--------|
| #6 | **Camera-look margin** on Teton Live | Running since the 4 Dec roll; compare on mixed mornings, then report. |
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

| #18 | **Two things the emulator found** (6 Dec, not from the Wanted change) | 1. A moved stop shows two numbers for your time: Details 47% (your start) vs stop page 59% (best of your stay), Shane Cabins Mon 7 Dec. 2. Robot trip: T's week once left Jenny Lake (S) out (server check). Look into later. |