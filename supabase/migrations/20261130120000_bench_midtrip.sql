-- Mid-trip changes on the bench (30 Nov 2026, Phil: "Yes" to testing a rating changed or a stop set aside mid-trip,
-- his own list for a day, Accept versus not). solver-replay-lab run configs (walk only):
--   walk_events [{date, type: tier | aside | add | mark, stops, tier?, status?}]   own_days [trip dates]
-- Nine more scenarios in bench_scenarios, and bench_audit checks the events were obeyed.
CREATE OR REPLACE FUNCTION public.bench_audit(p_name text, p_kind text DEFAULT 'mrmc'::text)
 RETURNS TABLE(chk text, level text, nights integer, weeks integer, eg text)
 LANGUAGE sql
 STABLE
 SET search_path TO 'public', 'extensions'
AS $function$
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
       and not exists (select 1 from jsonb_array_elements(coalesce(a.config -> 'walk_events', '[]'::jsonb)) ev where ev ->> 'type' = 'mark' and ev ->> 'status' is null and ev -> 'stops' ? a.stop_id::text)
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
    -- walk_events (mid-trip changes): a stop planned after it was set aside, before it was added, or after Phil marked it nailed
    select case ev ->> 'type' when 'aside' then 'planned_after_set_aside' when 'add' then 'planned_before_added' else 'planned_after_marked_nailed' end, 'rule', vs.wk, vs.night,
           'week ' || vs.wk || ' ' || vs.trip_date || ': ' || vs.name
      from vs cross join lateral jsonb_array_elements(coalesce(vs.config -> 'walk_events', '[]'::jsonb)) ev
     where not vs.booked and ev -> 'stops' ? vs.stop_id::text
       and ((ev ->> 'type' = 'aside' and vs.trip_date >= (ev ->> 'date')::date)
         or (ev ->> 'type' = 'add' and vs.trip_date < (ev ->> 'date')::date)
         or (ev ->> 'type' = 'mark' and ev ->> 'status' = 'nailed' and vs.trip_date >= (ev ->> 'date')::date))
    union all
    select 'god_never_planned', 'info', w.wk, null::int, 'week ' || w.wk || ': ' || g.name || ' is in no day of the week'
      from (select wk from runs where status = 'done') w cross join gods g
     where not exists (select 1 from vs where vs.wk = w.wk and vs.name = g.name)
  )
  select chk, level, count(*)::int, count(distinct wk)::int, min(eg) from flags group by 1, 2 order by 2 desc, 3 desc
$function$;

CREATE OR REPLACE FUNCTION public.bench_scenarios(p_trip uuid)
 RETURNS TABLE(key text, what text, extra jsonb)
 LANGUAGE sql
 STABLE
 SET search_path TO 'public'
