-- Automatic checks after every re-plan (Phil, 28 Nov 2026: "How can u check these things for me all the little
-- things", "Ok do both. Build both"). t_checks(trip) looks at T's newest plan for every day ahead and lists what
-- breaks a rule, in plain words. Logged in t_check_log after every finished week draft (every Re-plan ends in one)
-- and hourly for trips with a live T run; the nightly review reads the log. Read only: it never changes a plan.
create table if not exists public.t_check_log (
  id bigserial primary key, trip_id uuid not null, at timestamptz not null default now(), source text not null,
  ok boolean not null, problems jsonb not null default '[]'::jsonb);
create index if not exists t_check_log_trip_at on public.t_check_log (trip_id, at desc);

create or replace function public.t_checks(p_trip uuid) returns jsonb
 language plpgsql security definer set search_path to 'public' as $f$
declare v_tz text := solver_trip_tz(p_trip); v_today date; v_cfg jsonb; v_probs jsonb := '[]'::jsonb; v_p jsonb; r record;
begin
  v_today := (now() at time zone v_tz)::date;
  select config into v_cfg from planner_t_trips where trip_id = p_trip;
  create temp table if not exists tc_plan (date date, run_id uuid, made timestamptz, light boolean, stop_id uuid, nm text, start timestamptz) on commit drop;
  truncate tc_plan;
  -- T's newest plan for each day from today on (forecast before typical light, as the app picks it); today only the visits ahead.
  insert into tc_plan
  select d.date, x.run_id, x.created_at, x.light, (v ->> 'stop_id')::uuid, lower(trim(coalesce(s.name, v ->> 'name'))), (v ->> 'start')::timestamptz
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
end $f$;
revoke all on function public.t_checks(uuid) from public, anon, authenticated;

create or replace function public.t_checks_log(p_trip uuid, p_source text) returns void
 language plpgsql security definer set search_path to 'public' as $f$
declare c jsonb;
begin
  c := t_checks(p_trip);
  insert into t_check_log (trip_id, source, ok, problems) values (p_trip, p_source, (c ->> 'ok')::boolean, c -> 'problems');
exception when others then
  insert into app_logs (level, message, data) values ('warn', 't_checks_log', jsonb_build_object('trip', p_trip, 'error', sqlerrm));
end $f$;
revoke all on function public.t_checks_log(uuid, text) from public, anon, authenticated;

create or replace function public.t_checks_after_draft() returns trigger language plpgsql security definer set search_path to 'public' as $f$
begin
  perform t_checks_log(new.trip_id, 'replan');
  return new;
end $f$;
create or replace trigger t_checks_after_draft after update of status on public.replay_runs for each row
  when (new.status = 'done' and old.status is distinct from 'done' and new.config ->> 'name' = 'draft_T')
  execute function t_checks_after_draft();

-- Hourly too, for every trip with a live T run (catches what happens between re-plans: the evening plan, the dawn steps).
select cron.schedule('t-checks-hourly', '23 * * * *', $c$select public.t_checks_log(x.trip_id, 'hourly') from (select distinct trip_id from replay_runs where status = 'running' and coalesce((config ->> 'live')::boolean, false) and coalesce((config ->> 'publish')::boolean, false) and config ->> 'lane' is null) x;$c$)
 where not exists (select 1 from cron.job where jobname = 't-checks-hourly');
