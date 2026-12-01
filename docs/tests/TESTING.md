# How T is tested (and how to test a change)

Written 30 Nov 2026 after an audit of every test we run (Phil: "look for improvements on how we test and put thru
the paces ... easier to iterate and more full scale full trip edge case / full range testing").

## The layers

| Layer | What it proves | Where | How often |
|---|---|---|---|
| Unit | wording, calibration maths, day number, day changes | `supabase/functions/solver-replay/t2.test.ts`, `tools/day_number`, `tools/day_changes` | by hand |
| Past weeks (the bench) | a planner version on real past weather, walked day by day | `replay_runs` + the bench kit below | on every planner change |
| The gauntlet | the same weeks with Phil doing something other than T's plan | `bench_gauntlet()` | on every planner change |
| Notes | a typed note becomes the right rule; plans obey notes | `tools/tell_t/*` | on a t-notes / notes change |
| Mid-day re-plan, week drafts | Re-plan now and the rest-of-trip draft | `tools/one_pass/*` (local sim) | on a re-plan change |
| Live checks | today's real plans break no rule | `t_checks()` -> `t_check_log`, `t_week_audit`, `t_day_checks` | every re-plan + hourly + nightly |
| Side by side live | new vs old model on real days | `planner_lab`, `lab_fc_grade()` | nightly |
| The app | buttons, words, offline | emulator: `e2e-nightly` robot walk daily, full runs for big features | daily / on demand |
| Nightly review | a session reads all of the above | scheduled task | nightly |

## The bench kit (30 Nov 2026, migrations `20261130070000`-`20261130090000`)

All of it is SQL, so it works from any session (q.sh / the Supabase connector).

```sql
-- 1. Queue a test: today's LIVE planner switches + your change, 3 pilot weeks first.
select bench_start('myidea56', '<trip>', '{"my_switch": true}', array['winter'], 'liveT56', 3, true);
--    name, trip, extra switches, week sets, base to compare with, pilot weeks, expect plans to change

-- 2. Watch it. The gate (cron bench-gate, every 2 min) releases the other weeks when the pilots finish clean.
select name, state, note, pilot from bench_gates where name = 'myidea56';
--    states: pilot -> released -> done | failed (a pilot errored) | rule_break | no_effect (plans = base)
select bench_release('myidea56');   -- run the rest anyway

-- 3. Read it.
select * from bench_board(array['liveT56', 'myidea56']);   -- good shots a week by rating, places, rule breaks
select * from bench_ladder('liveT56', 'myidea56');         -- B minus A per week, +/- 1 standard error
select * from bench_audit('myidea56');                     -- every night against the hard rules
select result from bench_gates where name = 'myidea56';    -- all three, stored when the run finished

-- 4. The gauntlet: the 12 edge weeks x 15 "Phil does something else" scenarios.
select bench_gauntlet('g2', '<trip>', '{"my_switch": true}');
select * from bench_gauntlet_report('g2');
```

- **Week sets** (`bench_weeks`): `winter` 56, `oct` 10, `nov` 10 (camera-judged), `edge` 12 winter weeks picked by
  sky: 2 all grey, 2 all clear, 2 grey-then-clear, 1 clear-then-grey, 2 flipping daily, 3 with one clear day (the
  flight day, the arrival day, the ski-pickup day).
- **Base = live.** `bench_config_from_live(trip, extra)` is the trip's `planner_t_trips` row less the live-only
  keys, plus the bench settings (test lane, walk, camera vote, chaining). Never copy an old config.
- **The scoreboard is the ladder**: GOD good shots a week first, then S, then A, B, C; `better` / `worse` count
  weeks by the first rating that differs. "Good" = the truth at the visit was >= 0.6. `all_gods_weeks` counts
  weeks where every GOD place got a good shot (3 GOD places since 30 Nov).
- **The bench is deterministic**: the same config run twice gives the same plans (wkH56 vs wkN56: 0 of 387 nights
  differ). So "switch off = identical plans" is a real proof, and `changed_nights` says how much a change does.
- **Rules of use**: a new idea runs on the lab lane (`solver-replay-lab`) behind a switch; pilot weeks first;
  judged on the ladder + zero new rule breaks + the gauntlet; then winter 56, then oct / nov; a winner moves to
  `solver-replay` after a switch-off run shows identical plans. Give it a `planner_versions` letter before it runs.

## Whole weeks, start to finish (30 Nov 2026)

Phil: "see the true performance on T given a previous week's data. Not just a day but the whole week."
Every bench run already lives a whole week (plan each evening, shoot, mark, plan again); what was missing was a way
to read one week as a story and something to measure it against.

```sql
select * from bench_week_table(array['lv2_56','wk3_Tfall'], array['wk3_own','wk3_ownfall'], array['wk3_best','wk3_bestfall']);
--   one row per week: sky per day (C clear, M mixed, G grey), good shots by rating for
--   T as live | Phil's own list every day | T with a perfect forecast
select bench_week_story('lv2_56', '2024-12-15');            -- one week: per day the sky by hour, each stop, said vs got
select bench_week_story('wk3_best', '2024-12-15', 'mc1');   -- the same week if T had known the weather
```

- **Own list** = run config `own_days` on all 7 days (the floor). **Perfect forecast** = lab run config `oracle: true`
  with kind `mc1`: T's own rules and search, every forecast day replaced by what happened (the ceiling for T's
  rules; the gap to T as live is what the forecast costs, the gap to a perfect week is what the rules and the
  clock cost). It needs the truth builds of every day of the week, so run it after the plain run of the same weeks
  and check `stats.oracle.missing` is 0.