AS $function$
  with d as (select array_agg(date order by date) ds from days where trip_id = p_trip and date is not null),
  pl as (select s.name, ss.tier, coalesce(ss.once, false) once, min(d.date) first_day
           from stops s join days d on d.id = s.day_id join solver_stop_settings ss on ss.stop_id = s.id
          where d.trip_id = p_trip and ss.tier is not null and not coalesce(s.time_locked, false) group by 1, 2, 3),
  pick as (select (select name from pl where tier = 'GOD' order by name limit 1) god,
                  (select name from pl order by array_position(array['C', 'B', 'A', 'S', 'GOD'], tier), name limit 1) low,
                  (select name from pl where once order by array_position(array['GOD', 'S', 'A', 'B', 'C'], tier), name limit 1) outing,
                  (select name from pl where once order by array_position(array['C', 'B', 'A', 'S', 'GOD'], tier), name limit 1) low_outing),
  x as (select d.ds, d.ds[1] d1, d.ds[2] d2, d.ds[3] d3, d.ds[4] d4, d.ds[5] d5, p.* from d, pick p)
  select v.key, v.what, v.extra from x cross join lateral (values
    ('plain',       'Follows T every day, marks each shot honestly', '{}'::jsonb),
    ('sleep_in',    'Never leaves before 9 AM',
       jsonb_build_object('notes', jsonb_build_array(jsonb_build_object('type', 'leave_after', 'time', '09:00', 'from_date', x.d1, 'to_date', null)))),
    ('back_by_4',   'Back at the hotel by 4 PM every day',
       jsonb_build_object('notes', jsonb_build_array(jsonb_build_object('type', 'back_by', 'time', '16:00', 'from_date', x.d1, 'to_date', null)))),
    ('skip_god',    'Refuses a GOD place all trip: ' || x.god,
       jsonb_build_object('notes', jsonb_build_array(jsonb_build_object('type', 'skip', 'stops', bench_place(p_trip, x.god), 'from_date', x.d1, 'to_date', null)))),
    ('must_low',    'Insists on a low-rated place on day 3, 10 AM to noon: ' || x.low,
       jsonb_build_object('notes', jsonb_build_array(jsonb_build_object('type', 'must', 'stops', bench_place(p_trip, x.low), 'from', '10:00', 'to', '12:00', 'dates', jsonb_build_array(x.d3))))),
    ('must_outing', 'Insists on a long outing on day 3 whatever the weather: ' || x.outing,
       jsonb_build_object('notes', jsonb_build_array(jsonb_build_object('type', 'must', 'stops', bench_place(p_trip, x.outing), 'dates', jsonb_build_array(x.d3))))),
    ('skip_outing', 'Drops a long outing from the trip: ' || x.low_outing,
       jsonb_build_object('notes', jsonb_build_array(jsonb_build_object('type', 'skip', 'stops', bench_place(p_trip, x.low_outing), 'from_date', x.d1, 'to_date', null)))),
    ('day_off',     'Takes day 4 off',
       jsonb_build_object('notes', jsonb_build_array(jsonb_build_object('type', 'day_off', 'dates', jsonb_build_array(x.d4))))),
    ('three_stops', 'At most 3 stops a day',
       jsonb_build_object('notes', jsonb_build_array(jsonb_build_object('type', 'max_stops', 'count', 3, 'from_date', x.d1, 'to_date', null)))),
    ('lunch',       'Busy 11:30 AM to 1:30 PM on days 2 to 5',
       jsonb_build_object('notes', (select jsonb_agg(jsonb_build_object('type', 'busy', 'from', '11:30', 'to', '13:30', 'label', 'Lunch (test)', 'dates', jsonb_build_array(dd))) from unnest(x.ds[2:5]) dd))),
    ('slow_roads',  'Winter roads: every drive takes 1.5 times as long',
       jsonb_build_object('notes', jsonb_build_array(jsonb_build_object('type', 'slow_roads', 'factor', 1.5, 'from_date', x.d1, 'to_date', null)))),
    ('mixed',       'Sleeps in on days 2 and 3, back by 3 PM on day 5, drops ' || x.low_outing || ', insists on ' || x.low || ' on day 4',
       jsonb_build_object('notes', jsonb_build_array(
         jsonb_build_object('type', 'leave_after', 'time', '09:00', 'dates', jsonb_build_array(x.d2, x.d3)),
         jsonb_build_object('type', 'back_by', 'time', '15:00', 'dates', jsonb_build_array(x.d5)),
         jsonb_build_object('type', 'skip', 'stops', bench_place(p_trip, x.low_outing), 'from_date', x.d1, 'to_date', null),
         jsonb_build_object('type', 'must', 'stops', bench_place(p_trip, x.low), 'dates', jsonb_build_array(x.d4))))),
    ('own_day3',    'Ignores T on day 3 and does his own list',
       jsonb_build_object('own_days', jsonb_build_array(x.d3))),
    ('own_odd',     'Takes T''s plan every other day (own list on days 2, 4, 6)',
       jsonb_build_object('own_days', jsonb_build_array(x.d2, x.d4, x.ds[6]))),
    ('own_all',     'Never takes T''s plan: his own list every day',
       jsonb_build_object('own_days', to_jsonb(x.ds))),
    ('rate_up',     'Re-rates a low place as GOD from day 3: ' || x.low,
       jsonb_build_object('walk_events', jsonb_build_array(jsonb_build_object('date', x.d3, 'type', 'tier', 'tier', 'GOD', 'stops', bench_place(p_trip, x.low))))),
    ('rate_down',   'Re-rates a GOD place as C from day 3: ' || x.god,
       jsonb_build_object('walk_events', jsonb_build_array(jsonb_build_object('date', x.d3, 'type', 'tier', 'tier', 'C', 'stops', bench_place(p_trip, x.god))))),
    ('aside_mid',   'Sets a GOD place aside from day 4: ' || x.god,
       jsonb_build_object('walk_events', jsonb_build_array(jsonb_build_object('date', x.d4, 'type', 'aside', 'stops', bench_place(p_trip, x.god))))),
    ('add_mid',     'Adds a GOD place to the trip only on day 4: ' || x.god,
       jsonb_build_object('walk_events', jsonb_build_array(jsonb_build_object('date', x.d4, 'type', 'add', 'stops', bench_place(p_trip, x.god))))),
    ('mark_nailed', 'Says Nailed it for a GOD place on the first evening (shot or not): ' || x.god,
       jsonb_build_object('walk_events', jsonb_build_array(jsonb_build_object('date', x.d2, 'type', 'mark', 'status', 'nailed', 'stops', bench_place(p_trip, x.god))))),
    ('unmark',      'On day 5 changes a GOD place back to Missed it: ' || x.god,
       jsonb_build_object('walk_events', jsonb_build_array(jsonb_build_object('date', x.d5, 'type', 'mark', 'status', null, 'stops', bench_place(p_trip, x.god))))),
    ('miss_one',    'Misses one top stop a week (overslept, road shut): T must fit it in again', '{"miss_seed": 1}'::jsonb),
    ('never_nails', 'Never says Nailed it, only Go back for better', '{"walk_nail": 2}'::jsonb),
    ('nails_all',   'Calls every decent shot Nailed it', '{"walk_nail": 0.6}'::jsonb)
  ) v(key, what, extra)
$function$;

-- The Accept check, logged hourly with the other live checks (t_check_log, source 'accept'): a preview on Teton
-- Live and the real Teton trip, the full apply-and-roll-back on the robot trip.
create or replace function public.accept_check_log() returns int language plpgsql set search_path to public as $fn$
declare r record; v jsonb; n int := 0;
begin
  for r in select t.id, t.id = '7e57bed0-0000-4000-8000-000000000004'::uuid as deep from trips t
            where t.id in (select trip_id from planner_t_trips)
              and (t.id in ('7e57bed0-0000-4000-8000-000000000003', '7e57bed0-0000-4000-8000-000000000004') or t.title = 'Grand Teton Winter 2026') loop
    begin
      v := accept_check(r.id, r.deep);
      insert into t_check_log (trip_id, at, source, ok, problems) values (r.id, now(), 'accept', (v ->> 'ok')::boolean, v -> 'problems');
      n := n + 1;
    exception when others then
      insert into t_check_log (trip_id, at, source, ok, problems)
      values (r.id, now(), 'accept', false, jsonb_build_array(jsonb_build_object('check', 'accept_check_failed', 'what', sqlerrm)));
    end;
  end loop;
  return n;
end $fn$;
revoke all on function public.accept_check_log() from public, anon, authenticated;
select cron.schedule('accept-check', '25 * * * *', $$select public.accept_check_log()$$);
