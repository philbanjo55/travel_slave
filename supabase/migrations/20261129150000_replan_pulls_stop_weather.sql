-- 29 Nov 2026 (Phil: "If I replan T I want it to pull latest weather on each stop ... This stop says 11 hours ago").
-- Two weather feeds: T's planning forecast (replay_fetch, pulled by a Re-plan since 28 Nov) and the stop cards' display
-- weather (weather_forecasts via weather-pull: hourly for today and tomorrow, 05/11/17/23 UTC for later days). A Re-plan
-- now also asks weather-pull for every trip day from today whose stop weather is 20+ minutes old. Skipped at :05-:12 UTC
-- (the hourly pull runs at :07 and Open-Meteo's per-minute quota is shared) and on the robot trip (no weather of its own).
create or replace function public.planner_t_display_weather_kick(p_trip uuid) returns int
 language plpgsql security definer set search_path to 'public' as $f$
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
                          body := jsonb_build_object('day_id', d.id), headers := '{"Content-Type":"application/json"}'::jsonb);
    n := n + 1;
  end loop;
  if n > 0 then insert into app_logs (level, message, data) values ('info', 'planner_t_display_weather_kick', jsonb_build_object('trip', p_trip, 'days', n)); end if;
  return n;
exception when others then
  return 0;   -- a Re-plan never fails because of the stop weather
end $f$;
revoke all on function public.planner_t_display_weather_kick(uuid) from public, anon, authenticated;

CREATE OR REPLACE FUNCTION public.planner_t_replan_one(p_trip uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare m jsonb; r jsonb; w jsonb; v_wait boolean;
begin
  m := planner_t_replan_mode(p_trip);
  if not coalesce((m ->> 'ok')::boolean, false) then return m; end if;
  -- The newest forecast for the later days first (Phil, 28 Nov 2026: "this should also happen whenever I do a full
  -- replan by clicking the button"): today's re-plan goes ahead at once, the rest of the trip waits for it.
  v_wait := replay_live_refresh_request(p_trip, case when m ->> 'mode' = 'today' then null else 'week' end);
  -- The stop cards' weather too (Phil, 29 Nov 2026: "If I replan T I want it to pull latest weather on each stop").
  perform planner_t_display_weather_kick(p_trip);
  if m ->> 'mode' = 'today' then
    r := planner_t_now(p_trip);
    if not coalesce((r ->> 'ok')::boolean, false) then
      w := planner_t_replan(p_trip);
      return jsonb_build_object('ok', coalesce((w ->> 'ok')::boolean, false), 'mode', 'rest', 'week', w, 'now_error', r ->> 'error');
    end if;
    if not coalesce((m ->> 'one_pass')::boolean, false) then w := planner_t_replan(p_trip); end if;
    return jsonb_build_object('ok', true, 'mode', 'today', 'now', r, 'week', w, 'one_pass', (m -> 'one_pass'));
  end if;
  -- Tomorrow on: with a refresh under way the week is planned when it is done (replay_live_refresh_tick).
  if v_wait then
    return jsonb_build_object('ok', true, 'mode', 'rest', 'week', jsonb_build_object('ok', true, 'run', null, 'waiting', 'forecast', 'since', now()));
  end if;
  w := planner_t_replan(p_trip);
  return jsonb_build_object('ok', coalesce((w ->> 'ok')::boolean, false), 'mode', 'rest', 'week', w);
end $function$

;
