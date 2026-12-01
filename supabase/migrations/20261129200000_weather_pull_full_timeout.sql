-- weather-pull calls were cut off after pg_net's default 5 s: a day with 5-6 stops takes longer, the edge function stops
-- with the connection, and the day's later stops (the afternoon ones) were never written (Teton Live "North of Kelly" had
-- no weather row in 2 days; Sleep stops 2-7 days old). A 60 s call wrote all 6 stops. Every weather-pull call gets 2 min.
create or replace function public.planner_t_display_weather_kick(p_trip uuid)
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v_tz text; v_today date; d record; n int := 0;
begin
  if p_trip = '7e57bed0-0000-4000-8000-000000000004' then return 0; end if;
  if extract(minute from now()) between 5 and 12 then return 0; end if;
  select coalesce(timezone, 'UTC') into v_tz from trips where id = p_trip;
  v_today := (now() at time zone v_tz)::date;
  for d in select dd.id from days dd
            where dd.trip_id = p_trip and dd.date between v_today and v_today + 15
              and coalesce((select max(w.fetched_at) from weather_forecasts w where w.day_id = dd.id), '-infinity') < now() - interval '20 minutes'
            order by dd.date loop
    perform net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/weather-pull',
                          body := jsonb_build_object('day_id', d.id), headers := '{"Content-Type":"application/json"}'::jsonb,
                          timeout_milliseconds := 120000);
    n := n + 1;
  end loop;
  if n > 0 then insert into app_logs (level, message, data) values ('info', 'planner_t_display_weather_kick', jsonb_build_object('trip', p_trip, 'days', n)); end if;
  return n;
exception when others then
  return 0;   -- a Re-plan never fails because of the stop weather
end $function$
;

do $do$
declare j record;
begin
  for j in select jobid, command from cron.job where jobname in ('hourly-weather-pull', 'daily-preview-refresh') loop
    if position('timeout_milliseconds' in j.command) = 0 then
      perform cron.alter_job(j.jobid, command := replace(j.command,
        $s$headers := '{"Content-Type":"application/json"}'::jsonb
      );$s$,
        $s$headers := '{"Content-Type":"application/json"}'::jsonb,
        timeout_milliseconds := 120000
      );$s$));
    end if;
  end loop;
end $do$;
