-- 29 Nov 2026 (emulator walk): a second Re-plan within 2 minutes of the last returned the finished plan and did nothing,
-- even after a stop was nailed in between. A finished draft is now reused for 20 s only and only if nothing changed.
CREATE OR REPLACE FUNCTION public.planner_t_replan(p_trip uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v_run bigint; v_at timestamptz;
begin
  if not exists (select 1 from planner_t_trips where trip_id = p_trip) then
    return jsonb_build_object('ok', false, 'error', 'T does not plan this trip');
  end if;
  select id, (config ->> 'made')::timestamptz into v_run, v_at from replay_runs
   where trip_id = p_trip and config ->> 'name' = 'draft_T'
     -- 29 Nov 2026 (emulator walk): a finished draft is reused only for 20 s and only when no stop setting (a nail, a tier)
     -- or note changed since it was made; before, a Re-plan within 2 min of the last one did nothing (Phil nails, taps again).
     and (status in ('queued', 'running')
          or ((config ->> 'made')::timestamptz > now() - interval '20 seconds'
              and not exists (select 1 from solver_stop_settings ss join stops st on st.id = ss.stop_id
                               where st.trip_id = p_trip and ss.updated_at > (config ->> 'made')::timestamptz)
              and not exists (select 1 from t_notes n where n.trip_id = p_trip and n.created_at > (config ->> 'made')::timestamptz)))
   order by id desc limit 1;
  if v_run is not null then
    return jsonb_build_object('ok', true, 'run', v_run, 'since', v_at, 'reused', true);
  end if;
  perform planner_t_week(p_trip);
  select id, (config ->> 'made')::timestamptz into v_run, v_at from replay_runs where trip_id = p_trip and config ->> 'name' = 'draft_T' order by id desc limit 1;
  return jsonb_build_object('ok', true, 'run', v_run, 'since', v_at, 'reused', false);
end $function$

;
