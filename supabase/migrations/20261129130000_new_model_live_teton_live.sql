-- 29 Nov 2026 (Phil: "Put the new model live on test, while still running the old model so I can test it here too.
-- Make it easily revertable if after the round 3 test it's not good"). The new model = planner version BL:
-- GOD first + strict ladder + 7 days of forecast (tier_first, tier_ladder, fc_days 7, fc_live_days 7).
-- planner_t_model(trip, 'new' | 'old') switches a trip's T (its planner_t_trips config and its running live T runs,
-- lab copies left alone). The old model keeps running beside it as the lab copy 'old_model' (nightly plans, graded by
-- the cameras, never shown in the app). Revert: select planner_t_model('<trip>', 'old').
create or replace function public.planner_t_model(p_trip uuid, p_model text) returns jsonb
 language plpgsql security definer set search_path to 'public' as $f$
declare v_add jsonb := '{"tier_first": true, "tier_ladder": true, "fc_days": 7, "fc_live_days": 7}'::jsonb; n int; m int;
begin
  if p_model not in ('new', 'old') then raise exception 'model is new or old'; end if;
  if p_model = 'new' then
    update planner_t_trips set config = config || v_add where trip_id = p_trip;
    update replay_runs set config = config || v_add, updated_at = now()
     where trip_id = p_trip and status in ('queued', 'running') and coalesce((config ->> 'live')::boolean, false)
       and config ->> 'lane' is null;
    get diagnostics n = row_count;
    update planner_lab set active = (name = 'old_model') where trip_id = p_trip and name in ('old_model', 'god_first');
  else
    update planner_t_trips set config = (config - 'tier_first' - 'tier_ladder' - 'fc_live_days') || '{"fc_days": 3}'::jsonb where trip_id = p_trip;
    update replay_runs set config = (config - 'tier_first' - 'tier_ladder' - 'fc_live_days') || '{"fc_days": 3}'::jsonb, updated_at = now()
     where trip_id = p_trip and status in ('queued', 'running') and coalesce((config ->> 'live')::boolean, false)
       and config ->> 'lane' is null;
    get diagnostics n = row_count;
    update planner_lab set active = (name = 'god_first') where trip_id = p_trip and name in ('old_model', 'god_first');
  end if;
  select count(*) into m from planner_lab where trip_id = p_trip and active;
  insert into app_logs (level, message, data) values ('info', 'planner_t_model', jsonb_build_object('trip', p_trip, 'model', p_model, 'runs', n));
  return jsonb_build_object('trip', p_trip, 'model', p_model, 'live_runs_changed', n, 'lab_active', m);
end $f$;
revoke all on function public.planner_t_model(uuid, text) from public, anon, authenticated;

insert into planner_lab (trip_id, name, extra, active, note)
select '7e57bed0-0000-4000-8000-000000000003', 'old_model',
       '{"tier_first": false, "tier_ladder": false, "fc_days": 3, "fc_live_days": 3}'::jsonb, false,
       'The model before BL (T as of 28 Nov 2026), planning beside the new model on Teton Live (Phil 29 Nov 2026)'
where not exists (select 1 from planner_lab where trip_id = '7e57bed0-0000-4000-8000-000000000003' and name = 'old_model');

select planner_t_model('7e57bed0-0000-4000-8000-000000000003', 'new');
