-- Round 14 (sixth review, N6-4; APPLIED 3 Dec 2026 ~3:20 PM ET, Phil: "Ok yes put it in"). Before dawn on a trip day, Re-plan answered "Tomorrow on" and
-- took the later-days route: planner_t_replan_mode counts today only once T has a live day step for it
-- (replay_live_today: written by the dawn, camera and now steps), and planner_t_now refused without one ("T has not made
-- today's morning re-plan yet"). Wed 2 Dec at 1:56 AM Jackson: every stop of the day still ahead, the evening plan for
-- Wed made, no live step until the dawn look (~6:40 AM), so the tap re-planned Thu on and left Wed as it was.
--
-- Fix (routing only; how T plans is unchanged): between the evening plan and the dawn step the live run holds the evening
-- plan for today in replay_run_state.sets.pending (night = today, stage 'night', visits / units in replay_live_today's
-- own format: solver-replay saves both with the same code). planner_t_now copies that plan into replay_live_today
-- (step 'night') when today has no row yet, so the Re-plan now path rebuilds today's evening plan, re-plans the rest of
-- today from now and (one_pass) goes on to the later days, as it does after dawn. The dawn step still re-plans today from
-- its own evening plan at its time and overwrites the row (solver-replay upserts it); nothing reads the row before then
-- except these two functions and planner_t_note_replan (which handles the pending case itself, first).
--
-- Test before relying on it: on the robot trip (7e57bed0-...-000000000004) between its evening plan and its dawn step,
-- select planner_t_replan_mode(trip) -> mode 'today'; select planner_t_replan_one(trip) -> mode 'today', a planner_t_now
-- id; the 'T: re-plan now' plan for today and a draft_T from tomorrow follow. Undo: the definitions before this file
-- (pg_get_functiondef saved in scratchpad sense/r14/replan_before_dawn_before.sql).

-- The evening plan for today, waiting for the dawn step (null when there is none: the dawn step has run, or no plan).
create or replace function public.planner_t_today_pending(p_run bigint, p_day date)
 returns jsonb
 language sql
 stable security definer
 set search_path to 'public'
as $function$
  select jsonb_build_object('kind', s.kind, 'visits', s.sets -> 'pending' -> 'visits', 'units', coalesce(s.sets -> 'pending' -> 'units', '[]'::jsonb))
    from replay_runs x join replay_run_state s on s.run_id = x.id
   where x.id = p_run
     and s.status = 'idle'
     and (s.sets -> 'pending' ->> 'night') ~ '^\d+$'
     and x.start_date + (s.sets -> 'pending' ->> 'night')::int = p_day
     and coalesce(s.sets -> 'pending' ->> 'stage', 'night') = 'night'
     and jsonb_typeof(s.sets -> 'pending' -> 'visits') = 'array'
     and jsonb_array_length(s.sets -> 'pending' -> 'visits') > 0
   order by s.kind limit 1
$function$;
revoke all on function public.planner_t_today_pending(bigint, date) from public, anon, authenticated;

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
  -- round 14 (N6-4): today counts from T's evening plan for it too, before the dawn step (planner_t_now starts from it)
  if v.id is not null and (exists (select 1 from replay_live_today t where t.run_id = v.id and t.replay_date = v_today)
                           or planner_t_today_pending(v.id, v_today) is not null)
     and exists (select 1 from solver_runs r join solver_plans p on p.run_id = r.id and p.rank = 1
                  cross join jsonb_array_elements(p.visits) x
                  where r.id = (select r2.id from solver_runs r2 where r2.trip_id = p_trip and r2.plan_date = v_today
                                   and r2.params ->> 'planner' = 'T' and r2.params ->> 'step' in ('night', 'morning', 'early', 'now')
                                 order by r2.created_at desc limit 1)
                    and not coalesce((x ->> 'done')::boolean, false) and (x ->> 'end')::timestamptz > now()) then
    return jsonb_build_object('ok', true, 'mode', 'today', 'one_pass', v_one);
  end if;
  return jsonb_build_object('ok', true, 'mode', 'rest', 'one_pass', v_one);
end $function$;

CREATE OR REPLACE FUNCTION public.planner_t_now(p_trip uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v record; v_tz text; v_today date; v_night int; v_req record; v_pend jsonb;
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
    -- round 14 (N6-4): before the dawn step, today's plan as it stands is T's evening plan for it (the pending night
    -- plan, saved in replay_live_today's own format): start from that, as the dawn step itself does.
    v_pend := planner_t_today_pending(v.id, v_today);
    if v_pend is null then
      return jsonb_build_object('ok', false, 'error', 'T has not made today''s morning re-plan yet: it comes about 30 min before sunrise');
    end if;
    insert into replay_live_today (run_id, kind, replay_date, step, visits, units, mr, updated_at)
    values (v.id, v_pend ->> 'kind', v_today, 'night', v_pend -> 'visits', v_pend -> 'units', null, now())
    on conflict (run_id, kind, replay_date) do nothing;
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
end $function$;
