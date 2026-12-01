-- Nightly (cron) week drafts are marked config.nightly; t_checks calls only asked-for re-plans slow (errors still count).
create or replace function public.planner_t_week(p_trip uuid DEFAULT NULL::uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'public'
AS $function$
declare p record; v_tz text; v_from date; v_dates date[]; v_run bigint; v_state jsonb; v_sets jsonb; n int := 0; v_r jsonb;
begin
  perform planner_t_autoadd();
  for p in select * from planner_t_trips where p_trip is null or trip_id = p_trip loop
    -- One-pass Re-plan (15 Nov 2026): the draft starts from today's plan while today's stops are not over.
    if p.config ->> 'one_pass' = 'true' then
      v_r := planner_t_rest(p.trip_id);
      if (v_r ->> 'run') is not null then
        n := n + 1;
        -- 29 Nov 2026: the nightly cron's drafts (all trips at once, nobody waiting) are marked, so t_checks does not call them slow.
        if p_trip is null then update replay_runs set config = config || '{"nightly": true}'::jsonb where id = (v_r ->> 'run')::bigint; end if;
      end if;
      continue;
    end if;
    -- Shadow: the seeded draft is made too (it publishes nothing), then the usual draft exactly as before.
    if p.config ->> 'one_pass' = 'shadow' then perform planner_t_rest(p.trip_id); end if;
    select coalesce(t.timezone, 'UTC') into v_tz from trips t where t.id = p.trip_id;
    v_from := (now() at time zone v_tz)::date + 1;
    v_dates := array(select d.date from days d where d.trip_id = p.trip_id and d.date >= v_from order by d.date);
    continue when coalesce(cardinality(v_dates), 0) = 0;
    v_state := null; v_sets := null;
    select s.state, jsonb_build_object('seen', coalesce(s.sets -> 'seen', '[]'::jsonb)) into v_state, v_sets
      from replay_runs x join replay_run_state s on s.run_id = x.id and s.kind = 'mrmc'
     where x.trip_id = p.trip_id and coalesce((x.config ->> 'publish')::boolean, false)
       and not coalesce((x.config ->> 'draft')::boolean, false) and x.status in ('running', 'done')
     order by x.start_date desc limit 1;
    insert into replay_runs (trip_id, start_date, trip_dates, nights, config, status)
    values (p.trip_id, v_dates[1], v_dates, cardinality(v_dates),
            p.config || jsonb_build_object('name', 'draft_T', 'draft', true, 'live', true, 'publish', true,
                                           'fc_days', 0, 'kinds', '["mrmc"]'::jsonb, 'made', now())
              || case when p_trip is null then '{"nightly": true}'::jsonb else '{}'::jsonb end,
            'queued')
    returning id into v_run;
    -- v53: the past counts through Phil's ticks only (solver-replay reads them).
    insert into replay_run_state (run_id, kind, night, state, sets)
    values (v_run, 'mrmc', 0, '{}'::jsonb, '{"seen": []}'::jsonb);
    n := n + 1;
  end loop;
  if n > 0 and not exists (select 1 from cron.job where jobname = 'replay-run') then
    perform cron.schedule('replay-run', '20 seconds', 'set statement_timeout = ''10min''; select public.replay_run_tick();');
  end if;
  return jsonb_build_object('drafts', n);
end $function$
;

create or replace function public.t_checks(p_trip uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v_tz text := solver_trip_tz(p_trip); v_today date; v_cfg jsonb; v_probs jsonb := '[]'::jsonb; v_p jsonb; r record;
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
  for r in select p.date, p.nm, min(s.name) as name from tc_plan p left join stops s on s.id = p.stop_id
            group by p.date, p.nm having count(*) > 1 loop
    v_probs := v_probs || jsonb_build_object('check', 'twice_in_a_day', 'date', r.date, 'place', r.name,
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
  return jsonb_build_object('ok', jsonb_array_length(v_probs) = 0, 'problems', v_probs, 'at', now(), 'today', v_today);
end $function$
;
