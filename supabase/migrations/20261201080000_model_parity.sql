-- One planner model on every trip, always (Phil, 30 Nov 2026: "I want the model to be set for all trips so if I change it
-- on a test trip I want it on the Faroes and I also want it on the Tetons ... parity everywhere always"; he had said the
-- same on 29 Nov: "All trips should be on it. All should be on the same").
-- 1. planner_t_all(patch, remove): a model switch goes on every planner_t_trips row and every running live publish run.
-- 2. planner_t_parity(): model switches whose value differs between trips (per-trip facts such as dates, bookings and
--    stop lists are left out); empty = parity. planner_t_parity_log() writes any difference to app_logs (hourly cron).
-- 3. Light tie-break (BM) and the arrival-day start now on both Faroes trips too; BM is the winner; a new trip gets them.
create or replace function public.planner_t_all(p_patch jsonb, p_remove text[] default '{}')
returns jsonb language plpgsql security definer set search_path to 'public' as $function$
declare n_trips int; n_runs int;
begin
  update planner_t_trips set config = (config - p_remove) || p_patch where trip_id is not null;
  get diagnostics n_trips = row_count;
  update replay_runs set config = (config - p_remove) || p_patch, updated_at = now()
   where status in ('queued', 'running') and coalesce((config ->> 'live')::boolean, false)
     and config ->> 'lane' is null and coalesce((config ->> 'publish')::boolean, false);
  get diagnostics n_runs = row_count;
  insert into app_logs (level, message, data) values ('info', 'planner_t_all', jsonb_build_object('patch', p_patch, 'remove', p_remove, 'trips', n_trips, 'runs', n_runs));
  return jsonb_build_object('trips', n_trips, 'live_runs', n_runs);
end $function$;
revoke all on function public.planner_t_all(jsonb, text[]) from public, anon, authenticated;

create or replace function public.planner_t_parity()
returns table(key text, vals jsonb) language sql stable security definer set search_path to 'public' as $function$
  with ks as (select distinct k from planner_t_trips t, jsonb_object_keys(t.config) k
               where k not in ('anchors_on', 'fixed_days', 'gear', 'locked_add', 'once_add', 'together_add', 'stops', 'trip_dates',
                               'dates', 'start', 'days', 'hotel', 'map_ids', 'name', 'trip', 'tz', 'refresh', 'review', 'tell',
                               -- the real Faroes trip plans its dawn step on the evening forecast: ECMWF's newer run is not out by a May sunrise there
                               'morning_fresh')),
       v as (select ks.k, t.trip_id, coalesce(t.config -> ks.k, 'null'::jsonb) val from ks cross join planner_t_trips t)
  select v.k, jsonb_object_agg(v.trip_id::text, v.val) from v group by v.k having count(distinct v.val::text) > 1 order by 1;
$function$;
revoke all on function public.planner_t_parity() from public, anon, authenticated;

create or replace function public.planner_t_parity_log()
returns int language plpgsql security definer set search_path to 'public' as $function$
declare n int;
begin
  select count(*) into n from planner_t_parity();
  if n > 0 then
    insert into app_logs (level, message, data)
    select 'warn', 'planner_t_parity', jsonb_build_object('differences', jsonb_object_agg(p.key, p.vals)) from planner_t_parity() p;
  end if;
  return n;
end $function$;
revoke all on function public.planner_t_parity_log() from public, anon, authenticated;

select planner_t_all('{"light_tb": "all", "version": "BM", "arrive_start": true}'::jsonb);
update planner_versions set status = 'contender' where letter = 'BL' and status = 'winner';
update planner_versions set status = 'winner' where letter = 'BM';

create or replace function public.planner_t_autoadd()
 returns integer language plpgsql set search_path to 'public' as $function$
declare n int;
begin
  insert into planner_t_trips (trip_id, config, note)
  select t.id,
         '{"kinds": ["mrmc"], "polish_k": 7, "split_mc": true, "budget_ms": 700, "mr_commit": "departure",
           "morning_fresh": true, "split_morning": true, "sbfix": true, "mustfix": true, "tickfix": true, "one_pass": true, "chain_nights": true, "fc_live": true, "tier_first": true, "tier_ladder": true, "nopk": true, "fc_days": 7, "fc_live_days": 7, "req_budget_ms": 900,
           "light_tb": "all", "arrive_start": true, "version": "BM"}'::jsonb,
         'T by default: no once-only / keep-together / booking rules beyond the stops'' own settings yet.'
    from trips t
   where not coalesce(t.archived, false)
     and t.id <> '7e57bed0-0000-4000-8000-000000000001'
     and exists (select 1 from stops s join solver_stop_settings ss on ss.stop_id = s.id where s.trip_id = t.id and ss.tier is not null)
     and exists (select 1 from days d where d.trip_id = t.id and d.date >= current_date)
  on conflict (trip_id) do nothing;
  get diagnostics n = row_count;
  return n;
end $function$;

select cron.schedule('planner-t-parity', '19 * * * *', $$select planner_t_parity_log()$$);
