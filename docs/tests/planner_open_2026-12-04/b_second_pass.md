# Second pass (independent): do the dawn / camera re-plans re-plan the later days? — 4 Dec 2026

Investigation only. Nothing committed, deployed, applied or changed. I did not read `b_camera_look_chain.md` or the patch.

## 1. Plain words

- When T changes today's plan by itself at dawn or after the first camera pictures, the later days are **not** re-planned then. They wait for the next scheduled weather refresh (10:30 AM Jackson time).
- Until then the later days still assume today's **old** plan. If the camera look drops a top place from today, the later days can still treat it as "shot today" and leave it out. This happened on 29 Nov: Snake River Overlook (GOD) left Mon to Wed for about 1.5 hours. It was never left out of every day.
- On the real trip it is worse for the dawn re-plan. Sunrise is later then, so the dawn re-plan lands just after the 7:30 refresh and misses it. Later days stay stale from about 7:40 to 10:30 AM.
- Fix: after a dawn or camera re-plan, start the same rest-of-trip re-plan that a Re-plan tap starts. It adds 2 drafts a day per trip, about 30 s each.

## 2. Evidence

### 2a. Code (proven)

- `supabase/functions/solver-replay/index.ts:2474-2482`: only the Re-plan now path (`body.now`) calls `planner_t_rest` after it publishes (`if (cfg.one_pass && !lab)`).
- Dawn re-plan: `index.ts:2917-2918` calls `publish('morning', ...)` + `saveToday` and then returns. It does not call `planner_t_rest`.
- Camera re-plan: `index.ts:3047-3048` calls `publish('early' ...)` + `saveToday`, and then calls `record(...)`. It does not call `planner_t_rest`.
- No SQL trigger starts a draft from these steps. The only triggers on `replay_runs` are `t_checks_after_draft` and `t_week_audit_after_draft`, and `solver_runs` / `solver_plans` / `replay_run_state` / `replay_run_days` have none.
- In SQL, `planner_t_rest` is called only by:
  - `planner_t_week`: the nightly cron 04:23 UTC, and `planner_t_replan`.
  - `planner_t_replan`: the app's Re-plan, and `replay_live_refresh_tick` when a refresh with `after = 'week'` ends.
  - `lab_*` and `t_checks`.
  - `replay_run_tick` calls none of them.
- `replay_live_refresh_tick` opens a scheduled slot every 180 min from 04:30 trip time while tomorrow is a trip day and the time is before 19:30. For Teton the slots are 04:30, 07:30, 10:30, 13:30 and 16:30 MST (`v_h` = 180 when there are 30 downloads or fewer). Each slot ends in `planner_t_replan`, then `planner_t_week`, then `planner_t_rest`.
- `planner_t_rest_seed(trip, date, at, asof)` seeds the draft from the newest T plan for today (step night / morning / early / now, made at or before the draft). Each visit still ahead with `p_good >= 0.5` counts as **shot at its expected value** and as seen.
  - So the dawn or camera plan is reflected only by the next draft after it.
  - The seed is the only way today's plan reaches the later days. The forecast builds do not change at a dawn or camera look.
- The app (`src/services/planner.ts:192-212`, `fetchDayRuns` + `latestByDay`) shows, for each later day, the newest T run for that date, which is the newest week draft.
- Every live trip has the same switches, the real trip included: `one_pass` true, `refresh` true, `early` true, `chain_nights` true, `stagger_min` 6 on all live runs (14428, 14430, 3916, 3920).

### 2b. Live history, Teton Live, 23 Nov – 3 Dec (proven)

Publish times (`solver_runs`, `params.planner = 'T'`):

- **night** at 03:45 UTC.
- **morning** at 14:10–14:28 UTC (7:10–7:28 AM MST).
- **early** at 15:56 UTC (8:56 AM MST) every day.

Draft starts (`replay_runs` `draft_T`; `rest_of.step` = which today plan seeded it). The refresh era started 28 Nov ~22:45 UTC:

- Every day 29 Nov – 2 Dec followed the same pattern:
  - 04:23 UTC: the nightly draft.
  - 11:31 UTC (04:30 slot): seeded from `night`.
  - **14:31–14:33 UTC (07:30 slot): seeded from `morning`.** The morning publish was always before it.
  - **17:31–17:33 UTC (10:30 slot): seeded from `early`.** This was the first draft after the 15:56 camera re-plan on every day.
  - 20:31 and 23:31 UTC slots.
