-- The gauntlet (30 Nov 2026, Phil: "there will be many times where I don't want something T does ... even if T is
-- optimal"; "full trip edge case / full range testing"): the live planner walked through the 12 edge weeks once as
-- it is, and once per "Phil does something else" scenario. Each scenario is a bench config made by bench_start()
-- with a note fixture (the same rules a Tell T note makes) or a walk setting, compared with the plain walk.
--   select bench_gauntlet('g1', '<trip>');                       -- today's live planner
--   select bench_gauntlet('g2', '<trip>', '{"some_switch": true}');  -- a candidate change, same scenarios
--   select * from bench_gauntlet_report('g1');

-- Every entry of a place on a trip, by name (a note names a place by all its entries).
create or replace function public.bench_place(p_trip uuid, p_name text) returns jsonb language sql stable set search_path to public as $fn$
  select coalesce(jsonb_agg(s.id order by d.date, s.position), '[]'::jsonb)
    from stops s join days d on d.id = s.day_id join solver_stop_settings ss on ss.stop_id = s.id
   where d.trip_id = p_trip and ss.tier is not null and lower(s.name) like lower(p_name) || '%'
$fn$;

-- The scenarios for a trip: key, what Phil does, the extra config. Places are picked by rating, not by name, so
-- any trip gets the same pack: its first GOD place, its first lowest-rated place, its first once-only outing.
create or replace function public.bench_scenarios(p_trip uuid)
returns table(key text, what text, extra jsonb) language sql stable set search_path to public as $fn$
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
    ('miss_one',    'Misses one top stop a week (overslept, road shut): T must fit it in again', '{"miss_seed": 1}'::jsonb),
    ('never_nails', 'Never says Nailed it, only Go back for better', '{"walk_nail": 2}'::jsonb),
    ('nails_all',   'Calls every decent shot Nailed it', '{"walk_nail": 0.6}'::jsonb)
  ) v(key, what, extra)
$fn$;

create table if not exists public.bench_gauntlets (
  tag text primary key, trip_id uuid not null, extra jsonb not null default '{}', sets text[] not null, created_at timestamptz not null default now());

-- Start every scenario on the week sets (default: the 12 edge weeks). The plain walk is the base of the others.
create or replace function public.bench_gauntlet(p_tag text, p_trip uuid, p_extra jsonb default '{}', p_sets text[] default array['edge'], p_pilot int default 1)
returns jsonb language plpgsql set search_path to public as $fn$
declare s record; v_out jsonb := '[]'::jsonb;
begin
  insert into bench_gauntlets (tag, trip_id, extra, sets) values (p_tag, p_trip, coalesce(p_extra, '{}'), p_sets);
  for s in select * from bench_scenarios(p_trip) loop
    v_out := v_out || (bench_start(p_tag || '_' || s.key, p_trip, coalesce(p_extra, '{}') || s.extra, p_sets,
                                   case when s.key = 'plain' then null else p_tag || '_plain' end, p_pilot) - 'config');
  end loop;
  return v_out;
end $fn$;

-- One line per scenario: did it finish, hard-rule breaks, notes T could not keep (its own word), and the change
-- in good shots a week against the plain walk (GOD, S, all), with the nights whose plan changed.
create or replace function public.bench_gauntlet_report(p_tag text)
returns table(scenario text, what text, state text, weeks int, rule_breaks int, notes_broken int, no_route int,
              god numeric, s numeric, good numeric, places numeric, d_god numeric, d_s numeric, d_good numeric, changed_nights int, nights int, flags text)
language sql stable set search_path to public as $fn$
  select sc.key, sc.what, coalesce(bg.state, 'not started'), b.weeks, b.rule_breaks,
         (select count(*)::int from replay_runs r join replay_run_days d on d.run_id = r.id
           where r.config ->> 'name' = p_tag || '_' || sc.key and jsonb_array_length(coalesce(d.stats -> 'notes' -> 'broken', '[]'::jsonb)) > 0),
         (select count(*)::int from replay_runs r join replay_run_days d on d.run_id = r.id
           where r.config ->> 'name' = p_tag || '_' || sc.key and d.stats ? 'error'),
         b.god, b.s, b.good, b.places, l.d_god, l.d_s, l.d_good, l.changed_nights, l.nights,
         (select string_agg(a.chk || ' x' || a.nights, ', ') from bench_audit(p_tag || '_' || sc.key) a)
    from bench_gauntlets g cross join lateral bench_scenarios(g.trip_id) sc
    left join bench_gates bg on bg.name = p_tag || '_' || sc.key
    left join lateral bench_board(array[p_tag || '_' || sc.key]) b on true
    left join lateral bench_ladder(p_tag || '_plain', p_tag || '_' || sc.key) l on sc.key <> 'plain'
   where g.tag = p_tag
$fn$;

revoke all on function public.bench_gauntlet(text, uuid, jsonb, text[], int) from public, anon, authenticated;
