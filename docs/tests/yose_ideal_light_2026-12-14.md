# Yosemite: does T go by Phil's saved ideal light? (bench, 14 Dec 2026)

Test lane only. Nothing in live T changed (no edit or deploy of `solver-replay`, no `planner_t_trips` or live-run change).

## Setup

- Trip: Yosemite real trip `9aafecb8-0444-4b9e-89f6-13070c54f350` (3-7 Mar 2027), settings as of 14 Dec 2026 15:56 UTC (new stop lengths and light chips).
- Periods: `bench_weeks` set `yose`, 78 five-day periods, Dec-Mar of 2024-25 and 2025-26, judged by the camera vote (`truth_vote`).
- Arm A `yi_A`: T as live (`bench_start('yi_A', trip, '{}', array['yose'])`, lab lane).
- Arm B `yi_B`: A + `{"ideal": true, "ideal_strong": true}`.
- Old baseline `yo2_live` (12 Dec) was NOT used: it ran on the old stop lengths / light chips and plans differently on 387 of 390 nights from `yi_A` (it also had 6 rule-break nights). `yi_A` is the baseline.
- Fed 3 at a time by cron `yi-feeder` (`replay_feed_yi()`, unscheduled itself when done) beside the Faroes `fo5_*` pair. DB 2,694 -> 2,724 MB.

### Why `ideal_strong`

`ideal` (replay_build lead + 655360) replaces a starred shot's light term with 0.6 + 0.4 x exp(-(d/20)^2), d = angle in degrees between the sun and Phil's saved sun position. `ideal_strong` (+ 1310720) only lowers that floor to 0.3. Live T has `light_tb: 'all'`, which turns every daylight clear-peaks moment into 0.9 + 0.1 x light, so with plain `ideal` the best vs worst light differs by only 4% (0.96-1.00); with `ideal_strong` 7% (0.93-1.00). On a clear day (odds flat) that tie-break is exactly what picks the hour, so the strong version is the one that can steer timing. The judge (truth build) uses neither switch nor the tie-break (old light rule), so both arms are scored the same way.

## Results, B vs A (paired per period, 78 periods)

| | A `yi_A` | B `yi_B` | B - A |
|---|---|---|---|
| GOD good shots / period | 3.86 | 3.85 | -0.01 +/- 0.04 |
| S | 4.09 | 4.05 | -0.04 +/- 0.07 |
| A | 0.99 | 0.99 | 0.00 +/- 0.02 |
| B | 1.51 | 1.62 | +0.10 +/- 0.05 |
| C | 0.59 | 0.56 | -0.03 +/- 0.05 |
| all good shots | 11.71 | 11.63 | -0.08 +/- 0.11 |
| places | 12.62 | 12.44 | -0.18 |
| periods with every GOD | 70 | 69 | -1 |
| better / worse periods | | | 18 / 22 |
| nights planned differently | | | 298 of 390 |
| `bench_audit` rule breaks | 0 | 0 | |
| info: GOD never planned | 1 period | 3 periods | |

### Timing vs Phil's saved sun (clear hours only)

Every visit to a stop whose starred shot has a saved ideal sun (14 of 16 starred shots), in hours the camera vote says the peaks were out. Shoot time = `peak_at`, else `start`. Ideal time = the moment that day (5-min steps, sun up) when the sun is closest to Phil's saved position at the stand pin.

| | A | B |
|---|---|---|
| clear visits | 1,412 | 1,426 |
| median minutes from ideal time | 160 | 130 |
| within 30 min | 11% | 25% |
| within 60 min | 20% | 36% |
| Feb-Mar periods: median / within 60 | 183 / 17% | 130 / 38% |
| Dec-Jan periods: median / within 60 | 140 / 24% | 125 / 33% |
| visits where the sun reaches within 5 deg of his position that day | 295 | 313 |
| those: median / within 60 | 180 / 17% | 130 / 41% |

Paired per period (mean minutes): B closer by 17.0 +/- 5.6 min; 53 periods closer, 24 farther; within-60 share +13.7 +/- 1.7 points.

Median closest approach of the sun to his saved position is ~12 deg: in Dec-Jan the sun never climbs to his 35-43 deg positions (he saved them for early March).

### Day sense (SQL, not the Teton `daysense/run_arm.sh`, which is hard-coded to Teton)

