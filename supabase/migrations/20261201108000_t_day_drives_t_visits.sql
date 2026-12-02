-- Round 8 (T15 / NEWER-6, 1 Dec 2026): the trip page's merged timeline also shows the stops T ADDS to a day from another
-- day (or a new entry of a place). Those stop ids are not on the day, so t_day_drives gave no leg to or from them and the
-- drive line between them and their neighbours was missing. Now the ids of the day's newest T plan (rank 0 "your day" and
-- rank 1 T's plan, the run the app shows: solver_runs kind 'day', planner 'T', the day's trip_date) are added to the
-- day's own stops. Read only, same shape as before ({a, b, min}), same grants.
create or replace function public.t_day_drives(p_trip uuid, p_date date)
returns jsonb
language sql stable security definer
set search_path = public
as $$
  with day_ids as (
    select s.id from stops s join days d on d.id = s.day_id
     where s.trip_id = p_trip and d.date = p_date
  ), t_run as (
    select r.id from solver_runs r
     where r.trip_id = p_trip and r.stats->>'kind' = 'day' and r.stats->>'planner' = 'T'
       and r.stats->'days'->0->>'trip_date' = p_date::text
     order by r.created_at desc limit 1
  ), t_ids as (
    select distinct (v->>'stop_id')::uuid id
      from solver_plans p, jsonb_array_elements(p.visits) v
     where p.run_id in (select id from t_run) and p.rank in (0, 1) and v->>'stop_id' is not null
  ), ids as (
    select id from day_ids union select id from t_ids
  )
  select coalesce(jsonb_agg(jsonb_build_object('a', m.from_stop_id, 'b', m.to_stop_id, 'min', m.minutes)), '[]'::jsonb)
    from solver_drive_matrix m
   where m.trip_id = p_trip
     and m.from_stop_id in (select id from ids)
     and m.to_stop_id in (select id from ids)
     and m.minutes is not null
$$;
grant execute on function public.t_day_drives(uuid, date) to anon, authenticated;
