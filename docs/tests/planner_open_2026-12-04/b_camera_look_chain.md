# (b) The camera look does not re-plan the later days

Investigation 4 Dec 2026. Nothing deployed, applied or switched. Patch (not applied): `b_camera_look_chain.patch` (next to this file).

## 1. Plain words

- **What Phil sees:** about 8:56 AM T changes today's plan after reading the cameras. The later days stay as they were until the 10:30 AM weather refresh (about 1.5 h later).
- **Why:** when Phil taps Re-plan, T re-plans today and then the later days right away. The automatic camera re-plan only does the first part.
- **What goes wrong in that 1.5 h:** the week still counts on what the dawn plan expected today. Say the cameras make a GOD place unlikely today: the later days still treat it as shot today, so it can be on no day. If Phil taps Use T's plan in that window, he gets today's new plan with the old later days.
- **Fix:** after the camera re-plan, and after the dawn re-plan, start the same later-days re-plan a Re-plan tap starts. It sits behind a switch that is off by default. Before it goes into T, Phil has to OK it.

## 2. Evidence

**Code (proved).** `supabase/functions/solver-replay/index.ts` (deployed = repo):
- Re-plan now path: publishes 'now', then at lines 2479-2482 `if (cfg.one_pass && !lab) db.rpc('planner_t_rest', ...)`. This is the only place in solver-replay that chains a rest-of-trip draft.
- Dawn step: line 2919, `publish('morning')` + `saveToday` + `return save('morning')`. No `planner_t_rest`.
- Camera look ('early'): lines 3047-3048, `publish('early')` + `saveToday`, then `return record(...)`. No `planner_t_rest`.
- On the database side, only these functions call `planner_t_rest` / `planner_t_replan`: `planner_t_replan_one` (the app button), `planner_t_note_replan` (Tell T), `planner_t_week` (nightly cron 04:23 UTC), `replay_live_refresh_tick` (forecast refresh, `after = 'week'`), `t_checks`, and the lab helpers. No trigger does. So after the dawn and camera steps, the next draft comes from the next scheduled refresh slot: 04:30 / 07:30 / 10:30 / 13:30 / 16:30 trip time (`replay_live_refresh` rows on 2 Dec: slots 11:30, 14:30, 17:30, 20:30, 23:30 UTC, all `after = 'week'`).

**Live history, Teton Live (`...0003`), proved.** Camera look published at 15:56 UTC (8:56 AM MST) every day. The next `draft_T` was:

