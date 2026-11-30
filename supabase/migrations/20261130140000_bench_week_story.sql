-- Whole-week report (Phil, 30 Nov 2026: "see the true performance on T given a previous week's data. Not just a day
-- but the whole week"). bench_day_sky = each past day's sky (peaks hidden per daylight hour, camera vote else the
-- old truth), filled once per date by bench_sky_fill(trip). bench_week_story(name, week, kind) = one lived week as
-- JSON: per day the sky, each stop with what T said (chance) and what happened (truth). bench_week_table(t, own, hs)
-- = one row per week: the sky per day and good shots by rating for T, Phil's own list and T with a perfect forecast
-- (lab run config oracle + kind mc1: T's own rules and search on the weather that came).
create table if not exists public.bench_day_sky (
  trip_id uuid not null, day date not null, hid numeric, hours jsonb, primary key (trip_id, day));

create or replace function public.bench_sky_fill(p_trip uuid) returns integer
language plpgsql set search_path to 'public', 'extensions' as $fn$
declare v_n int;
begin
  with days as (
    select distinct b.start_date + g.i d from bench_weeks b cross join lateral generate_series(0, b.nights - 1) g(i)
     where b.trip_id = p_trip and not exists (select 1 from bench_day_sky k where k.trip_id = p_trip and k.day = b.start_date + g.i)),
  tz as (select coalesce(timezone, 'UTC') tz from trips where id = p_trip),
  hrs as materialized (
    select ds.d, g.hr, coalesce(o.hidden, t.hidden)::numeric hid
      from days ds
      join replay_places p on p.trip_id = p_trip
      join metar_stations s on s.icao = p.station
      cross join lateral generate_series(ds.d::timestamptz, ds.d::timestamptz + interval '23 hours', interval '1 hour') g(hr)
      left join replay_hidden_vote o on o.trip_id = p_trip and o.hr = g.hr
      left join replay_hidden_truth t on t.trip_id = p_trip and t.hr = g.hr
     where (select sp.altitude from sun_position(g.hr, s.lat, s.lng) sp) > 0 and coalesce(o.hidden, t.hidden) is not null),
  ins as (
    insert into bench_day_sky (trip_id, day, hid, hours)
    select p_trip, h.d, round(avg(h.hid), 2),
           jsonb_agg(jsonb_build_object('h', extract(hour from h.hr at time zone (select tz from tz))::int, 'hid', h.hid) order by h.hr)
      from hrs h group by h.d
    on conflict do nothing returning 1)
  select count(*) into v_n from ins;
  return v_n;
end $fn$;

create or replace function public.bench_week_story(p_name text, p_wk date, p_kind text default 'mrmc') returns jsonb
language sql stable set search_path to 'public', 'extensions' as $fn$
  with r as (
    select x.id, x.trip_id, x.config, x.status, coalesce(t.timezone, 'UTC') tz
      from replay_runs x join trips t on t.id = x.trip_id
     where x.config ->> 'name' = p_name and x.start_date = p_wk order by x.id desc limit 1)
  select jsonb_build_object('name', p_name, 'wk', p_wk, 'status', r.status, 'days', (
    select jsonb_agg(jsonb_build_object(
             'night', d.night, 'trip_date', d.trip_date, 'date', d.replay_date, 'hid', k.hid, 'hours', k.hours,
             'own', coalesce(r.config -> 'own_days' ? d.trip_date::text, false), 'points', d.realized,
             'no_route', d.stats ->> 'error',
             'visits', (select jsonb_agg(jsonb_build_object(
                           'name', e ->> 'name', 'tier', ss.tier, 'booked', coalesce((e ->> 'booked')::boolean, false),
                           'at', to_char((e ->> 'start')::timestamptz at time zone r.tz, 'FMHH12:MI AM'),
                           'to', to_char((e ->> 'end')::timestamptz at time zone r.tz, 'FMHH12:MI AM'),
                           'said', (e ->> 'chance')::numeric, 'truth', (e ->> 'truth')::numeric) order by (e ->> 'start')::timestamptz)
                          from jsonb_array_elements(coalesce(d.visits, '[]'::jsonb)) e
                          left join solver_stop_settings ss on ss.stop_id = (e ->> 'stop_id')::uuid)) order by d.night)
      from replay_run_days d left join bench_day_sky k on k.trip_id = r.trip_id and k.day = d.replay_date
     where d.run_id = r.id and d.kind = p_kind))
    from r
$fn$;

drop function if exists public.bench_week_table(text[], text[], text[]);
create or replace function public.bench_week_table(p_t text[], p_own text[], p_best text[])
returns table(wk date, sets text, sky text, clear_days int, grey_days int,
              t_god int, t_s int, t_a int, t_good int, t_places int,
              own_god int, own_s int, own_a int, own_good int,
              best_god int, best_s int, best_a int, best_good int)
language sql stable set search_path to 'public' as $fn$
  with t as (select s.* from unnest(p_t) n cross join lateral bench_weeks_scored(n, 'mrmc') s),
  o as (select s.* from unnest(p_own) n cross join lateral bench_weeks_scored(n, 'mrmc') s),
  h as (select s.* from unnest(p_best) n cross join lateral bench_weeks_scored(n, 'mc1') s),
  w as (select b.trip_id, b.start_date, b.nights, string_agg(b.set_name, ',' order by b.set_name) sets from bench_weeks b
         where b.trip_id = (select trip_id from replay_runs where config ->> 'name' = p_t[1] limit 1) group by 1, 2, 3),
  k as (select w.start_date,
               string_agg(case when s.hid is null then '?' when s.hid < 0.25 then 'C' when s.hid > 0.75 then 'G' else 'M' end, '' order by g.i) sky,
               count(*) filter (where s.hid < 0.25) c, count(*) filter (where s.hid > 0.75) g
          from w cross join lateral generate_series(0, w.nights - 1) g(i)
          left join bench_day_sky s on s.trip_id = w.trip_id and s.day = w.start_date + g.i group by 1)
  select w.start_date, w.sets, k.sky, k.c::int, k.g::int,
         t.god, t.s, t.a, t.good, t.places, o.god, o.s, o.a, o.good, h.god, h.s, h.a, h.good
    from w join k on k.start_date = w.start_date
    left join t on t.wk = w.start_date left join o on o.wk = w.start_date left join h on h.wk = w.start_date
   order by 1
$fn$;