- Kind `hs3` is NOT a yardstick (the old points planner: no walk, no GOD first).

## What the audit found (30 Nov 2026)

1. **The bench was not testing live T.** The baseline (`wkN56`) lacked three switches the live planner runs:
   the camera look after sunrise (`early`), camera-vote odds (`vfit`) and the rain / wind penalty (`wx`). Configs
   were made by copying older configs, which is also how every `tf*` config carried an old ski-gear list.
   Fix: `bench_config_from_live`. `liveT56` is the first run of T as it really runs.
2. **Rain / wind has no data at forecast days 4-7**, live or past. Live T therefore plans days 4-7 with no rain or
   wind penalty at all (days 1-3 have it). The bench failed outright on it; now it does what live does.
3. **A broken switch could burn hours.** The light test's 172 runs all failed at once on a numbering clash; the
   first clear-day test ran 56 weeks to show no night changed. Fix: pilot weeks + the gate (it caught finding 2 in
   under a minute on its first use).
4. **The scoreboard lived in a scratchpad script** (lost with the container) and still counted "both GODs" after a
   third place was rated GOD. Fix: `bench_board` / `bench_ladder` in the database.
5. **A week had silently failed in the baseline** (55 of 56; every comparison since dropped it without saying).
   Fix: `bench_audit` flags `unfinished_week`; the board shows `rule_breaks`.
6. **Hard rules were only checked on nights with notes.** `bench_audit` now checks every night. Result on the
   baseline: no hard-rule break in 387 nights. Two things it shows that are by design but worth knowing: on 7 of 56
   weeks a late day is empty because everything left was already nailed; T sometimes visits a place twice in a day.
7. **Nothing tested Phil overruling T across a whole trip.** Notes were tested rule by rule (`tools/tell_t`), the
   bench always follows T. Fix: the gauntlet.
8. **Live checks cry wolf.** `t_check_log` wrote 146 "not in T's week" lines for Teton Live in 2 days; most are
   lowest-rated places left out on purpose (GOD first). Real problems drown. To do: only flag a GOD / S place left
   out, list the rest once as "left out on purpose".
9. **The versions list is stale** (`planner_versions`): the winner has no result attached, and today's three tests
   (light tie-break, clear-day hold, cloudy-outing count) never got letters. To do: one row per test, filled from
   `bench_gates.result`.

## First full results (30 Nov 2026)

**Is T as it runs live any worse than the old test version?** No. 56 winter weeks, one judge:

| Version | GOD good shots a week (of 3) | S | All good shots | Weeks with all 3 GODs |
|---|---|---|---|---|
| Old test version (`lv2_plain`) | 2.64 | 3.36 | 12.36 | 40 |
| + camera look + camera odds (`lv2_nowx`) | 2.64 | 3.41 | 12.21 | 38 |
| + rain / wind penalty = live T (`lv2_wxj`) | 2.68 | 3.34 | 12.54 | 40 |

