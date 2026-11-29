-- A Re-plan pulls fresh weather after tomorrow's evening plan is made (before: never after the 19:30 download).
CREATE OR REPLACE FUNCTION public.replay_live_refresh_request(p_trip uuid, p_after text DEFAULT NULL::text)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public', 'extensions'
AS $function$
declare t record; q record; v_tz text; v_day date;
begin
  select * into t from planner_t_trips p where p.trip_id = p_trip;
  if t.trip_id is null or not coalesce((t.config ->> 'refresh')::boolean, false) then return false; end if;
  if exists (select 1 from replay_live_refresh x where x.trip_id = p_trip and x.status in ('fetching', 'building') and x.created_at > now() - interval '6 minutes') then
    if p_after is not null then update replay_live_refresh set after = p_after where trip_id = p_trip and status in ('fetching', 'building'); end if;
    return true;
  end if;
  select x.* into q from replay_runs x
   where x.trip_id = p_trip and x.status = 'running' and coalesce((x.config ->> 'live')::boolean, false)
     and coalesce((x.config ->> 'publish')::boolean, false) and not coalesce((x.config ->> 'draft')::boolean, false) and x.config ->> 'lane' is null
   order by x.id desc limit 1;
  if q.id is null then return false; end if;
  select coalesce(tr.timezone, 'UTC') into v_tz from trips tr where tr.id = p_trip;
  v_day := (now() at time zone v_tz)::date + 1;
  if v_day not between q.start_date and q.start_date + q.nights - 1 then return false; end if;
  if exists (select 1 from replay_live_refresh x where x.trip_id = p_trip and x.status = 'done' and x.start_day = v_day and x.updated_at > now() - interval '20 minutes') then return false; end if;
  -- The evening download already made tomorrow's rows (not background ones): they are the newest there is to plan on.
  -- 29 Nov 2026 (Phil: "Why is it using the almost hour old weather"): only until tomorrow's evening plan is made;
  -- after it, a Re-plan pulls again (the 20-minute rule above still holds).
  if exists (select 1 from replay_fetch f where f.kind = 'live' and f.start_date = v_day and not f.bg
              and f.point_key in (select p.point_key from replay_live_points(p_trip, 'fc') p))
     and not exists (select 1 from replay_run_state s where s.run_id = q.id
                      and (s.night > v_day - q.start_date or (s.sets -> 'pending' ->> 'night')::int = v_day - q.start_date)) then return false; end if;
  perform replay_live_refresh_start(p_trip, date_trunc('second', now()), v_day, coalesce((q.config ->> 'wx')::boolean, false), true, p_after);
  if not exists (select 1 from cron.job where jobname = 'replay-fetch') then
    perform cron.schedule('replay-fetch', '0-6,8-59 * * * *', 'select public.replay_fetch_tick();');
  end if;
  if coalesce((q.config ->> 'wx')::boolean, false) and not exists (select 1 from cron.job where jobname = 'replay-fetchx') then
    perform cron.schedule('replay-fetchx', '0-6,8-59 * * * *', 'select public.replay_fetchx_tick();');
  end if;
  return true;
exception when others then
  -- A Re-plan never fails because the refresh could not start.
  insert into app_logs (level, message, data) values ('warn', 'replay_live_refresh_request', jsonb_build_object('trip', p_trip, 'error', sqlerrm));
  return false;
end $function$

;
