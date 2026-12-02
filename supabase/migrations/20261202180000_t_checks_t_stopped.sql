-- 2 Dec 2026 (Phil: "Ok" to the dawn-step fix + an alarm): t_checks gains check 11 't_stopped': a live T run of the trip in
-- error, or one that should be planning and has not moved for 26 h, is a problem in t_check_log (hourly cron t-checks-hourly
-- and after every week draft), which the nightly review reads first. Found because the robot trip's live T run had been in
-- error since 1 Dec 14:42 UTC with nothing saying so.
CREATE OR REPLACE FUNCTION public.t_checks(p_trip uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v_tz text := solver_trip_tz(p_trip); v_ref timestamptz; v_today date; v_cfg jsonb; v_probs jsonb := '[]'::jsonb; v_p jsonb; r record;
begin
  v_today := (now() at time zone v_tz)::date;
  select config into v_cfg from planner_t_trips where trip_id = p_trip;
  create temp table if not exists tc_plan (date date, run_id uuid, made timestamptz, light boolean, stop_id uuid, nm text, start timestamptz, pg numeric) on commit drop;
  truncate tc_plan;
  -- T's newest plan for each day from today on (forecast before typical light, as the app picks it); today only the visits ahead.
  insert into tc_plan
  select d.date, x.run_id, x.created_at, x.light, (v ->> 'stop_id')::uuid, lower(trim(coalesce(s.name, v ->> 'name'))), (v ->> 'start')::timestamptz, (v ->> 'p_good')::numeric
    from days d
    cross join lateral (select sr.id run_id, sr.created_at, coalesce((sr.stats -> 'days' -> 0 ->> 'light_only')::boolean, false) light, p.visits
                          from solver_runs sr join solver_plans p on p.run_id = sr.id and p.rank = 1
                         where sr.trip_id = p_trip and sr.stats ->> 'planner' = 'T' and sr.stats ->> 'kind' = 'day'
                           and sr.stats -> 'days' -> 0 ->> 'trip_date' = d.date::text
                         order by coalesce((sr.stats -> 'days' -> 0 ->> 'light_only')::boolean, false), sr.created_at desc limit 1) x
    cross join lateral jsonb_array_elements(x.visits) v
    left join stops s on s.id = (v ->> 'stop_id')::uuid
   where d.trip_id = p_trip and d.date >= v_today and (d.date > v_today or (v ->> 'start')::timestamptz > now());

  -- 1. A nailed place planned again (nailed on any visit = done for the trip).
  for r in select distinct p.date, min(s.name) as name from tc_plan p join stops s on lower(trim(s.name)) = p.nm and s.trip_id = p_trip
             join solver_stop_settings n on n.stop_id = s.id and n.shot_status = 'nailed'
            group by p.date, p.nm order by 1 loop
    v_probs := v_probs || jsonb_build_object('check', 'nailed_again', 'date', r.date, 'place', r.name,
                 'what', format('%s is nailed but T plans it again on %s', r.name, to_char(r.date, 'Dy FMDD Mon')));
  end loop;
  -- 2. A wanted place in no day of T's week (the day bar's warning).
  for v_p in select jsonb_array_elements(t_week_audit(p_trip) -> 'missing') loop
    v_probs := v_probs || jsonb_build_object('check', 'not_in_week', 'place', v_p ->> 'place',
                 'level', case when v_p ->> 'tier' in ('GOD', 'S') then 'problem' else 'info' end,
                 'what', format('%s (%s) is on your days but in no day of T''s week', v_p ->> 'place', v_p ->> 'tier'));
  end loop;
  -- 3. A trip day in the next 7 days with no T plan at all.
  for r in select d.date from days d where d.trip_id = p_trip and d.date > v_today and d.date <= v_today + 7
              and not exists (select 1 from solver_runs sr where sr.trip_id = p_trip and sr.stats ->> 'planner' = 'T'
                               and sr.stats ->> 'kind' = 'day' and sr.stats -> 'days' -> 0 ->> 'trip_date' = d.date::text) order by 1 loop
    v_probs := v_probs || jsonb_build_object('check', 'no_plan', 'date', r.date, 'what', format('No T plan for %s', to_char(r.date, 'Dy FMDD Mon')));
  end loop;
  -- 4. A fixed stop (gear pickup / return, other anchors) missing from its day.
  for r in select (a ->> 'date')::date date, s.name from jsonb_array_elements(coalesce(v_cfg -> 'anchors_on', '[]'::jsonb)) a
             join stops s on s.id = (a ->> 'stop_id')::uuid
            where (a ->> 'date')::date > v_today
              and exists (select 1 from tc_plan p where p.date = (a ->> 'date')::date)
              and not exists (select 1 from tc_plan p where p.date = (a ->> 'date')::date and p.stop_id = s.id) loop
    v_probs := v_probs || jsonb_build_object('check', 'anchor_missing', 'date', r.date, 'place', r.name,
                 'what', format('%s is missing from %s', r.name, to_char(r.date, 'Dy FMDD Mon')));
  end loop;
  -- 5. A once-only outing planned on two or more days.
  for r in select p.nm, min(s.name) as name, array_agg(distinct p.date order by p.date) dates from tc_plan p
             join stops s on s.id = p.stop_id join solver_stop_settings n on n.stop_id = s.id and coalesce(n.once, false)
            -- 29 Nov 2026: a long shot still ahead today (under 50%) is a try, not the trip's visit: T keeps the place wanted
            -- for a later day by design (planner_t_rest_seed), so a later day holding it too is the plan B, not a repeat.
            where not (p.date = v_today and coalesce(p.pg, 0) < 0.5)
            group by p.nm having count(distinct p.date) > 1 loop
    v_probs := v_probs || jsonb_build_object('check', 'once_twice', 'place', r.name,
                 'what', format('%s is once-only but planned on %s', r.name, (select string_agg(to_char(x, 'Dy'), ' and ') from unnest(r.dates) x)));
  end loop;
  -- 6. A keep-together group split (part of it on a day without the rest).
  for r in select p.date, n.together, array_agg(distinct p.nm) have from tc_plan p join solver_stop_settings n on n.stop_id = p.stop_id
            where n.together is not null group by p.date, n.together loop
    if exists (select 1 from stops s join solver_stop_settings n on n.stop_id = s.id join days d on d.id = s.day_id
                where s.trip_id = p_trip and n.together = r.together and n.tier is not null and d.date >= v_today
                  and lower(trim(s.name)) <> all(r.have)
                  and not exists (select 1 from stops s2 join solver_stop_settings n2 on n2.stop_id = s2.id
                                   where s2.trip_id = p_trip and lower(trim(s2.name)) = lower(trim(s.name)) and n2.shot_status = 'nailed')) then
      v_probs := v_probs || jsonb_build_object('check', 'together_split', 'date', r.date, 'place', r.together,
                   'what', format('Keep-together group "%s" is split on %s', r.together, to_char(r.date, 'Dy FMDD Mon')));
    end if;
  end loop;
  -- 7. The same place twice on one day, not back to back.
  -- back-to-back visits of one place are one longer stay (the app joins them): only separate trips back count.
  for r in select z.date, z.nm, min(z.name) as name
             from (select p.date, p.nm, s.name,
                          p.nm is distinct from lag(p.nm) over (partition by p.date order by p.start) as new_run
                     from tc_plan p left join stops s on s.id = p.stop_id) z
            where z.new_run group by z.date, z.nm having count(*) > 1 loop
    v_probs := v_probs || jsonb_build_object('check', 'twice_in_a_day', 'date', r.date, 'place', r.name, 'level', 'info',
                 'what', format('%s twice on %s', r.name, to_char(r.date, 'Dy FMDD Mon')));
  end loop;
  -- 8. Re-plans that were slow or failed (last 6 hours).
  for r in select x.id, x.status, (x.config ->> 'made')::timestamptz made, x.updated_at from replay_runs x
            where x.trip_id = p_trip and x.config ->> 'name' = 'draft_T' and (x.config ->> 'made')::timestamptz > now() - interval '6 hours'
              and (x.status = 'error' or not coalesce((x.config ->> 'nightly')::boolean, false))
              and ((x.status = 'done' and x.updated_at - (x.config ->> 'made')::timestamptz > interval '3 minutes')
                or (x.status in ('queued', 'running') and (x.config ->> 'made')::timestamptz < now() - interval '6 minutes')
                or x.status = 'error') loop
    v_probs := v_probs || jsonb_build_object('check', 'slow_replan', 'run', r.id,
                 'what', case when r.status = 'error' then format('The week re-plan started %s failed', to_char(r.made at time zone 'America/New_York', 'FMHH12:MI AM'))
                              when r.status = 'done' then format('The week re-plan started %s took %s min', to_char(r.made at time zone 'America/New_York', 'FMHH12:MI AM'), round(extract(epoch from r.updated_at - r.made) / 60))
                              else format('The week re-plan started %s is still running', to_char(r.made at time zone 'America/New_York', 'FMHH12:MI AM')) end);
  end loop;
  for r in select q.id, q.status, q.requested_at, q.note from planner_t_now q join replay_runs x on x.id = q.run_id
            where x.trip_id = p_trip and q.requested_at > now() - interval '6 hours' and q.status = 'error' loop
    v_probs := v_probs || jsonb_build_object('check', 'replan_now_failed', 'what',
                 format('Re-plan of today at %s failed: %s', to_char(r.requested_at at time zone 'America/New_York', 'FMHH12:MI AM'), coalesce(r.note, '?')));
  end loop;
  for r in select x.created_at, x.note from replay_live_refresh x where x.trip_id = p_trip and x.created_at > now() - interval '6 hours' and x.status = 'error' loop
    v_probs := v_probs || jsonb_build_object('check', 'forecast_refresh_failed', 'what',
                 format('Forecast refresh at %s failed: %s', to_char(r.created_at at time zone 'America/New_York', 'FMHH12:MI AM'), coalesce(r.note, '?')));
  end loop;
  -- 9. A day the forecast reaches still planned on typical light (the newest plan is older than a forecast for it).
  for r in select distinct p.date from tc_plan p where p.light and p.date > v_today
              and exists (select 1 from replay_days rd join replay_builds b on b.replay_day_id = rd.id
                           where rd.trip_id = p_trip and rd.replay_date = p.date and b.kind = 'forecast' and b.created_at < p.made - interval '10 minutes'
                             and b.lead % 10 between 1 and 3 and b.lead >= 640) loop
    v_probs := v_probs || jsonb_build_object('check', 'typical_light_with_forecast', 'date', r.date,
                 'what', format('%s is planned on typical light although a forecast for it existed', to_char(r.date, 'Dy FMDD Mon')));
  end loop;
  -- 10. Stop weather out of date (29 Nov 2026: weather-pull had been cut off at 5 s and 429'd, leaving stops days old).
  if p_trip <> '7e57bed0-0000-4000-8000-000000000004' then
    -- With T's forecast refresh running for the trip (29 Nov 2026) the next 4 days' stop weather comes with each refresh:
    -- out of date = older than the newest refresh (that started 15+ min ago). Without it: plan A (4 h today / tomorrow).
    -- Days further out: once a day (26 h).
    v_ref := (select max(x.created_at) from replay_live_refresh x where x.trip_id = p_trip and x.created_at < now() - interval '15 minutes');
    for r in select d.date, count(*) n, min(s.name) nm,
                    max(extract(epoch from now() - coalesce(w.fetched_at, '-infinity'))) age
               from days d join stops s on s.day_id = d.id and s.lat is not null
               left join lateral (select max(wf.fetched_at) fetched_at from weather_forecasts wf where wf.stop_id = s.id) w on true
              where d.trip_id = p_trip and d.date between v_today and v_today + 15
                and coalesce(w.fetched_at, '-infinity') < case when d.date > v_today + 3 then now() - interval '26 hours'
                                                             when v_ref is not null and v_ref > now() - interval '13 hours' then v_ref - interval '5 minutes'
                                                             else now() - interval '4 hours' end
              group by d.date order by d.date loop
      v_probs := v_probs || jsonb_build_object('check', 'stale_weather', 'date', r.date,
                   'what', format('Stop weather on %s is out of date: %s stop%s (%s)', to_char(r.date, 'Dy FMDD Mon'), r.n,
                                  case when r.n = 1 then '' else 's' end,
                                  case when r.age = 'infinity'::float8 then 'one has none' else round(r.age / 3600) || ' h old at worst' end));
    end loop;
  end if;
  -- 11. T itself stopped (2 Dec 2026: the robot trip's live T run was in error from 1 Dec 7:42 AM MST and nothing said so):
  -- a live T run of this trip in error, or one that should be planning (trip days, the evening before included) and has
  -- not moved for 26 hours.
  for r in select x.id, x.status, s.status st, s.note, s.updated_at, s.night
             from replay_runs x join replay_run_state s on s.run_id = x.id
            where x.trip_id = p_trip and coalesce((x.config ->> 'live')::boolean, false) and coalesce((x.config ->> 'publish')::boolean, false)
              and not coalesce((x.config ->> 'draft')::boolean, false) and x.status not in ('stopped', 'done')
              and (x.status = 'error' or s.status = 'error'
                   or (v_today between x.start_date - 1 and x.start_date + x.nights - 1 and s.updated_at < now() - interval '26 hours')) loop
    v_probs := v_probs || jsonb_build_object('check', 't_stopped', 'run', r.id,
                 'what', case when r.status = 'error' or r.st = 'error'
                              then format('T has stopped planning this trip (run %s, night %s): %s', r.id, r.night, coalesce(r.note, 'error'))
                              else format('T has not moved for %s h (run %s, night %s)', round(extract(epoch from now() - r.updated_at) / 3600), r.id, r.night) end);
  end loop;
  return jsonb_build_object('ok', not exists (select 1 from jsonb_array_elements(v_probs) p where coalesce(p ->> 'level', 'problem') <> 'info'),
                            'problems', v_probs, 'at', now(), 'today', v_today);
end $function$;
