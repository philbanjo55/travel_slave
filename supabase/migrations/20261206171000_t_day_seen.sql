-- End-of-day review (TEST app, Phil 6 Dec 2026): what the cameras saw, hour by hour, on one trip day, for the review
-- card's words ("peaks out" / "peaks hidden" / "cloud on the tops").
-- T's own truth rule, unchanged: t_truth 'a' per hour (Phil's own sky report that hour first, else the majority of
-- the voting cameras within 80 km of the trip's airport with a reading that hour plus the airport, a tie = hidden,
-- at least 2 cameras). t_truth reads webcam_frames / replay_places, which the app's key cannot read (no policy), so:
-- a read-only security definer RPC, like t_cameras_now. Display only: T, its plans and its truth are unchanged.
--
-- t_day_seen(trip, date) returns a jsonb array, one object per LOCAL hour (the trip's time zone, hours 4 to 22) that
-- has a verdict, in hour order:
--   {"hour": 7, "out": true, "cams": 11, "tops": false}
--   hour  local hour of the day (the slot whose pictures were read: 7 = the 7:00 slot)
--   out   true = peaks out, false = peaks hidden (t_truth 'a')
--   cams  how many cameras had a reading that hour
--   tops  at least half of those cameras read the cloud as touching the tops (cloud_on_hills = 'touching_tops')
-- An hour with no verdict (dark, fewer than 2 cameras and no report) is left out. No verdict all day = [].
-- NOT APPLIED by the session that wrote it.
create or replace function public.t_day_seen(p_trip uuid, p_date date)
returns jsonb
language sql stable security definer
set search_path = public
as $$
  with tz as (
    select coalesce((select t.timezone from trips t where t.id = p_trip), 'UTC') z
  ), pl as (
    select s.lat slat, s.lng slng from replay_places p join metar_stations s on s.icao = p.station where p.trip_id = p_trip
  ), hrs as (
    select h as hh, ((p_date + make_interval(hours => h))::timestamp at time zone (select z from tz)) hr
      from generate_series(4, 22) h
  ), v as materialized (
    select hrs.hh, hrs.hr, t_truth(p_trip, hrs.hr, null::double precision, null::double precision) r from hrs
  ), tops as (
    select f.captured_at hr, count(*) n, count(*) filter (where f.cloud_on_hills = 'touching_tops') tt
      from webcam_frames f join webcam_cameras c on c.code = f.camera_code cross join pl
     where f.captured_at in (select hr from hrs) and f.hills_visible is not null and not coalesce(f.stale, false)
       and coalesce(f.label, '') not in ('dark', 'camera_problem')
       and sqrt(power((c.lat - pl.slat) * 111, 2) + power((c.lng - pl.slng) * 111 * cos(radians(pl.slat)), 2)) < 80
     group by 1
  )
  select coalesce(jsonb_agg(jsonb_build_object(
           'hour', v.hh,
           'out', (v.r ->> 'a')::int = 0,
           'cams', coalesce((v.r ->> 'cams')::int, 0),
           'tops', coalesce(tp.n > 0 and tp.tt * 2 >= tp.n, false)) order by v.hh), '[]'::jsonb)
    from v left join tops tp on tp.hr = v.hr
   where v.r ->> 'a' is not null
$$;

revoke all on function public.t_day_seen(uuid, date) from public;
grant execute on function public.t_day_seen(uuid, date) to anon, authenticated, service_role;
