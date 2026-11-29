-- Weather-pull calls one day at a time (29 Nov 2026, bug bash).
-- The weather jobs meant to space their calls 2.5 s apart (pg_sleep in the loop), but pg_net sends a transaction's requests
-- only after it commits, so every day's call left at once and Open-Meteo answered most stops 429 (a manual re-pull of 15 days:
-- 1 stop written per day). Now the jobs and the Re-plan kick put days in a queue and a ticker sends one day every 20 s
-- (Re-plan days first), with a 2-minute timeout (20261129200000).

create table if not exists weather_pull_queue (
  day_id uuid primary key references days(id) on delete cascade,
  body jsonb not null default '{}'::jsonb,
  prio int not null default 1,          -- 0 = a Re-plan asked for it
  queued_at timestamptz not null default now()
);

create or replace function weather_pull_enqueue(p_day uuid, p_body jsonb default '{}'::jsonb, p_prio int default 1)
returns void language sql security definer set search_path to 'public' as $$
  insert into weather_pull_queue (day_id, body, prio) values (p_day, p_body, p_prio)
  on conflict (day_id) do update set prio = least(weather_pull_queue.prio, excluded.prio), body = excluded.body;
$$;
revoke all on function weather_pull_enqueue(uuid, jsonb, int) from public, anon, authenticated;

create or replace function weather_pull_tick()
returns int language plpgsql security definer set search_path to 'public' as $$
declare q record;
begin
  if not pg_try_advisory_xact_lock(7391101) then return 0; end if;
  select * into q from weather_pull_queue order by prio, queued_at limit 1 for update skip locked;
  if q.day_id is null then return 0; end if;
  delete from weather_pull_queue where day_id = q.day_id;
  perform net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/weather-pull',
                        body := jsonb_build_object('day_id', q.day_id) || q.body,
                        headers := '{"Content-Type":"application/json"}'::jsonb,
                        timeout_milliseconds := 120000);
  return 1;
end $$;
revoke all on function weather_pull_tick() from public, anon, authenticated;

select cron.schedule('weather-pull-tick', '20 seconds', 'select public.weather_pull_tick();');

select cron.alter_job((select jobid from cron.job where jobname = 'hourly-weather-pull'), command := $c$
  select public.weather_pull_enqueue(d.id)
    from days d join trips t on t.id = d.trip_id
   where d.date between current_date and current_date + 15
     and (d.date <= current_date + 1 or extract(hour from now() at time zone 'UTC') in (5, 11, 17, 23))
     and t.archived is not true and t.id <> '7e57bed0-0000-4000-8000-000000000004'
     and (t.end_date is null or t.end_date >= current_date)
   order by d.date, d.id;
$c$);

select cron.alter_job((select jobid from cron.job where jobname = 'daily-preview-refresh'), command := $c$
  select public.weather_pull_enqueue(d.id, '{"test": true}'::jsonb, 2)
    from days d join trips t on t.id = d.trip_id
   where d.date > current_date + 15
     and t.archived is not true and t.id <> '7e57bed0-0000-4000-8000-000000000004'
     and (t.end_date is null or t.end_date >= current_date)
   order by d.date, d.id;
$c$);

-- Re-plan: days from today whose stops' weather is 20+ min old (any mapped stop, not the day's newest row), first in line.
create or replace function planner_t_display_weather_kick(p_trip uuid)
returns integer language plpgsql security definer set search_path to 'public' as $function$
declare v_tz text; v_today date; d record; n int := 0;
begin
  if p_trip = '7e57bed0-0000-4000-8000-000000000004' then return 0; end if;
  select coalesce(timezone, 'UTC') into v_tz from trips where id = p_trip;
  v_today := (now() at time zone v_tz)::date;
  for d in select dd.id from days dd
            where dd.trip_id = p_trip and dd.date between v_today and v_today + 15
              and exists (select 1 from stops s where s.day_id = dd.id and s.lat is not null
                            and coalesce((select max(w.fetched_at) from weather_forecasts w where w.stop_id = s.id), '-infinity') < now() - interval '20 minutes')
            order by dd.date loop
    perform weather_pull_enqueue(d.id, '{}'::jsonb, 0);
    n := n + 1;
  end loop;
  if n > 0 then insert into app_logs (level, message, data) values ('info', 'planner_t_display_weather_kick', jsonb_build_object('trip', p_trip, 'days', n)); end if;
  return n;
exception when others then
  return 0;   -- a Re-plan never fails because of the stop weather
end $function$;
