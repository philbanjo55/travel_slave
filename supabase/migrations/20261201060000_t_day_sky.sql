-- The stop card's weather words and the fine-under-cloud chance come from the same sources as T's number
-- (Phil, 30 Nov 2026: "mainly clear" from the old one-source weather line sat beside T's 38%).
-- t_day_sky(trip, date): from T's newest build of that trip day, per 15 minutes: the chance the peaks are out
-- (mean over the weather sources), how many sources say out (their own odds 50% or better) and how many there are.
-- Every stop of a trip shares one forecast cell, so one stop's stored hidden odds stand for the day's sky.
create or replace function public.t_day_sky(p_trip uuid, p_date date)
returns jsonb language plpgsql stable security definer set search_path to 'public' as $function$
declare v_b record; v_stop uuid; r jsonb;
begin
  select b.id, b.kind, b.created_at into v_b
    from replay_builds b join replay_days d on d.id = b.replay_day_id
   where d.trip_id = p_trip and d.replay_date = p_date
     and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf')
     and exists (select 1 from replay_scores_c c where c.build_id = b.id and c.h is not null)
   order by b.created_at desc limit 1;
  if v_b.id is null then return null; end if;
  select c.stop_id into v_stop from replay_scores_c c
   where c.build_id = v_b.id and c.h is not null order by array_length(c.offs, 1) desc, c.stop_id limit 1;
  select jsonb_build_object('kind', v_b.kind, 'made', v_b.created_at, 'of', coalesce(max(s.k), 0),
                            'slots', coalesce(jsonb_agg(jsonb_build_object('t', s.t, 'out', s.o, 'n', s.n, 'of', s.k) order by s.t), '[]'::jsonb))
    into r
    from (select c.t0 + c.offs[i] * interval '15 minutes' t, round(100 * avg(1 - c.h[i][m] / 250.0)) o,
                 sum((c.h[i][m] <= 125)::int) n, count(*) k
            from replay_scores_c c, generate_subscripts(c.offs, 1) i, generate_series(1, array_length(c.h, 2)) m
           where c.build_id = v_b.id and c.stop_id = v_stop
           group by c.t0, c.offs[i]) s;
  return r;
end $function$;
revoke all on function public.t_day_sky(uuid, date) from public;
grant execute on function public.t_day_sky(uuid, date) to anon, authenticated, service_role;
