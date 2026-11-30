-- Accept check (30 Nov 2026, Phil: test "Accept versus not accepting"): what would Accept ("Use T's plan") do to a
-- trip right now, and is the result sane? Read-only by default: it reads solver_apply_week's own preview (which
-- rolls itself back). p_deep also applies for real inside a rolled-back block and previews again (Accept twice must
-- change nothing, no stop row may vanish, no place may lose its rating): use it on the robot / test trips only.
--   problem: a T visit missing from its day, a day out of time order, a GOD / S place set aside with no visit left,
--            the same place twice at one time, (deep) a second Accept that still changes stops, a lost stop or rating
--   info:    a clash the preview itself reports (a stop running into the next), lower places set aside
create or replace function public.accept_check(p_trip uuid, p_deep boolean default false)
returns jsonb language plpgsql set search_path to public as $fn$
declare
  v_tz text := solver_trip_tz(p_trip); v_now timestamptz := now();
  v_today date := (now() at time zone solver_trip_tz(p_trip))::date;
  v_prev jsonb; v_again jsonb; v_probs jsonb := '[]'::jsonb; r record;
  v_before int; v_after int; v_lost int; v_tierlost text;
  lab2min constant text := '^\d{1,2}:\d{2} [AP]M$';
begin
  v_prev := solver_apply_week(p_trip, false);
  if coalesce((v_prev ->> 'nothing')::boolean, false) then
    return jsonb_build_object('ok', true, 'nothing', true, 'problems', v_probs, 'at', v_now);
  end if;
  -- 1. every T visit still ahead is on its day at its time
  for r in
    with tv as (
      select d.date, v ->> 'name' as name, to_char((v ->> 'start')::timestamptz at time zone v_tz, 'FMHH12:MI AM') as label,
             coalesce((v ->> 'booked')::boolean, false) as booked
        from days d
        cross join lateral (select p.visits from solver_runs sr join solver_plans p on p.run_id = sr.id and p.rank = 1
                             where sr.trip_id = p_trip and sr.stats ->> 'planner' = 'T' and sr.stats ->> 'kind' = 'day'
                               and sr.stats -> 'days' -> 0 ->> 'trip_date' = d.date::text
                             order by coalesce((sr.stats -> 'days' -> 0 ->> 'light_only')::boolean, false), sr.created_at desc limit 1) x
        cross join lateral jsonb_array_elements(x.visits) v
       where d.trip_id = p_trip and d.date >= v_today and (v ->> 'start')::timestamptz > v_now and not coalesce((v ->> 'note')::boolean, false)),
    ps as (select (dd ->> 'date')::date as date, s ->> 'name' as name, s ->> 'time_label' as label
             from jsonb_array_elements(v_prev -> 'days') dd cross join lateral jsonb_array_elements(dd -> 'stops') s)
    select tv.* from tv where not exists (select 1 from ps where ps.date = tv.date and lower(trim(ps.name)) = lower(trim(tv.name)) and (tv.booked or ps.label = tv.label))
  loop
    v_probs := v_probs || jsonb_build_object('check', 't_visit_missing', 'date', r.date, 'place', r.name,
      'what', format('After Accept, %s at %s is not on %s', r.name, r.label, to_char(r.date, 'Dy FMDD Mon')));
  end loop;
  -- 2. each day in time order
  for r in
    select (dd ->> 'date')::date as date, a ->> 'name' as name, a ->> 'time_label' as label, b ->> 'name' as prev_name, b ->> 'time_label' as prev_label
      from jsonb_array_elements(v_prev -> 'days') dd
      cross join lateral jsonb_array_elements(dd -> 'stops') with ordinality a(a, i)
      join lateral jsonb_array_elements(dd -> 'stops') with ordinality b(b, j) on j = i - 1
     where (a ->> 'time_label') ~ lab2min and (b ->> 'time_label') ~ lab2min
       and to_timestamp(a ->> 'time_label', 'HH12:MI AM')::time < to_timestamp(b ->> 'time_label', 'HH12:MI AM')::time
  loop
    v_probs := v_probs || jsonb_build_object('check', 'out_of_order', 'date', r.date, 'place', r.name,
      'what', format('After Accept, %s: %s (%s) comes after %s (%s)', to_char(r.date, 'Dy FMDD Mon'), r.name, r.label, r.prev_name, r.prev_label));
  end loop;
  -- 3. the same place twice at one time on a day
  for r in
    select (dd ->> 'date')::date as date, s ->> 'name' as name, s ->> 'time_label' as label
      from jsonb_array_elements(v_prev -> 'days') dd cross join lateral jsonb_array_elements(dd -> 'stops') s
     group by 1, 2, 3 having count(*) > 1
  loop
    v_probs := v_probs || jsonb_build_object('check', 'double_entry', 'date', r.date, 'place', r.name,
      'what', format('After Accept, %s is on %s twice at %s', r.name, to_char(r.date, 'Dy FMDD Mon'), r.label));
  end loop;
  -- 4. places set aside: a GOD / S place with no visit left on the accepted days is a problem, the rest info
  for r in
    select sa.name, max(ss.tier) as tier,
           exists (select 1 from jsonb_array_elements(v_prev -> 'days') dd cross join lateral jsonb_array_elements(dd -> 'stops') s
                    where lower(trim(s ->> 'name')) = lower(trim(sa.name)) and (dd ->> 'date')::date >= v_today) as still_on,
           bool_or(ss.shot_status = 'nailed') as nailed
      from (select distinct x ->> 'name' as name from jsonb_array_elements(coalesce(v_prev -> 'set_aside', '[]'::jsonb)) x) sa
      join stops s on s.trip_id = p_trip and lower(trim(s.name)) = lower(trim(sa.name))
      join solver_stop_settings ss on ss.stop_id = s.id
     group by sa.name
  loop
    if not r.still_on then
      v_probs := v_probs || jsonb_build_object('check', 'set_aside', 'place', r.name,
        'level', case when r.tier in ('GOD', 'S') and not coalesce(r.nailed, false) then 'problem' else 'info' end,
        'what', format('Accept takes %s (%s) off the trip''s remaining days', r.name, r.tier));
    end if;
  end loop;
  -- 5. clashes the preview reports
  for r in select x from jsonb_array_elements(coalesce(v_prev -> 'clashes', '[]'::jsonb)) x loop
    v_probs := v_probs || jsonb_build_object('check', 'clash', 'date', r.x ->> 'date', 'place', r.x ->> 'name', 'level', 'info',
      'what', format('After Accept, %s (%s) runs %s min into %s (%s) on %s', r.x ->> 'name', r.x ->> 'time_label', r.x ->> 'late_min', r.x ->> 'next_name', r.x ->> 'next_label', r.x ->> 'date'));
  end loop;
  -- 6. deep: apply for real, look, roll back
  if p_deep then
    begin
      select count(*) into v_before from stops where trip_id = p_trip;
      create temp table ac_before on commit drop as
        select s.id, lower(trim(s.name)) nm, ss.tier from stops s left join solver_stop_settings ss on ss.stop_id = s.id where s.trip_id = p_trip;
      perform solver_apply_week(p_trip, true);
      select count(*) into v_after from stops where trip_id = p_trip;
      select count(*) into v_lost from ac_before b where not exists (select 1 from stops s where s.id = b.id);
      select string_agg(distinct b.nm, ', ') into v_tierlost from ac_before b
       where b.tier is not null and not exists (select 1 from stops s join solver_stop_settings ss on ss.stop_id = s.id
                                                 where s.trip_id = p_trip and lower(trim(s.name)) = b.nm and ss.tier is not null);
      v_again := solver_apply_week(p_trip, false);
      if v_lost > 0 then v_probs := v_probs || jsonb_build_object('check', 'stop_lost', 'what', format('Accept removed %s stop rows', v_lost)); end if;
      if v_tierlost is not null then v_probs := v_probs || jsonb_build_object('check', 'rating_lost', 'what', 'Accept left these places with no rating: ' || v_tierlost); end if;
      if coalesce((v_again ->> 'stops_changed')::int, 0) > 0 and not coalesce((v_again ->> 'nothing')::boolean, false) then
        v_probs := v_probs || jsonb_build_object('check', 'accept_twice', 'level', 'info',
          'what', format('A second Accept right after the first would still change %s stops', v_again ->> 'stops_changed'));
      end if;
      raise exception using errcode = 'U0002', message = 'accept_check rollback';
    exception when sqlstate 'U0002' then null;
    end;
  end if;
  return jsonb_build_object('ok', not exists (select 1 from jsonb_array_elements(v_probs) p where coalesce(p ->> 'level', 'problem') <> 'info'),
                            'problems', v_probs, 'at', v_now, 'deep', p_deep,
                            'stops_changed', v_prev -> 'stops_changed', 'new_entries', v_prev -> 'new_entries',
                            'stops_before', v_before, 'stops_after', v_after);
end $fn$;
revoke all on function public.accept_check(uuid, boolean) from public, anon, authenticated;
