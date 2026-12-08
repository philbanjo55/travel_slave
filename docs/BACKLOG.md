# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Mon 7 Dec 2026, evening ET. Every item has a fixed number (#1, #2 ...), the same as on the backlog page; numbers never change, new items get the next one (#41 on).
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on

| # | Item | Status |
|---|------|--------|
| #1 | **T builds the day around photos, not the ski outing** | **DONE 7 Dec ~7:30 PM ET.** Live on every trip since 6:55 PM ET (version BR = fix + A, B left out; solver-replay b67a557d = repo). First plan (Teton Live re-plan 6:57 PM ET): no A/B/C stop before sunrise, barns Tue 12:45, Jenny Lake Wed 7:15. Snake River (GOD) out of the week as before (marked Go back 6 Dec). Undo: `select planner_t_all('{"version": "BQ"}'::jsonb, array['mc_dedupe','sunrise_start','sunrise_outing_min','god_now','dyn_cands','god_now_min'])`. |

## Next

| # | Item | Status |
|---|------|--------|
| #4 | **End-of-day review: top line** (left from 6 Dec) | Fixed ~4:20 PM ET 7 Dec (claude/batch-1207 e15e8f9): 'T is re-planning … from your marks…' while the later days plan, 'T re-planned …' only when done, 'T has not re-planned yet: tap Re-plan' on failure. Same build as #2, #3, #5: emulator, before / after, your OK. |
| #2 | **Bug hunt, round 2** (you, 7 Dec: 'Did you do more bug bashing') | You said yes (7 Dec). All 7 fixed (~4 PM ET, claude/bug-hunt2-fixes 300f4a0), logic tests pass; joined with #5 into one build (claude/batch-1207). Next: independent review, emulator checks, one emulator run, before / after, your OK. Still your call: day card 70% beside 'T 8:30 AM' (my pick: 'T 8:30 AM · 42%'). |
| #5 | **Score check: did T's number hold up?** (you, 7 Dec; mockup https://claude.ai/artifact/6vtbbKnXafyGy6jNV3Ew1m, you: 'fine') | Building on a branch (~2:20 PM ET): ✓ / ✕ on past weather-grid cells (valley cameras vs Idaho side said plainly), a 'T's record' box, one line per stop in the end-of-day review. Display only, T unchanged. Then emulator and a before / after from the app. |
| #3 | **Weather grid: tap a stop's name to open it** (you, 7 Dec) | Built on a branch (claude/grid-stop-tap); goes through the emulator with the next batch. |
| #41 | **Tell T note can be read twice on a dropped connection** (emulator, 7 Dec) | The app sends once; the phone's network layer resends when the connection drops mid-send (function logs: two full t-notes calls, one gateway entry). Phil's current app can do it too. Fix: t-notes ignores a repeat (request key + table `t_notes_reqs`), needs a t-notes deploy. Next, after the app batch ships. |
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