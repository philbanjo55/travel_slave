-- Streak on the range (Phil, 17 Dec 2026: "why did T say 92% clear today ... It had never had streaks that long ever";
-- backlog #49). Display only: the TEST app warns on today's day card and stop cards that T's number may read high while
-- the cameras see the peaks out over a band of cloud below the tops. T, its numbers and its plans do not change.
--
-- t_streak_now(trip) -> {streak, cams, of, at, read_at}:
--   the newest hour (within the last 90 min) in which >= 2 voting cameras within 50 km of the trip's stops have a
--   labelled daylight picture (not stale, not dark / camera problem);
--   streak = the cameras' majority says peaks visible (more visible than hidden) AND >= 2 of them have band_below_tops;
--   cams = how many show the band, of = how many cameras read that hour, at = that hour.
-- No such hour: {streak: false, cams: 0, of: 0, at: null}.
--
-- Emulator only: e2e_streak(streak, secs) forces the answer for the test robot trip for a while (table e2e_streak_force),
-- so the warning can be checked without the weather. It refuses every other trip.

create table if not exists e2e_streak_force (
  trip_id uuid primary key,
  streak boolean not null,
  cams int not null default 3,
  of_n int not null default 9,
  until timestamptz not null
);

create or replace function public.t_streak_now(p_trip uuid)
 returns jsonb
 language sql
 stable security definer
 set search_path to 'public'
as $function$
  with forced as (
    select f.* from e2e_streak_force f
     where f.trip_id = p_trip and p_trip = '7e57bed0-0000-4000-8000-000000000004'::uuid and f.until > now()
  ), pts as (
    select s.lat, s.lng from stops s where s.trip_id = p_trip and s.lat is not null and s.lng is not null
  ), cams as (
    select c.code from webcam_cameras c
     where c.votes and coalesce(c.active, true)
       and exists (select 1 from pts p
                    where sqrt(power((c.lat - p.lat) * 111, 2) + power((c.lng - p.lng) * 111 * cos(radians(p.lat)), 2)) < 50)
  ), fr as (
    select f.captured_at hr, f.camera_code, f.hills_visible, coalesce(f.band_below_tops, false) band
      from webcam_frames f join cams c on c.code = f.camera_code
     where f.captured_at > now() - interval '90 minutes' and f.captured_at <= now()
       and f.hills_visible is not null and not coalesce(f.stale, false)
       and coalesce(f.label, '') not in ('dark', 'camera_problem')
       and coalesce(f.sun_altitude, 1) > -3
  ), hrs as (
    select hr, count(distinct camera_code) n,
           count(distinct camera_code) filter (where hills_visible) vis,
           count(distinct camera_code) filter (where band) band
      from fr group by hr having count(distinct camera_code) >= 2
  ), best as (select * from hrs order by hr desc limit 1)
  select case
    when exists (select 1 from forced) then
      (select jsonb_build_object('streak', f.streak, 'cams', case when f.streak then f.cams else 0 end, 'of', f.of_n,
                                 'at', date_trunc('hour', now()), 'read_at', now(), 'test', true) from forced f)
    else coalesce(
      (select jsonb_build_object('streak', b.vis * 2 > b.n and b.band >= 2, 'cams', b.band, 'of', b.n, 'at', b.hr, 'read_at', now()) from best b),
      jsonb_build_object('streak', false, 'cams', 0, 'of', 0, 'at', null, 'read_at', now()))
  end
$function$;

create or replace function public.e2e_streak(p_streak boolean, p_secs integer default 300)
 returns jsonb
 language plpgsql
 security definer
 set search_path to 'public'
as $function$
declare e constant uuid := '7e57bed0-0000-4000-8000-000000000004';
begin
  if p_streak is null then
    update e2e_streak_force set until = now() where trip_id = e;
  else
    insert into e2e_streak_force (trip_id, streak, until) values (e, p_streak, now() + make_interval(secs => least(greatest(p_secs, 1), 1800)))
    on conflict (trip_id) do update set streak = excluded.streak, until = excluded.until;
  end if;
  return t_streak_now(e);
end $function$;

revoke all on function public.t_streak_now(uuid) from public;
grant execute on function public.t_streak_now(uuid) to anon, authenticated;
revoke all on function public.e2e_streak(boolean, integer) from public;
grant execute on function public.e2e_streak(boolean, integer) to anon, authenticated;