| day | dawn 'morning' | draft seeded from | camera 'early' | next draft (seeded from) | gap |
|---|---|---|---|---|---|
| 29 Nov | 14:14 | 11199 14:31 (morning), then Re-plan nows | 15:56 | 11582 17:32 (early) | 96 min |
| 30 Nov | 14:15 | 12133 14:31 (morning) | 15:56 | 12136 17:31 (early) | 95 min |
| 1 Dec | 14:16 | 13288 14:33 (morning) | 15:56 | 13314 17:31 (early) | 95 min |
| 2 Dec | 14:20 | 13898 14:33 (morning) | 15:56 | 14132 17:33 (early) | 97 min |
| 28 Nov | 14:23 | none (scheduled refresh did not exist yet) | 15:56 | 10741 20:49 (Phil's Re-plan) | 4 h 53 min |

(3 Dec was the round's last day, so there were no later days.) Every early-seeded draft in the list starts at :31-:34 past 17 UTC, which is the 10:30 refresh. None is near 15:56. The robot trip runs the same steps at the same times.

**Did the camera look change what the week starts from? Proved for 3 of 8 days.** The week draft starts from `planner_t_rest_seed(trip, today, at)`: today's still-ahead visits with p_good >= 0.5 count as shot today. I compared the seed just before and just after each camera look (Teton Live, `p_at` = early + 1 min):
- **28 Nov:** before = Glacier View, Snake River Overlook (GOD), Cunningham Cabin (S). After = Glacier View only. So for 5 h the week counted Snake River and Cunningham as shot today, while T's own camera re-plan put them under 50%.
- **29 Nov:** Snake River Overlook (counted by the 15:18 Re-plan now) was no longer expected after the camera look. The week shown 15:21-17:32 (draft 11281) had Snake River on Thu 3 Dec only. The 17:31 draft also put it on Mon 30 Nov. That draft also had a new forecast, so this is consistent with the gap but not proved to be caused by it.
- **1 Dec:** the reverse. Snake River and Jenny Lake became expected-good today, while the week still had them on later days. The later days at 14:33 and 17:31 were the same, so there was no visible harm.
- 26, 27, 30 Nov and 2, 3 Dec: no change in the seed.

The camera look dropped no place from today's plan in 9 days. It only added places: Willow Flats 29 and 30 Nov, Elk Ranch 3 Dec, and on 25 Nov Oxbow for Chapel. So the main risk is the seed flip, where a place becomes "not expected today", rather than a dropped stop.

**Week audit / t_check_log in the windows 15:56-17:31.** There were `not_in_week` flags (Teton Live 29 Nov, 30 Nov, 2 Dec, including the Moulton barns GOD on 2 Dec). But they stayed after the 17:31 draft too, so they come from other causes, mainly the week-audit bug fixed 3 Dec. I found **no flag that only the gap caused.** Not proved either way: the hourly check runs at :23, so it sees each window only once.

## 3. Root cause

One-pass (v102) was wired into the Re-plan now path only. The dawn and camera-look steps publish today's re-plan and stop. The later days are rebuilt only by the next forecast refresh (`replay_live_refresh_tick` -> `planner_t_replan` -> `planner_t_week` -> `planner_t_rest`), or by Phil's tap. CLAUDE.md ("One-pass Re-plan live") says "every Re-plan now ... and the camera look go straight on to a rest-of-trip draft". **The camera-look half of that is not true in the code.**

**Real trip, projection (not proved).** On 29 Dec - 4 Jan, `replay_look_at` = 7:25 AM MST (3 Dec: 7:07). The dawn plan has published 14-21 min after the look (2 Dec 7:20 vs look 7:06; 3 Dec 7:28 vs 7:07). That puts it at about 7:40-7:46 AM, just after the 7:30 refresh's draft (done ~7:33). So on the real trip the 7:30 draft would start from the evening plan, and the dawn re-plan's changes reach the later days only at 10:30, or at 8:56 with this fix. That is why the patch chains both steps.

## 4. Proposed smallest fix and tests

**Patch** (`b_camera_look_chain.patch`, solver-replay only, about 12 lines):
- Add a helper `chainRest()` that calls `planner_t_rest(trip, now)`. It is the same call the Re-plan now path makes.
- Call it after the dawn step's publish (line 2919) and after the camera look's publish (line 3047). The camera look also stores the result in `stats.mr.rest`.
- Guard: run config `early_rest` AND `one_pass === true`, live publish runs only. Never on lab runs, drafts, what-if runs or the bench.
- An error is recorded, never thrown.
- Off (no `early_rest`) = the code paths are exactly as today.
- Switch on for every trip with `select planner_t_all('{"early_rest": true}'::jsonb, array[]::text[])` (parity rule). Undo with `planner_t_all('{}'::jsonb, array['early_rest'])`.

**Tests done:**
1. `deno check` of the patched file. Only one error, and it is the same one the unpatched file has (index.ts:2495 `'st' is possibly 'null'`): the patch adds no type error.
2. A rolled-back block on the robot trip calls `planner_t_rest('...0004', now())`, as the patch would. Result: new draft run, chained (state 'planning'), seeded from the newest plan of today ('night' fbca07e7, since the dawn step had not run yet at 12:23 UTC), its call queued in the same transaction. Then an exception rolled everything back: run 14435 does not exist afterwards, max id 14434. This proves the database side behaves as the patch expects.
3. Seed before / after the camera look, from history (section 2). This proves the draft would start from a different state on 28 Nov, 29 Nov and 1 Dec.

**Not done (needs Phil's OK or writes outside a rolled-back block):** a live or local run of the patched function. The drafts publish to `solver_runs`, and the brief allows no writes except rolled-back ones.

**Suggested proof once OK'd:**
- Deploy with the switch off, and check the sha against the repo.
- Turn on `early_rest` for the robot trip's live run only, as a test, then roll back to parity.
- At the next 8:50 AM camera look, check that a `draft_T` with `rest_of.step = 'early'` is made within ~1 min of the early publish, and finishes in under ~90 s.
- Then switch it on with `planner_t_all`.

**What Phil would see change:**
- About 9 AM, right after the camera re-plan, the planning strip shows T planning the later days for ~30-80 s.
- The week tiles and Use T's plan then match today's camera plan at once, instead of at 10:30.
- Same around 7:40 AM after the dawn re-plan.

## 5. Risk, and the real trip

- **CPU:** two extra drafts a day per live trip. They are chained, about 20-80 s on the edge function each, and fewer on the real trip since it has fewer days left. Week drafts are not sent to `t-review` (its queue only takes evening / morning / camera plans), so no Claude cost.
- **Overlap with a refresh:** if a scheduled refresh is downloading when the chain fires, `planner_t_rest` holds the draft and releases it after the builds (`v_hold`). The refresh's own `planner_t_replan` then reuses that running draft instead of making a second one. If the refresh's draft is already running, `planner_t_rest` stops it and starts the new one, which only wastes CPU. A Re-plan tap during the chained draft stops it in the same way.
- **Evening plan:** not touched. The chain fires only in the morning steps, and the dawn step on the last day finds no later days ('no days after today').
- **Wrong seed:** same rules as a Re-plan now. A still-ahead visit counts as shot today only at p_good >= 0.5.
- **Real trip 29 Dec - 4 Jan:** this matters. `one_pass`, `chain_nights`, `refresh` and `early` are all on for Grand Teton Winter 2026 (`...2754`). Without the fix, every morning from about 7:40 AM to 10:30 AM, the week and Accept can disagree with today's re-plan. The worst case is like 28 Nov: a GOD or S place counted as shot today and left off the later days, until the refresh or a tap. Phil's own Re-plan tap already avoids it.
- **What is proved vs suspected:**
  - Proved: the gap in code, and its length every day.
  - Proved for 28 Nov / 29 Nov / 1 Dec: the seed flips.
  - Not proved: that a place was actually left on no day, or that Phil acted on a wrong week. No log shows it.
