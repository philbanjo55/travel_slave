-- Round 14 (sixth review, N6-6; NOT applied: for review). Teton Live's stop weather was not pulled from 23:49 UTC 1 Dec to
-- 11:07 UTC 2 Dec (11 h; the plan is every 3 h for today + tomorrow). Two causes:
--
-- 1. By design: a trip with T refreshes gets its stop weather with each refresh, and the 3-hourly job
--    (hourly-weather-pull, UTC hours 2, 5, 8, ...) skips any trip with a refresh in the last 7 h. Teton Live's refresh
--    slots are 4:30 / 7:30 / 10:30 AM, 1:30 / 4:30 PM Jackson (11:30 ... 23:30 UTC): none from 4:30 PM to 4:30 AM. So the
--    2 and 5 UTC slots were skipped (the 23:30 refresh was under 7 h old) and the first slot that could pull was 08:07 UTC:
--    at best an 8.3-hour gap every night, whatever happens.
-- 2. The 08:07 slot queued Wed and Thu (cron run "2 rows") but weather-pull was never called (no call in the function
--    logs between 04:33 and 10:30; the Faroes refresh pulls at 10:30 went through, so the queue was not held by a 429).
--    weather_pull_tick deletes a queue row before its net.http_post, so a request pg_net never delivered is lost for
--    good; the next try was the 11:07 slot.
--
-- Fix:
-- a) hourly-weather-pull skips a day only when its stops' weather is fresh (newest pull under 2 h 45 min for today /
--    tomorrow, under 20 h for later days), whoever pulled it (a refresh, a Re-plan, this job); the 7-hour refresh rule
--    goes. Teton at night: 02 UTC skipped (23:49 pull 2.3 h old), 05, 08, 11 UTC pull: at most ~3 h between pulls.
--    Daytime adds nothing: a refresh pull 2 h 37 min before the job keeps it out, and weather_pull_tick's own 45-min rule
--    stays. Quota: ~2-3 extra day pulls a night per live trip (each ~30 Open-Meteo calls a stop: CLAUDE.md, plan A).
-- b) weather_pull_tick keeps a sent row (sent_at, tries) until the day's weather is newer than the send; a row sent
--    15+ min ago with old weather is sent again, at most 3 times in all, then dropped with an app_logs warning.
-- Undo: the definitions before this file are in scratchpad sense/r14/stop_weather_before.sql.

alter table public.weather_pull_queue add column if not exists sent_at timestamptz;
alter table public.weather_pull_queue add column if not exists tries int not null default 0;

-- A new ask for a day sent long ago (and not done) starts its tries again.
CREATE OR REPLACE FUNCTION public.weather_pull_enqueue(p_day uuid, p_body jsonb DEFAULT '{}'::jsonb, p_prio integer DEFAULT 1)
 RETURNS void
 LANGUAGE sql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
  insert into weather_pull_queue (day_id, body, prio) values (p_day, p_body, p_prio)
  on conflict (day_id) do update set prio = least(weather_pull_queue.prio, excluded.prio), body = excluded.body,
    sent_at = case when weather_pull_queue.sent_at < now() - interval '15 minutes' then null else weather_pull_queue.sent_at end,
    tries = case when weather_pull_queue.sent_at < now() - interval '15 minutes' then 0 else weather_pull_queue.tries end;
$function$;

CREATE OR REPLACE FUNCTION public.weather_pull_tick()
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare q record; v_old boolean;
begin
  if not pg_try_advisory_xact_lock(7391101) then return 0; end if;
  loop
    select * into q from weather_pull_queue
     where (sent_at is null or sent_at < now() - interval '15 minutes')
       and (prio = 0
            or not exists (select 1 from net._http_response r
                            where r.created > now() - interval '20 minutes' and r.content like '%Hourly API request limit%'))
     order by prio, coalesce(sent_at, queued_at) limit 1 for update skip locked;
    if q.day_id is null then return 0; end if;
    -- a mapped stop on the day whose weather is older than 45 min, or than the last send of this row
    v_old := exists (select 1 from stops s where s.day_id = q.day_id and s.lat is not null
                       and coalesce((select max(w.fetched_at) from weather_forecasts w where w.stop_id = s.id), '-infinity')
                           < least(now() - interval '45 minutes', coalesce(q.sent_at, 'infinity')));
    if not v_old then
      delete from weather_pull_queue where day_id = q.day_id;   -- done (by this row's send or by any other pull)
      continue;
    end if;
    if q.tries >= 3 then
      delete from weather_pull_queue where day_id = q.day_id;
      insert into app_logs (level, message, data)
      values ('warning', 'weather_pull_tick gave up', jsonb_build_object('day_id', q.day_id, 'tries', q.tries, 'sent_at', q.sent_at));
      continue;
    end if;
    update weather_pull_queue set sent_at = now(), tries = tries + 1 where day_id = q.day_id;
    perform net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/weather-pull',
                          body := jsonb_build_object('day_id', q.day_id) || q.body,
                          headers := '{"Content-Type":"application/json"}'::jsonb,
                          timeout_milliseconds := 120000);
    return 1;
  end loop;
end $function$;

select cron.schedule('hourly-weather-pull', '7 * * * *', $cron$
  select public.weather_pull_enqueue(d.id)
    from days d join trips t on t.id = d.trip_id
    cross join lateral (select (now() at time zone coalesce(t.timezone, 'UTC'))::date as today) l
   where d.date between l.today and l.today + 15
     and case when d.date <= l.today + 1 then extract(hour from now() at time zone 'UTC')::int % 3 = 2
              else extract(hour from now() at time zone 'UTC')::int = 11 end
     and t.archived is not true and t.id <> '7e57bed0-0000-4000-8000-000000000004'
     and (t.end_date is null or t.end_date >= l.today)
     -- round 14 (N6-6): a day is skipped only while its stops' weather is fresh, whoever pulled it (was: any trip with a
     -- T refresh in the last 7 h, which left Teton Live with no pull from 23:30 to 08:07 UTC every night)
     and exists (select 1 from stops s where s.day_id = d.id and s.lat is not null
                   and coalesce((select max(w.fetched_at) from weather_forecasts w where w.stop_id = s.id), '-infinity')
                       < now() - case when d.date <= l.today + 1 then interval '2 hours 45 minutes' else interval '20 hours' end)
   order by d.date, d.id;
$cron$);
