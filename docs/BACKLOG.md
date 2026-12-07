# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Sun 6 Dec 2026, evening ET.
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being worked on

| # | Item | Status |
|---|------|--------|
| 0 | **T builds the day around photos, not the ski outing** (you, 6 Dec; no stop before sunrise; hedge toward the nearest weather; Jenny Lake now 5 h) | **Tested on 76 past weeks, three checkers agree (6 Dec ~2:30 PM ET). Your call.** (1) Count each place once (the confirmed bug) + nothing rated A / B / C before sunrise, Jenny Lake may start at first light: GOD and S unchanged, about 0.2 more good shots a week, 25 weeks better / 9 worse, A / B / C stops before sunrise 130 days -> 0, no rule break, light on the server. My pick. (2) The hedge on top: no gain over the weeks; the measured one is neutral, the steeper one costs about a quarter good shot a week (Taggart & Bradley dropped in 10 more weeks). On this week it does use the clear Sunday harder (Jenny Lake + both roadside GOD places, barns Monday instead of Tuesday). (3) GOD places are already got about as often as the weather allows: the barns were missed in 16 weeks and in 15 of them they never had a clear spell inside the ski-rental window. (4) 'Photos first' as new planning rules: dropped (lost the barns in 3-4 more weeks, too heavy for the server). **You (6 Dec): why Jenny Lake over the barns on a 9 day; treat the ski outings and photo places the same.** Found: the barns were never an option for a day (only ski outings are), T assumed it could do them later. Tested (76 weeks, three checkers agree, 6 Dec evening): making the barns a day option gains nothing. The barns were got in 60 of 76 weeks before and 59 with it; the 16 weeks without them are the same either way (no clear spell inside the snowshoe-rental window). It lost one week (21 Dec 2024: picked Jenny Lake on the only clear morning). Other tiers a tie. Gauntlet: 24 scenarios, no real rule break. **Fix tested 6 Dec night (76 weeks, three checkers agree):** #1 (count once, no A/B/C before sunrise) + #3 (tomorrow's options built from what's still wanted, incl. the best day holding every GOD; a clear-day GOD first). Clear days in the snowshoe window: the barns are never skipped any more (old 10-11), and come earlier in the week; GOD totals the same (weather-limited); cost Taggart & Bradley 10 fewer good weeks of 76, Swan Lake 5. About 3x the planning computer time: needs a time guard before live. Weather odds for your week: https://claude.ai/artifact/4EvX4aWjz9kK3zmFVM8bHm. **You (6 Dec night): gear all week, the barns need none.** Fixed in T on the real trip, Teton Live and the robot trip (skis / snowshoes from day 1 to the last day; Skinny Skis pickup / return no longer pinned to Wed / Sun; the stops stay on your itinerary as reminders). The earlier numbers assumed the Wed-Sun rental: rerunning today's T, #1 and #1 + #3 on 76 weeks with it. Weather odds page redone with gear all week (6 Dec ~6:25 PM ET): 7 of 10 years had a day that could hold all three GODs, 9 of 10 a 3-hour clear spell for the barns (only 2024 none), 3 of 10 (2020, 2022, 2024) no day for all three. Live version prepared (6 Dec ~7 PM ET, branch claude/clear-day-live, NOT deployed): the lab planner with every new switch off, the live-only parts kept, and a cap on the extra planning time; checking now that with the switches off it plans exactly like today's T (12 weeks, eqA_live vs eqB_cand). Still to run before anything goes live: the Faroes weeks, rolled-back live tests. Nothing into live T without your OK. |

## Next

| # | Item | Status |
|---|------|--------|
| 4a | **End-of-day review** (new, 5 Dec) | After the last stop or a 'Day done' tap: walk each stop, mark Nailed / Go back for better / Missed, photos, a note; T re-plans from the marks. Before / after drawn 6 Dec: https://claude.ai/artifact/6QNDBWcp7hu7YQnu4ZFb8t. You OK'd it 6 Dec ("End of day review looks good"). Built and passed the emulator (every review check, online and offline; two small bugs it found fixed). Before / after from the real app: https://claude.ai/artifact/AiyrbthMzfWQSRwKtzAXjN. You OK'd it 6 Dec evening; sent to your TEST app (instant update). Wording of the top line to tidy in the next batch. |
| 7 | **Camera-look margin** on Teton Live | Running since the 4 Dec roll; compare on mixed mornings, then report. |
| 9b2 | **Two park calls** (you, weekdays; not done yet) | Ranger 307-739-3399: Signal Mountain / Colter Bay lots plowed, Taggart trails open for skiing. Teton County Parks 307-733-5056: Emily Stevens lot plowed, levee groomed. |
| 9c | **Call the park road line 307-739-3682** (you) | Mid-December, then the night before each ski day. |

## Decision needed (you)

**Light tie-break: the retest changed my pick, keep it ON?** (7 Dec ~2 AM ET; you said yes to off 6 Dec with "test it before"; nothing switched.) With gear all week (three checkers agree): off keeps GOD shots the same on average but loses weeks with all three GODs (today's T 60 -> 55; with the clear-day fix 65 -> 62; 9 weeks lose one vs 2 gain across all tests, about a 6% chance it's noise). The lost one is almost always the barns (off chases sunrise and leaves them for a later morning that turns hidden). With the fix, off also skips a GOD on clear days more (49 vs 35 chances). Off gives about 0.13 more S and 0.25 more good shots a week. My pick: keep it on.

**The clear-day fix (#1 + #3): put it in T once the last checks pass?** (7 Dec ~12:30 AM ET; 76 weeks with gear all week, three checkers agree.) GOD places shot +0.17 a week, never worse in any week (9 better, 0 worse); all three GODs 65 vs 60 weeks. A not-yet-shot GOD left off a clear day: 49% -> 18% of chances (barns 74 -> 27 days, Snake River 39 -> 3, Glacier View 22 -> 4; the barns left-offs are now almost all arrival afternoons). Cost: B -0.25 good shots a week, about 2/3 place fewer a week (Taggart & Bradley good 40 -> 30 weeks, Swan Lake 43 -> 34). No rule breaks. Last checks: with the tie-break off, the planning-time cap, the live version vs today's T with the switches off, Faroes weeks, rolled-back live tests. My pick: yes.

## Later (parked)

- Look-around leftovers: "Not in T's week" lists could show each place's best %; old Planner screens and the main
  app's stop section still show words (left on purpose).
- Stops page "Best: Sat · 72%": every place shares one sky, so "best day" is mostly T's pick for that place. Wording may
  need a rethink.
- App walk-through, next sweep: `docs/tests/app_sense_tour/PARKED.md`.
- Jenny Lake never fits a day after a 9 AM start (sleep-in days only).
- Turn off the old comparison planners (after the trip).
- Faroes Live: stop weather not refreshing on most days (Teton fine).
- Places page + Itinerary page (the app redesign), after the Teton trip.
- Ideal light / sunrise-sunset per shot (parked 19 Nov).
- Faroes items (Teton only for now): shot review (22 doubtful), shots off your AllTrails routes, clear-day hold for hikes, days 8-15 forecast, spring cameras + cloud rule + Climbers' Ranch camera, book the boat trips and send their times, days 8-15 forecast, spring camera reading.

| - | **Two things the emulator found** (6 Dec, not from the Wanted change) | 1. A moved stop shows two numbers for your time: Details 47% (your start) vs stop page 59% (best of your stay), Shane Cabins Mon 7 Dec. 2. Robot trip: T's week once left Jenny Lake (S) out (server check). Look into later. |