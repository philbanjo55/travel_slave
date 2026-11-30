-- Bench kit (30 Nov 2026, Phil: "look for improvements on how we test and put thru the paces ... easier to
-- iterate and more full scale full trip edge case / full range testing").
-- What it fixes (audit of 30 Nov, docs/tests/TESTING.md):
--  1. bench configs were hand-copied from older configs and drifted from live T (wkN56 lacked early / vfit / wx,
--     the tf* configs carried an old gear list): bench_config_from_live() derives a bench config from the trip's
--     own planner_t_trips row, bench_start() queues it.
--  2. a broken switch burned whole runs (light_tb lead bits: 172 runs failed; clear_hold v1: 56 weeks, no effect):
--     bench_start() runs a few pilot weeks first and bench_gate_tick() releases the rest only when the pilots
--     finish clean (and, with expect_change, only when plans differ from the base).
--  3. the scoreboard (GOD, then S, then A ... good shots a week) lived in a scratchpad script: bench_board(),
--     bench_ladder().
--  4. hard rules were only checked on nights with notes: bench_audit() checks every night of a config
--     (unfinished weeks, no route, overlaps, drives, dark, 03:45, ski-rental window, nailed places planned again).
--  5. named week sets (bench_weeks): winter 56, oct 10, nov 10, and 'edge' = 12 winter weeks picked by sky.

create table if not exists public.bench_weeks (
  set_name text not null, trip_id uuid not null references public.trips(id), start_date date not null,
  trip_dates date[] not null, nights int not null, note text,
  primary key (set_name, trip_id, start_date));

insert into public.bench_weeks (set_name, trip_id, start_date, trip_dates, nights)
select x.set_name, r.trip_id, r.start_date, r.trip_dates, r.nights
  from (values ('winter', 'wkA56'), ('oct', 'lbA_oct'), ('nov', 'lbA_nov')) x(set_name, cfg)
  join public.replay_runs r on r.config ->> 'name' = x.cfg
on conflict do nothing;

-- Edge weeks: daily share of 8 AM - 4 PM hours with the peaks out (camera vote), Mon .. Sun of the trip.
insert into public.bench_weeks (set_name, trip_id, start_date, trip_dates, nights, note)
select 'edge', w.trip_id, w.start_date, w.trip_dates, w.nights, e.note
  from (values
    ('2024-12-25'::date, 'grey all week (0 0 0 0 22 0 0)'),
    ('2026-01-02', 'grey all week, other winter (0 33 0 0 0 0 0)'),
    ('2026-01-12', 'clear all week (100 89 100 78 100 100 100)'),
    ('2024-12-01', 'clear all week (56 100 100 100 100 100 100)'),
    ('2024-12-15', 'grey 4 days then clear 3 (0 0 0 0 100 100 100)'),
    ('2026-01-06', 'grey 4 days then clearing (0 0 0 0 67 100 100)'),
    ('2025-12-13', 'clear 4 days then grey (100 100 100 100 0 13 0)'),
    ('2025-01-14', 'flips every day (0 78 33 0 89 0 100)'),
    ('2025-01-18', 'flips every day (89 0 100 100 25 89 0)'),
    ('2024-12-13', 'only the flight-home day is clear (0 0 0 0 0 0 100)'),
    ('2025-12-03', 'only the arrival day is clear (100 0 0 0 11 0 0)'),
    ('2024-12-23', 'only the ski-pickup day is clear (0 100 0 0 0 0 22)')) e(start_date, note)
  join public.bench_weeks w on w.set_name = 'winter' and w.start_date = e.start_date
on conflict do nothing;

create table if not exists public.bench_gates (
  name text primary key, trip_id uuid not null, base text, extra jsonb not null default '{}', sets text[] not null,
  expect_change boolean not null default false, state text not null default 'pilot', note text,
  pilot jsonb, result jsonb, created_at timestamptz not null default now(), updated_at timestamptz not null default now());

-- The live planner's switches as a bench config: the trip's own planner_t_trips row, less what only a live run
-- uses, plus the bench settings (test lane, walk the trip from the truth, camera vote as judge, fast chaining).
create or replace function public.bench_config_from_live(p_trip uuid, p_extra jsonb default '{}')
returns jsonb language sql stable set search_path to public as $fn$
  select (config - array['publish', 'tell', 'refresh', 'one_pass', 'fc_live', 'fc_live_days', 'plan_local', 'stagger_min', 'version', 'live', 'local', 'name'])
         || jsonb_build_object('lane', 'lab', 'walk', true, 'truth_vote', true, 'chain', true, 'chain_nights', true)
         || coalesce(p_extra, '{}'::jsonb)
    from planner_t_trips where trip_id = p_trip
$fn$;

-- Nights whose plan (which stops, at what times) differs between two configs, over the weeks both have.
create or replace function public.bench_diff_nights(p_a text, p_b text, p_kind text default 'mrmc')
returns table(nights int, changed int) language sql stable set search_path to public as $fn$
  with x as (
    select (select jsonb_agg(jsonb_build_array(e ->> 'stop_id', e ->> 'start') order by e ->> 'start') from jsonb_array_elements(da.visits) e) va,
           (select jsonb_agg(jsonb_build_array(e ->> 'stop_id', e ->> 'start') order by e ->> 'start') from jsonb_array_elements(db.visits) e) vb
      from replay_runs ra join replay_run_days da on da.run_id = ra.id and da.kind = p_kind
      join replay_runs rb on rb.trip_id = ra.trip_id and rb.start_date = ra.start_date and rb.config ->> 'name' = p_b
      join replay_run_days db on db.run_id = rb.id and db.kind = p_kind and db.night = da.night
     where ra.config ->> 'name' = p_a)
  select count(*)::int, (count(*) filter (where va is distinct from vb))::int from x
$fn$;

-- One row per finished week: places with a good shot (truth >= 0.6) per rating, places visited.
create or replace function public.bench_weeks_scored(p_name text, p_kind text default 'mrmc')
returns table(wk date, god int, s int, a int, b int, c int, good int, places int, all_gods boolean)
language sql stable set search_path to public as $fn$
  with v as (
    select x.start_date wk, lower(trim(st.name)) place, ss.tier, (e ->> 'truth')::numeric truth
      from replay_runs x join replay_run_days d on d.run_id = x.id and d.kind = p_kind
      cross join jsonb_array_elements(d.visits) e
      join stops st on st.id = (e ->> 'stop_id')::uuid
      join solver_stop_settings ss on ss.stop_id = st.id
     where x.config ->> 'name' = p_name and x.status = 'done' and ss.tier is not null),
  p as (select wk, place, max(tier) tier, max(truth) best from v group by 1, 2),
  ng as (select count(distinct lower(trim(s.name))) n from stops s join days d on d.id = s.day_id join solver_stop_settings ss on ss.stop_id = s.id
          where d.trip_id = (select trip_id from replay_runs where config ->> 'name' = p_name limit 1) and ss.tier = 'GOD')
  select r.start_date,
         (count(*) filter (where p.tier = 'GOD' and p.best >= 0.6))::int, (count(*) filter (where p.tier = 'S' and p.best >= 0.6))::int,
         (count(*) filter (where p.tier = 'A' and p.best >= 0.6))::int, (count(*) filter (where p.tier = 'B' and p.best >= 0.6))::int,
         (count(*) filter (where p.tier = 'C' and p.best >= 0.6))::int, (count(*) filter (where p.best >= 0.6))::int, count(p.place)::int,
         count(*) filter (where p.tier = 'GOD' and p.best >= 0.6) = (select n from ng)
    from replay_runs r left join p on p.wk = r.start_date
   where r.config ->> 'name' = p_name and r.status = 'done' group by r.start_date
$fn$;

-- The scoreboard: per config, good shots a week by rating (the ladder: GOD first, then S, then A ...).
create or replace function public.bench_board(p_names text[], p_kind text default 'mrmc')
returns table(name text, weeks int, runs int, god numeric, s numeric, a numeric, b numeric, c numeric, good numeric, places numeric, all_gods_weeks int, rule_breaks int)
language sql stable set search_path to public as $fn$
  select n, (select count(*)::int from bench_weeks_scored(n, p_kind)), (select count(*)::int from replay_runs where config ->> 'name' = n),
         w.god, w.s, w.a, w.b, w.c, w.good, w.places, w.ag,
         (select coalesce(sum(nights), 0)::int from bench_audit(n, p_kind) where level = 'rule')
    from unnest(p_names) n
    left join lateral (select round(avg(god), 2) god, round(avg(s), 2) s, round(avg(a), 2) a, round(avg(b), 2) b, round(avg(c), 2) c,
                              round(avg(good), 2) good, round(avg(places), 2) places, (count(*) filter (where all_gods))::int ag
                         from bench_weeks_scored(n, p_kind)) w on true
$fn$;

-- B against A, week by week (weeks both finished): the change in good shots a week per rating, +/- one standard error.
create or replace function public.bench_ladder(p_a text, p_b text, p_kind text default 'mrmc')
returns table(weeks int, d_god numeric, se_god numeric, d_s numeric, se_s numeric, d_a numeric, se_a numeric, d_b numeric, se_b numeric,
              d_c numeric, se_c numeric, d_good numeric, se_good numeric, d_places numeric, d_all_gods_weeks int, better int, worse int, changed_nights int, nights int)
language sql stable set search_path to public as $fn$
  with pr as (
    select y.god - x.god dgod, y.s - x.s ds, y.a - x.a da, y.b - x.b db, y.c - x.c dc, y.good - x.good dgood, y.places - x.places dpl,
           y.all_gods::int - x.all_gods::int dall
      from bench_weeks_scored(p_a, p_kind) x join bench_weeks_scored(p_b, p_kind) y using (wk))
  select count(*)::int,
         round(avg(dgod), 3), round((stddev(dgod) / sqrt(count(*)))::numeric, 3), round(avg(ds), 3), round((stddev(ds) / sqrt(count(*)))::numeric, 3),
         round(avg(da), 3), round((stddev(da) / sqrt(count(*)))::numeric, 3), round(avg(db), 3), round((stddev(db) / sqrt(count(*)))::numeric, 3),
         round(avg(dc), 3), round((stddev(dc) / sqrt(count(*)))::numeric, 3), round(avg(dgood), 2), round((stddev(dgood) / sqrt(count(*)))::numeric, 2),
         round(avg(dpl), 2), sum(dall)::int,
         -- better / worse by the ladder: the first rating that differs decides the week
         (count(*) filter (where dgod > 0 or (dgod = 0 and (ds > 0 or (ds = 0 and (da > 0 or (da = 0 and db + dc > 0)))))))::int,
         (count(*) filter (where dgod < 0 or (dgod = 0 and (ds < 0 or (ds = 0 and (da < 0 or (da = 0 and db + dc < 0)))))))::int,
         (select changed from bench_diff_nights(p_b, p_a, p_kind)), (select nights from bench_diff_nights(p_b, p_a, p_kind))
    from pr
$fn$;

create or replace function public.bench_audit(p_name text, p_kind text default 'mrmc')
returns table(chk text, level text, nights int, weeks int, eg text)
language sql stable set search_path to public, extensions as $fn$
  with runs as (
    select r.id, r.start_date wk, r.trip_id, r.config, r.status, r.note, r.nights, coalesce(t.timezone, 'UTC') tz
      from replay_runs r join trips t on t.id = r.trip_id where r.config ->> 'name' = p_name),
  nights as (
    select r.wk, r.trip_id, r.config, r.tz, d.night, d.trip_date, d.visits, d.stats
      from runs r join replay_run_days d on d.run_id = r.id and d.kind = p_kind),
  v as (
    select n.wk, n.night, n.trip_date, n.tz, n.config, e.v ->> 'name' name, (e.v ->> 'stop_id')::uuid stop_id,
           (e.v ->> 'start')::timestamptz st, (e.v ->> 'end')::timestamptz en,
           coalesce((e.v ->> 'booked')::boolean, false) booked, (e.v ->> 'truth')::numeric truth
      from nights n cross join lateral jsonb_array_elements(coalesce(n.visits, '[]'::jsonb)) e(v)),
  vs as (
    select v.*, ss.tier, coalesce(ss.once, false) once, s.lat, s.lng,
           lag(v.en) over w prev_en, lag(v.stop_id) over w prev_stop, lag(v.booked) over w prev_booked, lag(v.name) over w prev_name
      from v left join stops s on s.id = v.stop_id left join solver_stop_settings ss on ss.stop_id = v.stop_id
    window w as (partition by v.wk, v.night order by v.st)),
  dm as materialized (
    select from_stop_id f, to_stop_id t, minutes m from solver_drive_matrix where trip_id = (select trip_id from runs limit 1)),
  gods as (
    select distinct s.name from stops s join days d on d.id = s.day_id join solver_stop_settings ss on ss.stop_id = s.id
     where d.trip_id = (select trip_id from runs limit 1) and ss.tier = 'GOD'),
  flags as (
    select 'unfinished_week' chk, 'rule' level, r.wk, null::int night, 'week ' || r.wk || ': ' || (select count(*) from nights n where n.wk = r.wk) || ' of ' || r.nights || ' nights planned (' || r.status || coalesce(': ' || r.note, '') || ')' eg
      from runs r where r.status not in ('done', 'held') or (r.status = 'done' and (select count(*) from nights n where n.wk = r.wk) < r.nights)
    union all
    select 'no_route' chk, 'rule' level, wk, night, 'week ' || wk || ' ' || trip_date || ': ' || coalesce(stats ->> 'why', stats ->> 'error') eg
      from nights where stats ? 'error'
    union all
    select 'overlap', 'rule', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' starts before ' || prev_name || ' ends'
      from vs where prev_en is not null and st < prev_en - interval '1 minute' and not (booked and prev_booked)
    union all
    select 'drive_too_short', 'rule', vs.wk, vs.night, 'week ' || vs.wk || ' ' || vs.trip_date || ': ' || vs.prev_name || ' -> ' || vs.name || ' needs ' || dm.m || ' min, plan leaves ' || round(extract(epoch from vs.st - vs.prev_en) / 60) || ' min'
      from vs join dm on dm.f = vs.prev_stop and dm.t = vs.stop_id
     where vs.prev_stop <> vs.stop_id and not (vs.booked and vs.prev_booked) and vs.st < vs.prev_en + make_interval(mins => dm.m - 2)
    union all
    select 'after_dark', 'rule', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' ends ' || to_char(en at time zone tz, 'HH12:MI AM')
      from vs where not booked and tier is not null and lat is not null and (sun_position(en, lat, lng)).altitude < -7
    union all
    select 'before_0345', 'rule', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' starts ' || to_char(st at time zone tz, 'HH12:MI AM')
      from vs where not booked and tier is not null and (st at time zone tz)::time < time '03:45'
    union all
    select 'gear_window', 'rule', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' ' || to_char(st at time zone tz, 'HH12:MI AM') || ' is outside the ski-rental window'
      from vs where config -> 'gear' -> 'stops' ? stop_id::text
       and (trip_date + (st at time zone tz)::time < ((config #>> '{gear,from,date}') || ' ' || (config #>> '{gear,from,time}'))::timestamp
         or trip_date + (en at time zone tz)::time > ((config #>> '{gear,to,date}') || ' ' || (config #>> '{gear,to,time}'))::timestamp)
    union all
    select case when a.once then 'once_again_after_nailed' else 'nailed_again' end, 'rule', a.wk, a.night,
           'week ' || a.wk || ' ' || a.trip_date || ': ' || a.name || ' planned again after it was nailed'
      from vs a where a.tier is not null and not a.booked
       and exists (select 1 from vs b where b.wk = a.wk and b.night < a.night and b.name = a.name and b.truth >= coalesce((a.config ->> 'walk_nail')::numeric, 0.9))
    union all
    select 'once_again_after_got', 'info', a.wk, a.night, 'week ' || a.wk || ' ' || a.trip_date || ': ' || a.name || ' (once only) planned again after a good shot'
      from vs a where a.once and not a.booked
       and exists (select 1 from vs b where b.wk = a.wk and b.night < a.night and b.name = a.name and b.truth >= 0.6)
       and not exists (select 1 from vs b where b.wk = a.wk and b.night < a.night and b.name = a.name and b.truth >= coalesce((a.config ->> 'walk_nail')::numeric, 0.9))
    union all
    select 'twice_a_day', 'info', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' twice, with other stops between'
      from (select wk, night, trip_date, name, count(*) c, bool_or(prev_name is distinct from name and rn > 1) apart
              from (select vs.*, row_number() over (partition by wk, night, name order by st) rn from vs where tier is not null and not booked) x
             group by 1, 2, 3, 4) y where c > 1 and apart
    union all
    select 'empty_day', 'info', n.wk, n.night, 'week ' || n.wk || ' ' || n.trip_date || ': no rated stop planned'
      from nights n where not (n.stats ? 'error') and not coalesce(n.config -> 'fixed_days' ? n.trip_date::text, false)
       and not exists (select 1 from vs where vs.wk = n.wk and vs.night = n.night and vs.tier is not null and not vs.booked)
    union all
    select 'god_never_planned', 'info', w.wk, null::int, 'week ' || w.wk || ': ' || g.name || ' is in no day of the week'
      from (select wk from runs where status = 'done') w cross join gods g
     where not exists (select 1 from vs where vs.wk = w.wk and vs.name = g.name)
  )
  select chk, level, count(*)::int, count(distinct wk)::int, min(eg) from flags group by 1, 2 order by 2 desc, 3 desc
$fn$;;

-- Queue a bench config made from the live planner (+ p_extra switches / note fixtures) on named week sets.
-- p_pilot weeks (edge weeks first) start at once, the rest wait as 'held' until bench_gate_tick() lets them in.
create or replace function public.bench_start(p_name text, p_trip uuid, p_extra jsonb default '{}', p_sets text[] default array['winter'],
                                              p_base text default null, p_pilot int default 2, p_expect_change boolean default false)
returns jsonb language plpgsql set search_path to public as $fn$
declare v_cfg jsonb; v_all int; v_go int;
begin
  if exists (select 1 from replay_runs where config ->> 'name' = p_name) or exists (select 1 from bench_gates where name = p_name) then
    raise exception 'bench config % already exists: pick a new name', p_name;
  end if;
  v_cfg := bench_config_from_live(p_trip, p_extra);
  if v_cfg is null then raise exception 'trip % has no planner_t_trips row', p_trip; end if;
  v_cfg := v_cfg || jsonb_build_object('name', p_name);
  with w as (
    select distinct on (start_date) start_date, trip_dates, nights,
           exists (select 1 from bench_weeks e where e.set_name = 'edge' and e.trip_id = p_trip and e.start_date = b.start_date) edge
      from bench_weeks b where b.trip_id = p_trip and b.set_name = any(p_sets) order by start_date),
  o as (select *, row_number() over (order by edge desc, start_date) rn from w),
  ins as (
    insert into replay_runs (trip_id, start_date, trip_dates, nights, config, status, night)
    select p_trip, start_date, trip_dates, nights, v_cfg, case when p_pilot <= 0 or rn <= p_pilot then 'queued' else 'held' end, 0 from o
    returning status)
  select count(*), count(*) filter (where status = 'queued') into v_all, v_go from ins;
  if v_all = 0 then raise exception 'no weeks in sets % for trip %', p_sets, p_trip; end if;
  insert into bench_gates (name, trip_id, base, extra, sets, expect_change, state)
  values (p_name, p_trip, p_base, coalesce(p_extra, '{}'), p_sets, p_expect_change, case when v_go = v_all then 'released' else 'pilot' end);
  return jsonb_build_object('name', p_name, 'weeks', v_all, 'started', v_go, 'held', v_all - v_go, 'config', v_cfg);
end $fn$;

-- The gate (cron bench-gate, every 2 min): pilots done and clean -> the held weeks start; a pilot that stays in
-- error, breaks a hard rule, or (expect_change) plans exactly like the base -> the rest stays held and the gate
-- says why. When every week is done: the result (board, ladder vs the base, audit) is stored on the gate.
create or replace function public.bench_gate_tick() returns int language plpgsql set search_path to public as $fn$
declare g record; v_done int; v_err int; v_run int; v_held int; v_rule int; v_chg int; v_n int; v_note text; v_moved int := 0;
begin
  for g in select * from bench_gates where state in ('pilot', 'released') loop
    select count(*) filter (where status = 'done'), count(*) filter (where status = 'error' and updated_at < now() - interval '12 minutes'),
           count(*) filter (where status in ('queued', 'running') or (status = 'error' and updated_at >= now() - interval '12 minutes')),
           count(*) filter (where status = 'held'), min(note) filter (where status = 'error')
      into v_done, v_err, v_run, v_held, v_note from replay_runs where config ->> 'name' = g.name;
    if g.state = 'pilot' then
      if v_err > 0 then
        update replay_runs set status = 'stopped', note = 'pilot failed', updated_at = now() where config ->> 'name' = g.name and status = 'held';
        update bench_gates set state = 'failed', note = 'a pilot week failed: ' || coalesce(v_note, '?'), updated_at = now() where name = g.name;
        v_moved := v_moved + 1;
      elsif v_run = 0 and v_done > 0 then
        select coalesce(sum(nights), 0) into v_rule from bench_audit(g.name) where level = 'rule';
        if g.base is not null then select changed, nights into v_chg, v_n from bench_diff_nights(g.name, g.base); end if;
        update bench_gates set pilot = jsonb_build_object('weeks', v_done, 'rule_breaks', v_rule, 'changed_nights', v_chg, 'nights', v_n,
                 'audit', (select jsonb_agg(to_jsonb(a)) from bench_audit(g.name) a)), updated_at = now() where name = g.name;
        if v_rule > 0 then
          update bench_gates set state = 'rule_break', note = 'the pilot weeks break a hard rule: see pilot.audit (bench_release(name) to run the rest anyway)' where name = g.name;
        elsif g.expect_change and g.base is not null and coalesce(v_chg, 0) = 0 then
          update bench_gates set state = 'no_effect', note = 'the pilot weeks plan exactly like ' || g.base || ': the switch does nothing there (bench_release(name) to run the rest anyway)' where name = g.name;
        else
          update replay_runs set status = 'queued', updated_at = now() where config ->> 'name' = g.name and status = 'held';
          update bench_gates set state = 'released', updated_at = now() where name = g.name;
        end if;
        v_moved := v_moved + 1;
      end if;
    elsif v_run = 0 and v_held = 0 and v_done > 0 then
      update bench_gates set state = 'done', updated_at = now(),
             note = case when v_err > 0 then v_err || ' week(s) ended in error: ' || coalesce(v_note, '?') end,
             result = jsonb_build_object(
               'board', (select to_jsonb(b) from bench_board(array[g.name]) b),
               'vs_base', case when g.base is not null then (select to_jsonb(l) from bench_ladder(g.base, g.name) l) end,
               'audit', (select jsonb_agg(to_jsonb(a)) from bench_audit(g.name) a))
       where name = g.name;
      v_moved := v_moved + 1;
    end if;
  end loop;
  return v_moved;
end $fn$;

-- Let a held config run anyway (after a 'no_effect' or 'rule_break' stop that was expected).
create or replace function public.bench_release(p_name text) returns int language plpgsql set search_path to public as $fn$
declare n int;
begin
  update replay_runs set status = 'queued', updated_at = now() where config ->> 'name' = p_name and status in ('held', 'stopped') and night = 0;
  get diagnostics n = row_count;
  update bench_gates set state = 'released', note = 'released by hand', updated_at = now() where name = p_name;
  return n;
end $fn$;

revoke all on function public.bench_start(text, uuid, jsonb, text[], text, int, boolean), public.bench_gate_tick(), public.bench_release(text) from public, anon, authenticated;

select cron.schedule('bench-gate', '*/2 * * * *', $$select public.bench_gate_tick()$$);