| | A | B |
|---|---|---|
| rated stops starting before sunrise | 212 | 232 |
| waits of 60+ min (not first stop) | 87 | 95 |
| same place twice in a day | 0 | 0 |

## Queries

Board / ladder / audit: `bench_board(array['yi_A','yi_B'])`, `bench_ladder('yi_A','yi_B')`, `bench_audit('yi_A' | 'yi_B')`, `bench_diff_nights('yi_B','yi_A')`.

Timing measure (`__ARMS__` = `'yi_A','yi_B'`):

```sql
with v as materialized (
  select r.config->>'name' arm, r.start_date wk, x.stop_id::uuid stop_id, d.replay_date,
         coalesce(x.peak_at, x.start)::timestamptz ts
    from replay_runs r join replay_run_days d on d.run_id = r.id and d.kind = 'mrmc'
    cross join lateral jsonb_to_recordset(d.visits) x(stop_id text, peak_at text, start text)
   where r.config->>'name' in (__ARMS__) and x.stop_id is not null
), sv as materialized (
  select distinct v.stop_id, i.star_vantage_id vid, vv.lat, vv.lng, vv.ideal_sun_az iaz, vv.ideal_sun_alt ialt
    from (select distinct stop_id from v) v join solver_stop_inputs i on i.stop_id = v.stop_id
    join scout_vantages vv on vv.id = i.star_vantage_id where vv.ideal_sun_az is not null
), clear as materialized (
  select v.*, sv.vid, sv.lat, sv.lng, sv.iaz, sv.ialt,
         (select o.hidden from replay_hidden_vote o where o.trip_id = '9aafecb8-0444-4b9e-89f6-13070c54f350'
            and o.hr between date_trunc('hour', v.ts) - interval '2 hours' and date_trunc('hour', v.ts) + interval '2 hours'
          order by abs(extract(epoch from o.hr - date_trunc('hour', v.ts))) limit 1) hidden
    from v join sv on sv.stop_id = v.stop_id
), vd as materialized (select distinct vid, lat, lng, iaz, ialt, replay_date from clear
), best as materialized (
  select vd.vid, vd.replay_date, b.t ideal_t, b.dist
    from vd cross join lateral (
      select t, degrees(acos(least(1, greatest(-1, sin(radians(vd.ialt)) * sin(radians(sp.altitude))
               + cos(radians(vd.ialt)) * cos(radians(sp.altitude)) * cos(radians(vd.iaz - sp.azimuth)))))) dist
        from generate_series((vd.replay_date::timestamp + time '06:00') at time zone 'America/Los_Angeles',
                             (vd.replay_date::timestamp + time '19:00') at time zone 'America/Los_Angeles', interval '5 minutes') t
        cross join lateral sun_position(t, vd.lat, vd.lng) sp
       where sp.altitude > 0 order by 2 limit 1) b
), m as (
  select c.arm, c.wk, abs(extract(epoch from c.ts - b.ideal_t) / 60) dmin, b.dist, c.ts, b.ideal_t
    from clear c join best b on b.vid = c.vid and b.replay_date = c.replay_date where c.hidden = 0
)
select arm, count(*) n, percentile_cont(0.5) within group (order by dmin) med_min,
       avg((dmin <= 30)::int) pct30, avg((dmin <= 60)::int) pct60,
       percentile_cont(0.5) within group (order by dist) med_reach_deg
  from m group by arm;
-- paired: per wk avg(dmin) by arm, then mean and SE of (B - A) over weeks.
```

Day sense: visits from `replay_run_days.visits` joined to `stops` and rated `solver_stop_inputs`; before sunrise = local hour < 12 and `sun_position(start, stop lat, lng).altitude < 0`; long wait = `wait_min >= 60` and not the day's first visit; twice = same name more than once in a run day.

## Read

B moves T toward Phil's saved times on clear days, clearly (17 min closer on average, within-an-hour share 20% -> 36%, 41% where the sun can actually reach his position), at no measurable cost in GOD / S / good shots and no rule break. But most clear visits still sit 2+ hours from his time: under the live tie-break the ideal term only moves a slot's value by up to 7%, so peaks-out odds, the route and dawn starts still win. Bench sun is Dec-Mar, not early March, so many of his 35-43 deg positions are unreachable on bench days.