- No draft started between 15:56 and 17:31 on any day, except Re-plan taps. On 29 Nov a tap at 15:18 came before the camera look.
- **Gap after the camera re-plan: about 1 h 35 min every day.** The gap after the dawn re-plan was 3–20 min on Teton Live, because dawn landed before the 07:30 slot in late November.

### 2c. Did it matter? (proven for the cases listed; window-limited)

I compared `planner_t_rest_seed(trip, d, ea+1min, ea−5s)` with `(…, ea+5s)` around each camera publish (`ea`). The same for dawn vs night.

Over 11 Teton Live days, the **camera** re-plan changed which places today counted as "will be shot" on 3 days:

| day | before camera look | after | effect |
|---|---|---|---|
| 28 Nov | Glacier View, Snake River Overlook (GOD), Cunningham Cabin (S) | Glacier View | GOD + S dropped from today, still "shot" in the shown later days (pre-refresh era: no draft until the 20:49 UTC tap) |
| 29 Nov | Snake River Overlook (GOD), seeded by the 15:18 tap's plan | — | GOD dropped from today, still "shot" in draft 11281 until 17:33 UTC |
| 1 Dec | — | Snake River Overlook (GOD), Jenny Lake (S, once-only) | added today; stale draft 13288 could plan them again later (the opposite direction, harmless). It did not: 2 Dec is the same in 13288 and 13314 |

The robot trip had one case too: on 28 Nov 2 of 3 places were dropped. The **dawn** re-plan changed the seed on 3 of 11 days (24, 26, 28 Nov). Those days were covered on Teton Live because dawn came before 07:30.

The concrete harm, on 29 Nov, comes from the week drafts. Snake River Overlook is GOD. Forecasts were near-identical across the three drafts: 2 Dec 0.57, 3 Dec 0.59 in all of them.

- 11199 (14:33, seed empty): Snake River on 30 Nov, 1 Dec, 2 Dec and 3 Dec.
- **11281 (15:21, seed = Snake River "shot today"): Snake River only on 3 Dec.** It was gone from 30 Nov – 2 Dec.
- 11582 (17:33, seed from the camera plan, empty): Snake River back on all 4 days.

So from 15:56 to 17:33 UTC (8:56–10:33 AM MST) the app showed:

- today: no Snake River (the camera plan dropped it);
- Mon–Wed: no Snake River (counted as shot today);
- only Thu still held it.

That is a GOD place off 3 of 4 later days for ~1.5 h. It was **not off every later day**.

The week audit (`t_week_audits`) never flagged a GOD/S place in these windows. The audit runs when a draft finishes, so it never re-checks a stale draft against a newer today. A GOD place off **every** later day is possible in principle but was not observed (suspected only). It would need the seeded value to beat every later day's improvement, for example on a second-to-last day.

### 2d. Real trip, 29 Dec – 4 Jan (America/Denver)

Times are computed with `replay_look_at` / `replay_early_at` for trip 5e247891 (read only), using `stagger_min` 6.

- **Dawn look 07:25 MST every day.** The dawn step is ready ≥ look + 6 + 5 = 07:36. It waits at most 15 min for the METAR. On Teton Live, publish came 11–26 min after the look, so expect **dawn re-plan ≈ 07:36–07:51 MST**.
- **07:30 refresh slot:** the downloads take 1–4 min (observed), so its draft starts at ~07:31–07:35, **seeded from the evening plan**. It lands before the dawn re-plan nearly every day.
- **Camera look: `replay_early_at` = 08:50, plus stagger, so ~08:56 MST** (the same 15:56 UTC as Teton Live).
- **10:30 slot draft ≈ 10:31–10:35 MST** is the first one to reflect either re-plan.

Later days are therefore stale from the dawn re-plan (~07:40) to ~10:32 (≈ 2 h 50 min), and from the camera re-plan to ~10:32 (≈ 1 h 35 min). This matters on 29 Dec – 3 Jan. On 4 Jan there are no later days.

Teton Live this week starts sliding into the same race (look 07:08 → 07:14 MST, 4–10 Dec).

