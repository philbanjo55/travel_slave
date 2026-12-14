-- 14 Dec 2026: the stop page chart (t_stop_curve) took the newest build of the date
-- whatever its lead, so a lab copy's build (planner_lab old_light / old_model ...,
-- same trip) could show on the chart instead of T's own: e.g. Teton Live 13 Dec,
-- lab build 03:55 UTC newer than T's 03:45 one. Now only builds made with the trip's
-- live switches (lead = replay_live_lead_base(config) + lead digit 0-9); trips
-- without a planner_t_trips row keep the old pick. Checked 14 Dec on Teton Live, the robot
-- trip and the real trip (312 stop-days): only the real trip's 13-15 Dec curves change
-- (not trip days; they came from the old live_L / live_T comparison runs), now none.
create or replace function public.t_stop_curve(p_stop uuid, p_date date)
 returns jsonb
 language plpgsql
 stable security definer
 set search_path to 'public'
as $function$
declare v_trip uuid; v_b record; r jsonb; v_a double precision; v_bb double precision; v_base bigint;
begin
  select trip_id into v_trip from stops where id = p_stop;
  if v_trip is null then return null; end if;
  select replay_live_lead_base(config) into v_base from planner_t_trips where trip_id = v_trip;
  select b.id, b.kind, b.created_at into v_b
    from replay_builds b join replay_days d on d.id = b.replay_day_id
   where d.trip_id = v_trip and d.replay_date = p_date
     and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf')
     and (v_base is null or b.lead - v_base between 0 and 9)
     and exists (select 1 from replay_scores_c c where c.build_id = b.id and c.stop_id = p_stop)
   order by b.created_at desc limit 1;
  if v_b.id is null then return null; end if;
  select c.a, c.b into v_a, v_bb from solver_t_calib c where c.region = case when replay_trip_north(v_trip) then 'faroes' else 'teton' end;
  select jsonb_build_object('kind', v_b.kind, 'made', v_b.created_at, 'calibrated', v_a is not null,
                            'slots', coalesce(jsonb_agg(x order by x ->> 't'), '[]'::jsonb))
    into r
    from (select jsonb_build_object('t', s.t, 'pct', round(s.m / 2.5), 'good', s.g, 'of', s.n,
                                    'chance', case when v_a is not null then round(100 / (1 + exp(-(v_a + v_bb * s.m / 250.0)))) end) x
            from (select c.t0 + c.offs[i] * interval '15 minutes' t, avg(c.v[i][m]) m, sum((c.v[i][m] >= 150)::int) g, count(*) n
                    from replay_scores_c c, generate_subscripts(c.offs, 1) i, generate_series(1, array_length(c.v, 2)) m
                   where c.build_id = v_b.id and c.stop_id = p_stop
                   group by c.t0, c.offs[i]) s) q;
  return r;
end $function$;