The rain / wind penalty is the only switch with a measurable effect: +0.32 +/- 0.13 good shots a week, 21 weeks
better / 12 worse. Judged the strict way (rain and gusts mark a shot down, `lv2_56`) the same plans score 2.50 /
3.02 / 11.07: that judge, not the planner, was the whole of the first alarming read.

**The gauntlet (`g2`, 24 scenarios x 12 hard weeks):** no hard-rule break, no note broken, no day without a route,
every mid-trip change obeyed. What each habit costs a week against following T (GOD 2.25, S 2.67, 10.2 good shots):

| Phil does | GOD | S | Good shots |
|---|---|---|---|
| His own list every day | -0.58 | -0.58 | -3.0 |
| His own list every other day | -0.25 | -0.17 | -1.1 |
| Never leaves before 9 AM | -0.25 | +0.17 | -1.8 |
| Back by 4 PM every day | -0.17 | 0 | -2.3 |
| At most 3 stops a day | 0 | -0.08 | -2.5 |
| Lunch 11:30-1:30 on four days | -0.08 | -0.58 | -1.4 |
| A day off, a must-do, a dropped outing, slow roads | within 0.1 | within 0.2 | -0.3 to -0.6 |

Open: with the 9 AM start T plans the Moulton barns (GOD, 245 min) in only 5 of 12 weeks. `miss_one` is void (see
CLAUDE.md): its misses fell where they could not matter.

## Still not covered (in order of value)

- **Settings changed mid-trip** (a rating changed on day 3, a stop set aside or added on day 4, a tick corrected):
  the bench reads the trip's settings once. Needs a dated "settings change" fixture in the walk.
- **Phil skips T's plan for a day and does his own list**: `day_off` is the nearest thing (nothing shot that day).
- **Accept / don't accept**: the bench assumes T's plan is the day. The app's Accept path is only tested by the
  emulator robot on one live day.
- **Mid-day Re-plan on the bench**: only in the local sim (`tools/one_pass/sim.py`), not in the kit.
- **The Faroes** in the kit: `bench_weeks` holds Teton sets only (33 May periods exist as old configs).
- **Days 8+ of a long trip**, flights moved, a hotel change mid-trip.

## Whole-week result (run 3, 30 Nov 2026)

76 past weeks (56 winter, 10 October, 10 November), each lived start to finish three ways and judged the same way
(camera vote, rain and gusts counted): Phil's own list every day (`wk3_own`, `wk3_ownfall`), T as live (`lv2_56`,
`wk3_Tfall`), T told the real weather in advance (`wk3_best`, `wk3_bestfall`, kind `mc1`, `stats.oracle.missing` 0 on
all 532 nights). Read with `bench_week_table(array['lv2_56','wk3_Tfall'], array['wk3_own','wk3_ownfall'],
array['wk3_best','wk3_bestfall'])`.

| a week | weeks | own list | T | perfect forecast |
|---|---|---|---|---|
| good shots, all weeks | 76 | 9.1 | 12.1 | 12.6 |
| GOD places (of 3) | 76 | 1.64 | 2.61 | 2.71 |
| S places | 76 | 2.41 | 3.20 | 3.38 |
| mostly clear (4+ clear days), good shots | 30 | 13.4 | 16.1 | 16.1 |
| mixed, good shots | 26 | 8.7 | 13.5 | 14.2 |
| mostly grey (5+ grey days), good shots | 20 | 3.2 | 4.3 | 5.4 |

Paired per week: T minus own list GOD +0.96 +/- 0.10 (50 better / 26 same / 0 worse), S +0.79 +/- 0.11 (43 / 29 / 4),
good shots +3.01 +/- 0.30 (62 / 9 / 5). Perfect forecast minus T GOD +0.11 +/- 0.04 (7 better / 69 same), S +0.18 +/-
0.05, good shots +0.51 +/- 0.15. T has 96% of the perfect-forecast good shots (921 of 960), 95% of its GOD + S.
One week the own list beat T on GOD + S (2025-12-03, one clear day then six grey). Largest gaps to the perfect
forecast are grey weeks with one short clear spell (2025-12-21, 2024-12-13, 2025-01-08, 2025-12-01, 2026-01-02).
Page for Phil: https://claude.ai/artifact (title "Whole Week Test"), four weeks from `bench_week_story`.
