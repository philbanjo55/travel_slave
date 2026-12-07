-- Score check (TEST app; Phil OK'd the mockup "Score check: did T's number hold up?", 7 Dec 2026): for every ended
-- daylight hour of a running trip, the peaks-out chance T SHOWED before that hour began, next to what the cameras saw.
-- The weather grid marks its past cells from it, and shows T's record this round; the day review grades each stop.
-- Display and record only: T reads none of it, no plan, no T config, no T run changes.
-- NOT APPLIED by the session that wrote it.

-- 1. Which side of the range a camera looks from. null = the trip's own side (for the Tetons: Jackson Hole, where Phil
--    shoots); 'far' = from the other side of the range (Idaho). On 7 Dec 2026, 8-11 AM MT, the 3 Idaho-side cameras saw
--    clear peaks above a valley cloud layer the 7 Jackson Hole cameras were under: the vote said hidden, rightly for Phil.
--    t_truth is unchanged (every voting camera still votes); the side only splits the counts kept below.
alter table public.webcam_cameras add column if not exists side text;
do $$
begin
  if not exists (select 1 from pg_constraint where conname = 'webcam_cameras_side_check') then
    alter table public.webcam_cameras add constraint webcam_cameras_side_check check (side is null or side in ('near', 'far'));
  end if;
end $$;
update public.webcam_cameras set side = 'far'
 where code in ('GT-IDAHO', 'GT-TARGHEE-SUMMIT', 'GT-TETONIA') and side is distinct from 'far';

-- 2. One row per trip and ended daylight hour (hr = the hour's start; the cameras' pictures of that hour slot).
--   said        T's peaks-out chance shown before the hour began: t_day_sky(trip, local date, null, hr), averaged over
--               the hour's 15-min slots, rounded. null = no number from before the hour (never a later build's number).
--   said_kind   that build's kind (forecast / morningf / earlyf / nowf ...), said_build its id
--   out         t_truth 'a' = 0 (Phil's own sky report that hour first, else the voting cameras' majority + the airport)
--   cams        cameras that voted that hour (t_truth cams), cams_out how many of them saw the peaks
--   near_n / near_out, far_n / far_out   the same cameras split by webcam_cameras.side (far = 'far', near = the rest)
--   phil        Phil's own report that hour: 'out' / 'hidden' / null
create table if not exists public.t_hour_checks (
  trip_id    uuid not null references public.trips(id) on delete cascade,
  hr         timestamptz not null,
  said       int,
  said_kind  text,
  said_build uuid,
  out        boolean not null,
  cams       int not null default 0,
  cams_out   int not null default 0,
  near_n     int not null default 0,
  near_out   int not null default 0,
  far_n      int not null default 0,
  far_out    int not null default 0,
  phil       text,
  made_at    timestamptz not null default now(),
  primary key (trip_id, hr)
);

alter table public.t_hour_checks enable row level security;
grant select on public.t_hour_checks to anon, authenticated;
do $$
begin
  if not exists (select 1 from pg_policies where schemaname = 'public' and tablename = 't_hour_checks' and policyname = 'app_read') then
    create policy app_read on public.t_hour_checks for select to anon, authenticated using (true);
  end if;
end $$;

-- 3. Fill (upsert) the ended daylight hours of one trip between p_from and p_to (p_to is cut at now()).
--    Daylight = the hours that hold a slot of the day's sky (t_day_sky), like the weather grid's hours. An hour with no
--    camera answer (t_truth 'a' null: dark, fewer than 2 cameras, no report) is left out; a later call fills it once
--    the pictures are read (the hourly job looks back 3 hours). Returns the number of rows written.
--    Cost: one t_day_sky per local day, then per hour one t_truth and one t_day_sky (about 0.1 s each).
--    Hours are whole UTC hours: every trip zone in use (America/Denver, Atlantic/Faroe) is a whole-hour offset.
create or replace function public.t_hour_check_fill(p_trip uuid, p_from timestamptz, p_to timestamptz)
returns int
language plpgsql security definer
set search_path = public
set timezone = 'UTC'
as $$
declare
  v_tz text; v_slat double precision; v_slng double precision;
  v_to timestamptz := least(coalesce(p_to, now()), now());
  v_d date; v_day jsonb; v_lo timestamptz; v_hi timestamptz; v_hr timestamptz;
  v_tr jsonb; v_sky jsonb; v_said int; v_kind text; v_build uuid;
  v_nn int; v_no int; v_fn int; v_fo int;
  v_n int := 0;
