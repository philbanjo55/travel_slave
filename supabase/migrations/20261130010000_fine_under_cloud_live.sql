-- "Fine under cloud" live (Phil, 30 Nov 2026: marked Swan Lake and Emily's Pond fine in cloud, "If I say fog is ok for
-- a ski trip it will do that one first right"). Run config nopk (builds at lead + 1280): a stop whose
-- solver_stop_settings.needs_peaks is false keeps its value when the peaks are hidden. Only stops Phil marks change.
-- Undo: config - 'nopk' in the same rows, and planner_t_autoadd without it.
update planner_t_trips set config = config || '{"nopk": true}'::jsonb where trip_id is not null;
update replay_runs set config = config || '{"nopk": true}'::jsonb
 where status = 'running' and coalesce((config ->> 'publish')::boolean, false);
CREATE OR REPLACE FUNCTION public.planner_t_autoadd()
 RETURNS integer
 LANGUAGE plpgsql
 SET search_path TO 'public'
AS $function$
declare n int;
begin
  insert into planner_t_trips (trip_id, config, note)
  select t.id,
         '{"kinds": ["mrmc"], "polish_k": 7, "split_mc": true, "budget_ms": 700, "mr_commit": "departure",
           "morning_fresh": true, "split_morning": true, "sbfix": true, "mustfix": true, "tickfix": true, "one_pass": true, "chain_nights": true, "fc_live": true, "tier_first": true, "tier_ladder": true, "nopk": true, "fc_days": 7, "fc_live_days": 7, "req_budget_ms": 900}'::jsonb,
         'T by default: no once-only / keep-together / booking rules beyond the stops'' own settings yet.'
    from trips t
   where not coalesce(t.archived, false)
     and t.id <> '7e57bed0-0000-4000-8000-000000000001'
     and exists (select 1 from stops s join solver_stop_settings ss on ss.stop_id = s.id where s.trip_id = t.id and ss.tier is not null)
     and exists (select 1 from days d where d.trip_id = t.id and d.date >= current_date)
  on conflict (trip_id) do nothing;
  get diagnostics n = row_count;
  return n;
end $function$

;
