-- App walk-through T15 (1 Dec 2026): the trip page showed each stop's stored drive (stops.drive_override_minutes = the
-- leg from the stop before it in the STORED order), which after Accepts / training_sync no longer is the row above it
-- in clock order ("18 min" between a stop ending 3:03 PM and the next at 3:08 PM; "21 min" between 8:35 AM and
-- 12:10 PM). The app now orders a day by clock and needs the drive between any two stops of the day. The drive matrix
-- (solver_drive_matrix over solver_drive_legs) has it, but solver_drive_legs has RLS and no policy (the app reads 0
-- rows), so: a read-only RPC giving every ordered pair of the day's stops with their minutes. ~1 s, read only.
create or replace function public.t_day_drives(p_trip uuid, p_date date)
returns jsonb
language sql stable security definer
set search_path = public
as $$
  with ids as (
    select s.id from stops s join days d on d.id = s.day_id
     where s.trip_id = p_trip and d.date = p_date
  )
  select coalesce(jsonb_agg(jsonb_build_object('a', m.from_stop_id, 'b', m.to_stop_id, 'min', m.minutes)), '[]'::jsonb)
    from solver_drive_matrix m
   where m.trip_id = p_trip
     and m.from_stop_id in (select id from ids)
     and m.to_stop_id in (select id from ids)
     and m.minutes is not null
$$;
grant execute on function public.t_day_drives(uuid, date) to anon, authenticated;
