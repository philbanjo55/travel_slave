-- Light only a tie-break, live (Phil, 30 Nov 2026 evening: "Yes switch it"). The chance that the peaks are out decides
-- where T goes; light only picks between options whose odds are about equal (a clear-peaks moment counts
-- 0.9 + 0.1 x light). Tested 30 Nov as light_tb 'all' (lbC56 / lb*_oct / lb*_nov): GOD / S good shots unchanged.
--   select planner_t_light('<trip>', 'tiebreak');   -- on: config light_tb 'all', version BM, the old light rule beside it in the lab
--   select planner_t_light('<trip>', 'normal');     -- back: light_tb removed, version BL
insert into planner_versions (letter, name, kind, settings, built_on, result_config, code, vs_winner, status, note)
values ('BM', 'Light only a tie-break (peaks out first; light picks between near-equal odds)', 'mrmc',
        '{"tier_first": true, "tier_ladder": true, "fc_days": 7, "fc_live_days": 7, "light_tb": "all"}'::jsonb, 'BL', 'lbC56',
        'solver-replay 30 Nov 2026 (light_tb)', 'winter 56 weeks vs wkN56: GOD +0.07 +/- 0.04, S -0.11 +/- 0.06 a week, October and November no GOD / S change',
        'contender', 'Phil 30 Nov 2026: yes switch it. Teton Live first, the old light rule beside it as lab copy old_light.')
on conflict (letter) do nothing;

insert into planner_lab (trip_id, name, extra, active, note)
select '7e57bed0-0000-4000-8000-000000000003', 'old_light', '{"light_tb": null, "version": "BL"}'::jsonb, false,
       'BL with the light rule before the tie-break (light scales a clear shot 60-100%), beside T on Teton Live (Phil 30 Nov 2026)'
 where not exists (select 1 from planner_lab where trip_id = '7e57bed0-0000-4000-8000-000000000003' and name = 'old_light');
-- the older side copy stays what it was: the model before BL, with the light rule it had
update planner_lab set extra = extra || '{"light_tb": null}'::jsonb where name = 'old_model';

create or replace function public.planner_t_light(p_trip uuid, p_mode text) returns jsonb
language plpgsql security definer set search_path to 'public' as $fn$
declare n int;
begin
  if p_mode not in ('tiebreak', 'normal') then raise exception 'mode is tiebreak or normal'; end if;
  if p_mode = 'tiebreak' then
    update planner_t_trips set config = config || '{"light_tb": "all", "version": "BM"}'::jsonb where trip_id = p_trip;
    update replay_runs set config = config || '{"light_tb": "all", "version": "BM"}'::jsonb, updated_at = now()
     where trip_id = p_trip and status in ('queued', 'running') and coalesce((config ->> 'live')::boolean, false)
       and config ->> 'lane' is null and coalesce((config ->> 'publish')::boolean, false);
    get diagnostics n = row_count;
    update planner_lab set active = true where trip_id = p_trip and name = 'old_light';
  else
    update planner_t_trips set config = (config - 'light_tb') || '{"version": "BL"}'::jsonb where trip_id = p_trip;
    update replay_runs set config = (config - 'light_tb') || '{"version": "BL"}'::jsonb, updated_at = now()
     where trip_id = p_trip and status in ('queued', 'running') and coalesce((config ->> 'live')::boolean, false)
       and config ->> 'lane' is null and coalesce((config ->> 'publish')::boolean, false);
    get diagnostics n = row_count;
    update planner_lab set active = false where trip_id = p_trip and name = 'old_light';
  end if;
  insert into app_logs (level, message, data) values ('info', 'planner_t_light', jsonb_build_object('trip', p_trip, 'mode', p_mode, 'runs', n));
  return jsonb_build_object('trip', p_trip, 'mode', p_mode, 'live_runs_changed', n);
end $fn$;
revoke all on function public.planner_t_light(uuid, text) from public, anon, authenticated;
