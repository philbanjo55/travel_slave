-- Weather inside Open-Meteo's free quota (Phil, 29 Nov 2026: "A").
-- A stop pull asks ~21 models, so it counts as ~30 calls; the free plan gives ~5,000 an hour and 10,000 a day
-- (~330 stop pulls a day), and the old schedule asked ~560 a day ("Hourly API request limit exceeded").
--   today + tomorrow (trip's own date): every 3 hours (02, 05, 08, 11, 14, 17, 20, 23 UTC), plus every Re-plan (prio 0)
--   later days within 15: once a day at 11 UTC (6 AM ET)
--   real trips further out (the preview pull): once a week, Sunday 05:10 UTC
-- The ticker also skips a day whose stops were all pulled in the last 45 min (a Re-plan just did it), and holds the
-- non-Re-plan days for 20 min after Open-Meteo answers "Hourly API request limit exceeded".

select cron.alter_job((select jobid from cron.job where jobname = 'hourly-weather-pull'), command := $c$
  select public.weather_pull_enqueue(d.id)
    from days d join trips t on t.id = d.trip_id
    cross join lateral (select (now() at time zone coalesce(t.timezone, 'UTC'))::date as today) l
   where d.date between l.today and l.today + 15
     and case when d.date <= l.today + 1 then extract(hour from now() at time zone 'UTC')::int % 3 = 2
              else extract(hour from now() at time zone 'UTC')::int = 11 end
     and t.archived is not true and t.id <> '7e57bed0-0000-4000-8000-000000000004'
     and (t.end_date is null or t.end_date >= l.today)
   order by d.date, d.id;
$c$);

select cron.alter_job((select jobid from cron.job where jobname = 'daily-preview-refresh'), schedule := '10 5 * * 0');

create or replace function weather_pull_tick()
returns int language plpgsql security definer set search_path to 'public' as $$
declare q record;
begin
  if not pg_try_advisory_xact_lock(7391101) then return 0; end if;
  loop
    select * into q from weather_pull_queue
     where prio = 0
        or not exists (select 1 from net._http_response r
                        where r.created > now() - interval '20 minutes' and r.content like '%Hourly API request limit%')
     order by prio, queued_at limit 1 for update skip locked;
    if q.day_id is null then return 0; end if;
    delete from weather_pull_queue where day_id = q.day_id;
    -- every mapped stop on the day pulled in the last 45 min: nothing to do, take the next day
    continue when not exists (select 1 from stops s where s.day_id = q.day_id and s.lat is not null
                                and coalesce((select max(w.fetched_at) from weather_forecasts w where w.stop_id = s.id), '-infinity')
                                    < now() - interval '45 minutes');
    perform net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/weather-pull',
                          body := jsonb_build_object('day_id', q.day_id) || q.body,
                          headers := '{"Content-Type":"application/json"}'::jsonb,
                          timeout_milliseconds := 120000);
    return 1;
  end loop;
end $$;
revoke all on function weather_pull_tick() from public, anon, authenticated;

-- t_checks: stale-weather thresholds follow plan A (today / tomorrow 4 h, later days 26 h).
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
  -- 10. Stop weather out of date (29 Nov 2026: weather-pull had been cut off at 5 s and 429'd, leaving stops days old).
  -- Today and tomorrow are pulled every 3 hours, later days once a day (plan A, inside the free quota); the queue adds minutes.
  if p_trip <> '7e57bed0-0000-4000-8000-000000000004' then
    for r in select d.date, count(*) n, min(s.name) nm,
                    max(extract(epoch from now() - coalesce(w.fetched_at, '-infinity'))) age
               from days d join stops s on s.day_id = d.id and s.lat is not null
               left join lateral (select max(wf.fetched_at) fetched_at from weather_forecasts wf where wf.stop_id = s.id) w on true
              where d.trip_id = p_trip and d.date between v_today and v_today + 15
                and coalesce(w.fetched_at, '-infinity') < now() - case when d.date <= v_today + 1 then interval '4 hours' else interval '26 hours' end
              group by d.date order by d.date loop
      v_probs := v_probs || jsonb_build_object('check', 'stale_weather', 'date', r.date,
                   'what', format('Stop weather on %s is out of date: %s stop%s (%s)', to_char(r.date, 'Dy FMDD Mon'), r.n,
                                  case when r.n = 1 then '' else 's' end,
                                  case when r.age = 'infinity'::float8 then 'one has none' else round(r.age / 3600) || ' h old at worst' end));
    end loop;
  end if;
  return jsonb_build_object('ok', jsonb_array_length(v_probs) = 0, 'problems', v_probs, 'at', now(), 'today', v_today);
end $function$
;
