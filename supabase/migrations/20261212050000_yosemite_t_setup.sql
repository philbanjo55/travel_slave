-- Yosemite T setup, 12 Dec 2026 (applied live by hand; this file is the record).
-- Phil: no once-only and no keep-together for Yosemite ("id re do any number of them for their shot").
update planner_t_trips set rules_checked = true where trip_id = '9aafecb8-0444-4b9e-89f6-13070c54f350';
-- Real trip's live T run (created as replay_runs id 19573): trip config + the live keys, waits until the evening of 2 Mar 2027.
--   config = planner_t_trips.config || {"live": true, "name": "trip_T", "publish": true, "plan_local": "20:45", "stagger_min": 6}
-- Practice copy runs until 2 Mar 2027 (was 23 Dec 2026).
update trips set training_until = date '2027-03-02' where id = '65e1c911-b699-4d98-b8d0-743311f114f4';
-- Satellite sun for the Yosemite bench (both winters + the practice days); a finished past download keeps a fixed
-- finish time so replay_run_tick does not start a long refit (Yosemite refits are run by hand).
create or replace function replay_fetch_yose_pin() returns trigger language plpgsql set search_path = public as $f$
begin
  if new.status = 'done' and new.kind <> 'live' and new.start_date < date '2026-06-30'
     and (new.point_key like 'fc:37.75%' or new.point_key like 'sat:37.%') then
    new.updated_at := timestamptz '2026-11-04 00:00:00+00';
  end if;
  return new;
end $f$;
insert into replay_fetch (kind, point_key, model, start_date, end_date, bg)
select 'sat', p.point_key, 'satellite', w.s, w.e, true from replay_points p
 cross join (values (date '2024-11-29', date '2025-01-31'), (date '2025-02-01', date '2025-03-31'), (date '2025-11-29', date '2026-01-31'),
                    (date '2026-02-01', date '2026-03-31'), (date '2026-12-08', date '2026-12-11')) w(s, e)
 where p.point_key like 'sat:37.%' on conflict do nothing;
-- Bench week set 'yose': 78 five-day periods every 3 days, Dec-Mar of both past winters.
insert into bench_weeks (set_name, trip_id, start_date, trip_dates, nights, note)
select 'yose', '9aafecb8-0444-4b9e-89f6-13070c54f350', d::date, array['2027-03-03','2027-03-04','2027-03-05','2027-03-06','2027-03-07']::date[], 5,
       'Yosemite winters, 5-day periods every 3 days'
  from (select generate_series(date '2024-12-01', date '2025-03-27', interval '3 day') d
        union all select generate_series(date '2025-12-01', date '2026-03-27', interval '3 day')) x
 where not exists (select 1 from bench_weeks b where b.set_name = 'yose' and b.start_date = x.d::date);
-- Hourly Accept check covers both Yosemite trips.
create or replace function accept_check_log() returns integer language plpgsql set search_path = public as $f$
declare r record; v jsonb; n int := 0;
begin
  for r in select t.id, t.id = '7e57bed0-0000-4000-8000-000000000004'::uuid as deep from trips t
            where t.id in (select trip_id from planner_t_trips)
              and (t.id in ('7e57bed0-0000-4000-8000-000000000003', '7e57bed0-0000-4000-8000-000000000004',
                            '9aafecb8-0444-4b9e-89f6-13070c54f350', '65e1c911-b699-4d98-b8d0-743311f114f4')
                   or t.title = 'Grand Teton Winter 2026') loop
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
end $f$;