begin
  if p_trip is null or p_from is null or p_from >= v_to then return 0; end if;
  select coalesce(t.timezone, 'UTC') into v_tz from trips t where t.id = p_trip;
  if v_tz is null then return 0; end if;
  select s.lat, s.lng into v_slat, v_slng
    from replay_places p join metar_stations s on s.icao = p.station where p.trip_id = p_trip limit 1;

  for v_d in select g::date from generate_series((p_from at time zone v_tz)::date, (v_to at time zone v_tz)::date, interval '1 day') g loop
    v_day := t_day_sky(p_trip, v_d, null, null);
    continue when v_day is null or jsonb_typeof(v_day -> 'slots') <> 'array' or jsonb_array_length(v_day -> 'slots') = 0;
    select date_trunc('hour', min((s ->> 't')::timestamptz)), max((s ->> 't')::timestamptz)
      into v_lo, v_hi from jsonb_array_elements(v_day -> 'slots') s;

    for v_hr in select g from generate_series(greatest(v_lo, date_trunc('hour', p_from)), least(v_hi, v_to - interval '1 hour'), interval '1 hour') g loop
      v_tr := t_truth(p_trip, v_hr, null::double precision, null::double precision);
      continue when v_tr ->> 'a' is null;

      -- T's number as shown before the hour began (t_day_sky's plan made at or before v_hr; its fallbacks can find a
      -- newer build when no plan of the day was made yet: then there is no number from before the hour)
      v_said := null; v_kind := null; v_build := null;
      v_sky := t_day_sky(p_trip, v_d, null, v_hr);
      if v_sky is not null and (v_sky ->> 'made')::timestamptz <= v_hr then
        select round(avg((s ->> 'out')::numeric))::int into v_said
          from jsonb_array_elements(v_sky -> 'slots') s
         where (s ->> 't')::timestamptz >= v_hr and (s ->> 't')::timestamptz < v_hr + interval '1 hour';
        if v_said is not null then
          v_kind := v_sky ->> 'kind';
          v_build := nullif(v_sky ->> 'build', '')::uuid;
        end if;
      end if;

      -- the cameras of t_truth (same filters), split by side
      select count(*) filter (where coalesce(c.side, 'near') <> 'far'),
             count(*) filter (where coalesce(c.side, 'near') <> 'far' and f.hills_visible),
             count(*) filter (where c.side = 'far'),
             count(*) filter (where c.side = 'far' and f.hills_visible)
        into v_nn, v_no, v_fn, v_fo
        from webcam_frames f join webcam_cameras c on c.code = f.camera_code
       where v_slat is not null
         and f.captured_at = v_hr and f.hills_visible is not null and not coalesce(f.stale, false)
         and coalesce(f.label, '') not in ('dark', 'camera_problem')
         and sqrt(power((c.lat - v_slat) * 111, 2) + power((c.lng - v_slng) * 111 * cos(radians(v_slat)), 2)) < 80;

      insert into t_hour_checks as h (trip_id, hr, said, said_kind, said_build, out, cams, cams_out,
                                      near_n, near_out, far_n, far_out, phil, made_at)
      values (p_trip, v_hr, v_said, v_kind, v_build, (v_tr ->> 'a')::int = 0,
              coalesce((v_tr ->> 'cams')::int, 0), coalesce((v_tr ->> 'cams')::int, 0) - coalesce((v_tr ->> 'cams_hidden')::int, 0),
              coalesce(v_nn, 0), coalesce(v_no, 0), coalesce(v_fn, 0), coalesce(v_fo, 0),
              case (v_tr ->> 'phil')::int when 1 then 'hidden' when 0 then 'out' end, now())
      on conflict (trip_id, hr) do update set
        said = excluded.said, said_kind = excluded.said_kind, said_build = excluded.said_build, out = excluded.out,
        cams = excluded.cams, cams_out = excluded.cams_out, near_n = excluded.near_n, near_out = excluded.near_out,
        far_n = excluded.far_n, far_out = excluded.far_out, phil = excluded.phil, made_at = excluded.made_at;
      v_n := v_n + 1;
    end loop;
  end loop;
  return v_n;
end $$;

revoke all on function public.t_hour_check_fill(uuid, timestamptz, timestamptz) from public, anon, authenticated;
grant execute on function public.t_hour_check_fill(uuid, timestamptz, timestamptz) to service_role;

