# Overcast cap (`ofl_cap` 0.05): test-lane kit, 13-14 Dec 2026

The change: lab run config `ofl_cap` 0.05. A forecast member with cloud >= 95% has its peaks-out chance capped at 5%,
except in the dawn / camera-look slots. The truth is not touched. Builds carry it as lead + `replay_ofl_lead(config)`
(20480 + 5 x 2621440).
Test lane only: no deploys, nothing in `planner_t_trips` or live runs, no rows removed.

Already done before this file (other session): Teton, 76 weeks, `ofl00` vs `ofl05` vs `ofl10` = tie, no rule breaks,
three checkers agree.

## DB size

At the start the DB was 2,539 MB, and `replay_run_tick` paused the bench at `db_size_cached()` > 2,560 MB.
A Faroes cap arm needs about 1,100 new builds (the baseline reuses the 3 Dec `ftb1_tb` builds of the same lead,
`fitted_at` 10 Nov). That is about 57 MB raw, 60-90 MB on disk, so the Faroes pair was held back at first.
Phil raised the limit to 3,000 MB (14 Dec ~02:30 UTC) and the pair was started then. DB 2,554 MB at 05:30 UTC 14 Dec.

## Step 2: gauntlet, real Teton trip (PASS)

`bench_gauntlet('oc5', '5e247891-...', '{"ofl_cap": 0.05}')`: 24 scenarios x 12 edge weeks, 288 runs, all done in about
1.5 h. Every arm carries the cap, so `bench_gauntlet_report('oc5')` checks the rules under the cap.

| | oc5 (cap) | gjf3 (cap off, 8 Dec, same live config) |
|---|---|---|
| rule breaks | 1 (see below) | 0 |
| notes broken | 0 | 0 |
| no-route nights | 0 | 0 |

The one rule break is not a cap fault:
- What the audit flagged: `once_again_after_nailed`, must_outing, week 2025-12-13. Jenny Lake was nailed on day 2 (30 Dec, truth 1.00).
- The scenario's own note says "must Jenny Lake on 31 Dec", and T obeyed it (bookings, then notes, then T's wishes).
- gjf3 has the same pattern that week (Jenny on 30 + 31 Dec). There the 30 Dec visit was not nailed, so nothing was flagged.
- So this is an audit artifact of the must note: the audit should not count a visit forced by a must note as "again after nailed".

### GOD / S cost per scenario

Clean cap-off controls (`oc0_<scenario>`, same code, same day, edge weeks) were run for the six scenarios where oc5 looked
lowest against gjf3. Each row is `bench_ladder('oc0_x', 'oc5_x')`: cap minus no cap, a week, 12 weeks.

| scenario | GOD | S | good shots | better / worse weeks | nights changed |
|---|---|---|---|---|---|
| plain (vs `ofl00` edge weeks) | 0.00 | +0.17 +/- 0.11 | +0.17 +/- 0.32 | 4 / 1 | 57 / 84 |
| sleep_in | +0.08 +/- 0.08 | -0.25 +/- 0.13 | -0.33 +/- 0.19 | 1 / 4 | 47 / 84 |
| slow_roads | 0.00 | 0.00 | -0.17 +/- 0.17 | 1 / 3 | 51 / 84 |
| mixed | +0.08 +/- 0.08 | -0.17 +/- 0.11 | -0.17 +/- 0.21 | 2 / 4 | 57 / 84 |
| mark_nailed | -0.08 +/- 0.08 | -0.17 +/- 0.21 | -0.17 +/- 0.17 | 2 / 5 | 61 / 84 |
| add_mid | 0.00 | -0.08 +/- 0.08 | 0.00 +/- 0.37 | 3 / 3 | 59 / 84 |
| three_stops | +0.08 +/- 0.08 | 0.00 | -0.08 +/- 0.19 | 2 / 3 | 50 / 84 |

None of the controls breaks a rule (`bench_audit('oc0_*')`, level rule: 0).

Run-to-run noise:
- Same config, same code, same day: `ofl05` vs `oc5_plain` on the 12 edge weeks changes 18 of 84 nights.
  It also moves S +0.08, C +0.25 and good shots +0.33 (time budgets).
- Code drift 8 to 13 Dec, `gjf3_plain` vs `ofl00`: 8 of 84 nights changed, GOD 0, S 0, A +0.08.

Reading:
- GOD is within one week (+/- 0.08) in every scenario.
- S leans slightly down in the hard scenarios (sleep in -0.25, mixed -0.17, mark nailed -0.17; mean over the six -0.10), and plain is +0.17.
- Every difference is within about 2 SE and inside run-to-run noise. No scenario shows a cap cost that holds up.
- The other 18 scenarios against gjf3 (drifted code, so only a rough guide): GOD within +/- 0.08 everywhere.
  S between -0.08 and +0.17, apart from those listed above.

## Step 3: live days on the lab lane (partial)

`planner_lab` rows with `{"ofl_cap": 0.05}`:
- id 6 follows Teton Live. It was switched OFF before it planned anything, and its copy (run 20401) was stopped with no build made.
  The reason is the t_stop_curve leak, see the end of this file.
