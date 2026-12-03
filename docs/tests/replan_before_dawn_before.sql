CREATE OR REPLACE FUNCTION public.planner_t_replan_mode(p_trip uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v_tz text; v_today date; v record; v_one boolean;
begin
  if not exists (select 1 from planner_t_trips where trip_id = p_trip) then
    return jsonb_build_object('ok', false, 'error', 'T does not plan this trip');
  end if;
  select coalesce(timezone, 'UTC') into v_tz from trips where id = p_trip;
  v_today := (now() at time zone v_tz)::date;
  select x.* into v from replay_runs x
   where x.trip_id = p_trip and x.status = 'running' and coalesce((x.config ->> 'live')::boolean, false)
     and coalesce((x.config ->> 'publish')::boolean, false) and not coalesce((x.config ->> 'draft')::boolean, false)
     and v_today between x.start_date and x.start_date + x.nights - 1
   order by x.id desc limit 1;
  v_one := coalesce(v.config ->> 'one_pass' = 'true', false);
  if v.id is not null and exists (select 1 from replay_live_today t where t.run_id = v.id and t.replay_date = v_today)
     and exists (select 1 from solver_runs r join solver_plans p on p.run_id = r.id and p.rank = 1
                  cross join jsonb_array_elements(p.visits) x
                  where r.id = (select r2.id from solver_runs r2 where r2.trip_id = p_trip and r2.plan_date = v_today
                                   and r2.params ->> 'planner' = 'T' and r2.params ->> 'step' in ('night', 'morning', 'early', 'now')
                                 order by r2.created_at desc limit 1)
                    and not coalesce((x ->> 'done')::boolean, false) and (x ->> 'end')::timestamptz > now()) then
    return jsonb_build_object('ok', true, 'mode', 'today', 'one_pass', v_one);
  end if;
  return jsonb_build_object('ok', true, 'mode', 'rest', 'one_pass', v_one);
end $function$
;
CREATE OR REPLACE FUNCTION public.planner_t_now(p_trip uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v record; v_tz text; v_today date; v_night int; v_req record;
begin
  select coalesce(timezone, 'UTC') into v_tz from trips where id = p_trip;
  if v_tz is null then return jsonb_build_object('ok', false, 'error', 'trip not found'); end if;
  v_today := (now() at time zone v_tz)::date;
  select x.* into v from replay_runs x
   where x.trip_id = p_trip and x.status = 'running' and coalesce((x.config ->> 'live')::boolean, false)
     and coalesce((x.config ->> 'publish')::boolean, false) and not coalesce((x.config ->> 'draft')::boolean, false)
     and v_today between x.start_date and x.start_date + x.nights - 1
   order by x.id desc limit 1;
  if v is null then return jsonb_build_object('ok', false, 'error', 'T is not planning today for this trip'); end if;
  v_night := v_today - v.start_date;
  if not exists (select 1 from replay_live_today where run_id = v.id and replay_date = v_today) then
    return jsonb_build_object('ok', false, 'error', 'T has not made today''s morning re-plan yet: it comes about 30 min before sunrise');
  end if;
  -- One at a time: a request still running (or made in the last minute) is reused.
  select * into v_req from planner_t_now
   where run_id = v.id and replay_date = v_today and (status in ('queued', 'planning') or requested_at > now() - interval '1 minute')
   order by id desc limit 1;
  if v_req.id is not null then
    return jsonb_build_object('ok', true, 'id', v_req.id, 'since', v_req.requested_at, 'reused', true);
  end if;
  insert into planner_t_now (trip_id, run_id, night, replay_date) values (p_trip, v.id, v_night, v_today) returning * into v_req;
  -- This hour's camera pictures (webcam-archive skips cameras already taken this hour, and the dark).
  perform net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/webcam-archive',
    body := '{}'::jsonb, headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 1000);
  return jsonb_build_object('ok', true, 'id', v_req.id, 'since', v_req.requested_at, 'reused', false);
end $function$
;
