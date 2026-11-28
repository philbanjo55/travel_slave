-- Regression watch for the forecast re-plan (Phil, 28 Nov 2026: "only revert if and only if those multi-day tests show
-- regressions"). Grades the lab side-by-side (lab_fc_runs: A = later days on typical light, B = on the forecast, same
-- moment, same seed) on what really happened, without T's own light model: for every ended day of each pair, each
-- rated place a plan visits counts when the peaks were out at that hour (t_truth: Phil's word, else the camera
-- majority, else the airport), once per place per run, weighted by tier (GOD 10, S 5, A 2, B/C 1, D 0.5).
-- Returns one row per pair + a total. Read: select * from lab_fc_grade();  B - A below zero over several pairs = regression.
create or replace function lab_fc_grade() returns table (tag text, trip text, days_graded int, a_places int, b_places int, a_points numeric, b_points numeric, diff numeric)
language sql stable security definer set search_path to 'public' as $f$
  with v as (
    select l.tag, l.trip_id, l.variant, d.replay_date, x ->> 'stop_id' sid, lower(trim(x ->> 'name')) place,
           date_trunc('hour', (x ->> 'start')::timestamptz) hr
      from lab_fc_runs l join replay_run_days d on d.run_id = l.run_id
      cross join lateral jsonb_array_elements(d.visits) x
      join trips t on t.id = l.trip_id
     where l.variant in ('A', 'B') and (x ->> 'value') is not null
       and d.replay_date < (now() at time zone coalesce(t.timezone, 'UTC'))::date
  ), g as (
    select v.*, s.lat, s.lng,
           case ss.tier when 'GOD' then 10 when 'S' then 5 when 'A' then 2 when 'B' then 1 when 'C' then 1 when 'D' then 0.5 else 0 end w
      from v join stops s on s.id = v.sid::uuid left join solver_stop_settings ss on ss.stop_id = s.id
  ), tr as (
    select g.*, (select coalesce((t ->> 'a')::int, (t ->> 'old')::int) from t_truth(g.trip_id, g.hr, g.lat, g.lng) t) hidden from g
  ), per as (
    select tag, trip_id, variant, place, max(w) w, bool_or(hidden = 0) seen, count(distinct replay_date) filter (where hidden is not null) nd
      from tr group by 1, 2, 3, 4
  ), days as (select tag, trip_id, count(distinct replay_date) nd from tr where hidden is not null group by 1, 2),
  pair as (
    select p.tag, p.trip_id,
           count(*) filter (where variant = 'A' and seen) a_places, count(*) filter (where variant = 'B' and seen) b_places,
           coalesce(sum(w) filter (where variant = 'A' and seen), 0) a_points, coalesce(sum(w) filter (where variant = 'B' and seen), 0) b_points
      from per p group by 1, 2
  )
  select p.tag, right(p.trip_id::text, 4), coalesce(d.nd, 0)::int, p.a_places::int, p.b_places::int, p.a_points, p.b_points, p.b_points - p.a_points
    from pair p left join days d on d.tag = p.tag and d.trip_id = p.trip_id
  union all
  select 'TOTAL', '', coalesce(sum(d.nd), 0)::int, sum(p.a_places)::int, sum(p.b_places)::int, sum(p.a_points), sum(p.b_points), sum(p.b_points - p.a_points)
    from pair p left join days d on d.tag = p.tag and d.trip_id = p.trip_id
  order by 1;
$f$;
revoke all on function lab_fc_grade() from public, anon, authenticated;
-- planner_t_from_now turned out to duplicate planner_t_replan_one (the app's one Re-plan call already does today-then-rest
-- or tomorrow-on): removed so there is one path.
drop function if exists planner_t_from_now(uuid);