- id 7 follows the robot trip: copy `lab_ofl05` run 20402, from night 3 (evening of 13 Dec). It keeps following until
  the robot round ends. Stop it with `update planner_lab set active = false where id = 7`.

Robot trip, evening plan for Mon 14 Dec (T = run 19516, cap = run 20402, same state and forecast):

| | T | cap |
|---|---|---|
| visits | Glacier View 7:30, Snake River 8:30, Cunningham 9:30, Teton Point 10:45, Blacktail Ponds 11:30, Moulton barns 12:30 | same first four, Moulton barns 12:00, Glacier View again 4:30 PM (Blacktail Ponds dropped) |
| errors | none | none |

Peaks-out chance from the forecast builds, mean 9 AM - 3 PM MST, all members (lead-1 builds of 14 Dec; later days at their lead):

| day | sky | T build | cap build |
|---|---|---|---|
| Mon 14 Dec | grey | 0.274 | 0.156 |
| Tue 15 Dec | grey | 0.345 | 0.259 |
| Wed 16 Dec | clear | 0.850 | 0.850 |
| Thu 17 Dec | mixed | 0.434 | 0.382 |

So on grey days the cap cuts the chance by about a third (a clear day is unchanged), and the plan changed in one place:
Blacktail Ponds (lower tier) was swapped for a second Glacier View visit late in the day. GOD / S stops are the same.
Not yet seen: the dawn and camera re-plans of 14 Dec (about 14:30 and 16:10 UTC), or how the day turned out.
Read later with `replay_run_days` of runs 19516 / 20402, and `t_day_check` on the robot trip.

## Step 1: Faroes pair (running)

Arms:
- `fo5_plain`: live Faroes config of the real trip, `e04fbc9d-...`.
- `fo5_cap`: the same plus `ofl_cap` 0.05.
- Both: 33 May periods (`bench_weeks` set `faroes`), lab lane, `chain` / `chain_nights` false.

How they are fed:
- Both gates are set to 'released' so `bench_gate_tick` does not release all 66 at once.
- Cron `fo5-feeder` (`replay_feed_fo5()`, every 2 min) lets in at most 2 runs at a time, arms interleaved by week.
  Started at 3; lowered to 2 after 5 of the first 11 died on edge CPU ('mrmc: no answer from solver-replay').
- A run that has used up the retry cron's 3 tries gets up to 2 more rounds of 3, one run at a time.
- The cron unschedules itself when nothing is held or retryable.

At 05:30 UTC 14 Dec: 4 done, 5 at their 3-try limit (now retried by the feeder), 2 running, 55 held.
Expect about a day.

Read-out when done:
- `bench_board(array['fo5_plain','fo5_cap'])`, `bench_ladder('fo5_plain','fo5_cap')`, `bench_audit('fo5_cap')`.
- `replay_paired_visible('fo5_plain','fo5_cap','mrmc')` for places with the peaks out.
- Grade GOD / S per subject, not per stop name: the 4 Bøur stops are 2 starred shots of one subject, and `bench_board`
  counts them as several GOD places (the 5 Dec `ftb` counting artifact). Count a subject once a week, by the stops'
  starred shot subject (`solver_stop_inputs` star -> `scout_vantages` subject).

## The t_stop_curve lab-build leak (found here, not changed)

Cause: `t_stop_curve(p_stop, p_date)` (migration `supabase/migrations/20261128120000_t_stop_curve_chance.sql`,
lines 11-17; live body identical) takes

    select b.id, b.kind, b.created_at ... from replay_builds b join replay_days d on d.id = b.replay_day_id
     where d.trip_id = v_trip and d.replay_date = p_date and b.kind in ('forecast', 'morning', ...)
     order by b.created_at desc limit 1;

With no filter on `b.lead`, it reads the newest build of that date from ANY run, lab copies included.

Lab copies plan 10 min after T on the same `replay_days`, so their builds are often the newest:
- 13 Dec on Teton Live: `old_light`'s forecast build (lead 671095701, 03:55 UTC) is newer than T's (lead 1006640021, 03:45).
- Earlier that day the earlyf / morningf builds of both carry the same minute.

Effect: Teton Live's stop-page chart (`TDayChart`) can show a lab experiment's curve. It already happens with the
active `old_light` / `old_model` rows. A capped lab copy would show the cap on grey days, which is why the Teton Live row was kept off.
It is the only function that picks a `replay_builds` row by `created_at desc` with no lead in its query.

Proposed fix: keep to the trip's live leads, as `t_day_sky` does with the shown plan's build. For example, add

    and b.lead - b.lead % 10 = replay_live_lead_base((select config from planner_t_trips where trip_id = v_trip))

(Teton Live and the robot trip: base 1006640020; T's builds 100664002x, lab builds 671095701 / 1019767701).
A firmer fix: take the build id recorded on T's newest published plan for that date.

Side effect now: the robot trip's lab copy (id 7) makes the robot's stop charts read capped curves on 14 Dec onward
(emulator only). Switch id 7 off if the nightly robot walk flags a chart.

## What remains

- Faroes pair: finish, then read it out per subject.
- Robot lab copy: dawn / camera re-plans and the day check for 14-15 Dec.
- `bench_audit`: do not flag a visit forced by a must note as `once_again_after_nailed`.
- Nothing goes into live T without Phil's OK.