## 3. Root cause

The one-pass rule ("a re-plan of today goes straight on to the rest of the trip", v102, `one_pass`) was wired only into the Re-plan now path. The automatic dawn and camera re-plans publish a new today, but no rest-of-trip draft follows. Later days change only at the next refresh slot, the nightly draft, or a tap.

The refresh slots are fixed at 04:30 + 3 h steps. They are not tied to the looks. With late-December sunrise the 07:30 slot runs before the dawn re-plan.

## 4. Smallest fix (not built, not tested live: needs Phil's OK, it is a T change)

**A (edge, mirrors the now path).** In `solver-replay/index.ts`, after `publish('morning', …)` (line 2918) and after `publish('early', …)` (line 3047), add the following when the run is live, publishing, not a draft and not lab:

```ts
if (cfg.one_pass && !lab && live && cfg.publish && !draft) {
  const { error: rErr } = await db.rpc('planner_t_rest', { p_trip: tripId, p_at: new Date().toISOString(), p_req: null });
  if (rErr) console.warn('rest after look', rErr.message);   // never fails the look step
}
```

Optionally fire it only when the seed changed. That needs a small SQL helper comparing `planner_t_rest_seed` as of just before and just after. The `changed` flag in `mr` compares names and times only, and a `p_good` crossing 0.5 can change the seed without changing the route, so the flag is not enough.

**B (SQL only, no edge deploy).** In `replay_live_refresh_tick`, per trip: if a T `morning`/`early` plan for today is newer than the newest `draft_T`'s `rest_of.at` and no draft is queued, running or held, call `planner_t_rest(trip)`. This runs on a 20 s cadence, so later days follow within about 20–60 s. It also covers a dawn re-plan that lands just after a slot.

**How to test:**

1. **Dry check (done, read only).** The seed queries above show what the draft would have been seeded with at each look.
2. **Rolled-back check on the robot trip.** Inside a block that raises: call `planner_t_rest('…0004', now())` right after its 15:56 UTC camera publish. Expect `rest_of.step = 'early'` and `seeded` = the post-look seed. `net.http_post` is not sent on rollback.
3. **Live check after Phil's OK.** On the robot trip first: next morning a `draft_T` with `rest_of.step` morning/early within ~1 min of each look. Compare with the next refresh draft. When the seed did not change, later days should be identical apart from forecast changes.

**What Phil would see:** within about a minute of the 8:56 AM camera re-plan (and the ~7:40 dawn re-plan on the real trip), the later-day tiles and plans update. A top place the cameras dropped from today shows up again on its best later day straight away, instead of after 10:30.

## 5. Risk and the real trip

**Load.**
- Two more chained drafts a day per trip, about 30–40 s each.
- At 15:56 UTC, Teton Live, the robot trip and the real trip would all start drafts together. On 29 Nov two drafts started together both died on CPU; the 40 s step reset in `replay_run_tick` now recovers that.
- With A, a draft started while a refresh is fetching is `held` and released after it, which is correct.

**Interference.**
- `planner_t_rest` stops any queued or running `draft_T` of the trip, for example one from the 07:30 slot still chaining. The new draft replaces it with a fresher seed and the newest builds.
- `t_checks` may call these drafts slow unless they are marked like the nightly ones.

**T behaviour.** Today's plan and the night plan are unchanged. Only the later days are re-planned sooner, on the same rules and builds. It is equivalent to Phil tapping Re-plan right after each look.

**Real trip.** It matters on 29 Dec – 3 Jan in the mornings. Proven: later days lag the dawn re-plan by ~2 h 50 min and the camera re-plan by ~1 h 35 min. The impact is bounded by the 10:30 slot. It needs a look that changes today's "will be shot" set, which happened on 3 of 11 days, and only bites if Phil reads or Accepts the later days in that window. A GOD place left off every later day is suspected possible, not observed.

**Proven vs suspected.**
- **Proven:** no automatic draft after dawn or camera re-plans (code + 11 days of history); the 1 h 35 min gap; the 29 Nov GOD loss on 3 of 4 later days; the real-trip timing (computed from the live functions, not yet observed).
- **Suspected:** a GOD place off all later days; the exact real-trip dawn publish time (inferred from Teton Live's 11–26 min lag).
