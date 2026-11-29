-- 29 Nov 2026 (Phil: "For each trip or live trip we need to know what version of T is running, I thought it was one
-- app setting? Seems like it's per trip"). T's settings are per trip (planner_t_trips.config, copied to each live run).
-- A trip on a model other than the winner carries its letter in config.version; published plans are stamped with it
-- (solver-replay), else with the winner. planner_t_versions() lists every trip's T and what it runs.
update planner_versions set name = 'GOD first + strict ladder + 7 days of forecast (GOD and S before every place, lowest tier dropped first)'
 where letter = 'BL';

create or replace function public.planner_t_model(p_trip uuid, p_model text) returns jsonb
 language plpgsql security definer set search_path to 'public' as $f$
declare v_add jsonb := '{"tier_first": true, "tier_ladder": true, "fc_days": 7, "fc_live_days": 7, "version": "BL"}'::jsonb; n int; m int;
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
    update planner_t_trips set config = (config - 'tier_first' - 'tier_ladder' - 'fc_live_days' - 'version') || '{"fc_days": 3}'::jsonb where trip_id = p_trip;
    update replay_runs set config = (config - 'tier_first' - 'tier_ladder' - 'fc_live_days' - 'version') || '{"fc_days": 3}'::jsonb, updated_at = now()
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

update planner_lab set extra = extra || '{"version": "BK"}'::jsonb where name = 'old_model';
select planner_t_model('7e57bed0-0000-4000-8000-000000000003', 'new');

create or replace function public.planner_t_versions()
 returns table (trip text, version text, version_name text, beside text)
 language sql stable security definer set search_path to 'public' as $f$
  with w as (select letter from planner_versions where status = 'winner')
  select t.title, coalesce(p.config ->> 'version', (select letter from w)),
         (select v.name from planner_versions v where v.letter = coalesce(p.config ->> 'version', (select letter from w))),
         (select string_agg(l.name, ', ') from planner_lab l where l.trip_id = p.trip_id and l.active)
    from planner_t_trips p join trips t on t.id = p.trip_id order by t.start_date
$f$;
revoke all on function public.planner_t_versions() from public, anon, authenticated;