-- 4. The hourly job: the last 3 ended hours of every trip T plans whose dates hold today (in the trip's own zone).
--    One trip's failure is logged and does not stop the others.
create or replace function public.t_hour_checks_tick()
returns int
language plpgsql security definer
set search_path = public
as $$
declare r record; v_n int := 0;
begin
  for r in
    select t.id from planner_t_trips p join trips t on t.id = p.trip_id
     where (now() at time zone coalesce(t.timezone, 'UTC'))::date between t.start_date and t.end_date
  loop
    begin
      v_n := v_n + t_hour_check_fill(r.id, date_trunc('hour', now()) - interval '3 hours', now());
    exception when others then
      insert into app_logs (level, message, data)
      values ('warning', 't_hour_checks_tick', jsonb_build_object('trip', r.id, 'error', sqlerrm));
    end;
  end loop;
  return v_n;
end $$;

revoke all on function public.t_hour_checks_tick() from public, anon, authenticated;
grant execute on function public.t_hour_checks_tick() to service_role;

-- :24, after t-checks-hourly (:23); an hour's pictures are taken at :37 and read within minutes, so the hour just
-- ended is graded at :24 of the next hour and re-graded twice more (late labels, a later sky report).
select cron.schedule('t-hour-checks', '24 * * * *', $$select public.t_hour_checks_tick()$$);

-- 5. The app's read (anon key; t_hour_checks also has an app_read policy, this adds the trip's zone, the local date and
--    hour of each row, and the record). Read only.
--   t_score_check(trip, from date?, to date?) ->
--     {tz, far_name, hours: [{hr, date, hour, said, kind, out, cams, cams_out, near_n, near_out, far_n, far_out, phil}],
--      record: {since, n, bands: [{lo, hi, n, out}]}}
--   hours: rows whose LOCAL date is in [from (default the trip's first day), to (default today in the trip's zone)],
--          at most 31 days, in time order.
--   record: every graded hour with a number since the trip's first day (for a practice trip: the current round's
--          first day), in three bands of what T said: 80-100, 40-79, 0-39; n = hours, out = hours the peaks were out.
--   far_name: what to call the 'far' cameras' side on this trip ('Idaho side' for a KJAC trip, else 'far side').
create or replace function public.t_score_check(p_trip uuid, p_from date default null, p_to date default null)
returns jsonb
language sql stable security definer
set search_path = public
as $$
  with t as (
    select coalesce(t.timezone, 'UTC') z, t.start_date s0,
           (select p.station from replay_places p where p.trip_id = t.id limit 1) st
      from trips t where t.id = p_trip
  ), rng as (
    select coalesce(p_from, t.s0) a,
           least(coalesce(p_to, (now() at time zone t.z)::date), coalesce(p_from, t.s0) + 30) b
      from t
  ), rows_ as materialized (
    select c.*, (c.hr at time zone t.z)::date d, extract(hour from (c.hr at time zone t.z))::int h
      from t_hour_checks c cross join t
     where c.trip_id = p_trip and c.hr >= ((select least(a, t.s0) from rng) - 1)::timestamp at time zone 'UTC'
  ), bands as (
    select * from (values (80, 100, 1), (40, 79, 2), (0, 39, 3)) v(lo, hi, k)
  )
  select jsonb_build_object(
    'tz', (select z from t),
    'far_name', case (select st from t) when 'KJAC' then 'Idaho side' else 'far side' end,
    'hours', coalesce((
      select jsonb_agg(jsonb_build_object(
               'hr', r.hr, 'date', r.d, 'hour', r.h, 'said', r.said, 'kind', r.said_kind, 'out', r.out,
               'cams', r.cams, 'cams_out', r.cams_out, 'near_n', r.near_n, 'near_out', r.near_out,
               'far_n', r.far_n, 'far_out', r.far_out, 'phil', r.phil) order by r.hr)
        from rows_ r, rng where r.d between rng.a and rng.b), '[]'::jsonb),
    'record', jsonb_build_object(
      'since', (select s0 from t),
      'n', (select count(*) from rows_ r, t where r.d >= t.s0 and r.said is not null),
      'bands', (select jsonb_agg(jsonb_build_object('lo', b.lo, 'hi', b.hi,
                        'n', (select count(*) from rows_ r, t where r.d >= t.s0 and r.said between b.lo and b.hi),
                        'out', (select count(*) from rows_ r, t where r.d >= t.s0 and r.said between b.lo and b.hi and r.out)) order by b.k)
                  from bands b)))
  where exists (select 1 from t)
$$;

revoke all on function public.t_score_check(uuid, date, date) from public;
grant execute on function public.t_score_check(uuid, date, date) to anon, authenticated, service_role;
