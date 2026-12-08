# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Mon 7 Dec 2026, evening ET. Every item has a fixed number (#1, #2 ...), the same as on the backlog page; numbers never change, new items get the next one (#41 on).
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on

| # | Item | Status |
|---|------|--------|
| #18 | **Things the emulator found** | Testing both Jenny Lake fixes (you: Yes, 8 Dec), test lane only; replay of this morning's plan: fix 1 puts Jenny Lake Wed 9:15 AM, fix 2 Thu 7:15 AM, both off = today's plan exactly; past-week tests running (76 weeks x 4 arms, `jf0_off` / `jf1_guard` / `jf2_last` / `jf3_bothb`): 1. a GOD place already on today's plan can't beat the last chance at a never-shot S place; 2. a once-only outing on its last chance goes first in the day's list and T keeps searching until the day is really full. Then the full kit + 3 checkers; nothing into T without your OK. Skis: you keep them the whole trip (8 Dec), so T's all-week ski window is right. Shane Cabins two numbers = not a bug; robot test = two test misses + one wording clash. |
| #44 | **Go through every stuck camera and find out why** | Causes confirmed (3 checkers), your call on 3 fixes: resort Summit / Rendezvous down at the resort; Moran stream black, East Gros Ventre Butte froze 2-4 Dec (fine now); Dornan's moved to SeeJH's own server, off since 7 Dec 4:56 PM; our clock check threw away 16 good pictures in 3 weeks (4 with peaks out) by misreading 12-hour PM times and MM/DD dates; overnight freezes slip through on the first morning picture (no vote affected). Fixes: A read the clock right, B compare with the last picture whatever its age, C Dornan's from SeeJH's own still. |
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
