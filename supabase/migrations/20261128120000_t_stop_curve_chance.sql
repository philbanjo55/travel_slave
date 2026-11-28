-- The stop chart on the same scale as the stop cards (28 Nov 2026 audit). t_stop_curve gave pct = the average shot
-- value, while every card shows T's chance = the calibrated logistic of that value (solver_t_calib a / b per region,
-- as solver-replay's calOf) and calls >= 50% a Good bet: at the same moment the chart could read 50 under its GOOD line
-- at 60 while the card said "57% · Good bet". Each slot now also carries chance (0-100); the app plots it with the
-- line at 50. pct stays for older app builds.
create or replace function t_stop_curve(p_stop uuid, p_date date) returns jsonb
language plpgsql stable security definer set search_path to 'public' as $f$
declare v_trip uuid; v_b record; r jsonb; v_a double precision; v_bb double precision;
begin
  select trip_id into v_trip from stops where id = p_stop;
  if v_trip is null then return null; end if;
  select b.id, b.kind, b.created_at into v_b
    from replay_builds b join replay_days d on d.id = b.replay_day_id
   where d.trip_id = v_trip and d.replay_date = p_date
     and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf')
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
end $f$;
grant execute on function t_stop_curve(uuid, date) to anon, authenticated;
