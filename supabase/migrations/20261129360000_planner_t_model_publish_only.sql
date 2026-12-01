-- planner_t_model also switched the side-by-side comparison runs (live_old / live_L / live_T, not published), which
-- must keep the version they compare (29 Nov 2026: switching the real Grand Teton trip changed 8 of them; restored at
-- once, none had planned). Now only the trip's published live T runs change.
CREATE OR REPLACE FUNCTION public.planner_t_model(p_trip uuid, p_model text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v_add jsonb := '{"tier_first": true, "tier_ladder": true, "fc_days": 7, "fc_live_days": 7, "version": "BL"}'::jsonb; n int; m int;
begin
  if p_model not in ('new', 'old') then raise exception 'model is new or old'; end if;
  if p_model = 'new' then
    update planner_t_trips set config = config || v_add where trip_id = p_trip;
    update replay_runs set config = config || v_add, updated_at = now()
     where trip_id = p_trip and status in ('queued', 'running') and coalesce((config ->> 'live')::boolean, false)
       and config ->> 'lane' is null and coalesce((config ->> 'publish')::boolean, false);
    get diagnostics n = row_count;
    update planner_lab set active = (name = 'old_model') where trip_id = p_trip and name in ('old_model', 'god_first');
  else
    update planner_t_trips set config = (config - 'tier_first' - 'tier_ladder' - 'fc_live_days' - 'version') || '{"fc_days": 3}'::jsonb where trip_id = p_trip;
    update replay_runs set config = (config - 'tier_first' - 'tier_ladder' - 'fc_live_days' - 'version') || '{"fc_days": 3}'::jsonb, updated_at = now()
     where trip_id = p_trip and status in ('queued', 'running') and coalesce((config ->> 'live')::boolean, false)
       and config ->> 'lane' is null and coalesce((config ->> 'publish')::boolean, false);
    get diagnostics n = row_count;
    update planner_lab set active = (name = 'god_first') where trip_id = p_trip and name in ('old_model', 'god_first');
  end if;
  select count(*) into m from planner_lab where trip_id = p_trip and active;
  insert into app_logs (level, message, data) values ('info', 'planner_t_model', jsonb_build_object('trip', p_trip, 'model', p_model, 'runs', n));
  return jsonb_build_object('trip', p_trip, 'model', p_model, 'live_runs_changed', n, 'lab_active', m);
end $function$;
