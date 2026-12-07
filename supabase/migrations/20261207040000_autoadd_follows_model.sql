-- A new trip gets T's current model (7 Dec 2026, Phil: one planner model on every trip, always).
-- planner_t_autoadd still handed a new trip BN's switches (no copyfix / early_rest / the 7 Dec fix + A).
-- Now it copies the model keys from Teton Live's row (the parity keys: everything but per-trip facts),
-- so a new trip always plans like every other trip. Fallback: the old fixed JSON.
create or replace function public.planner_t_autoadd()
 returns integer
 language plpgsql
 set search_path to 'public'
as $function$
declare n int; v_model jsonb;
begin
  select config - array['anchors_on', 'fixed_days', 'gear', 'locked_add', 'once_add', 'together_add', 'stops', 'trip_dates',
                        'dates', 'start', 'days', 'hotel', 'map_ids', 'name', 'trip', 'tz', 'refresh', 'review', 'tell']
    into v_model
    from planner_t_trips where trip_id = '7e57bed0-0000-4000-8000-000000000003';
  v_model := coalesce(v_model,
         '{"kinds": ["mrmc"], "polish_k": 7, "split_mc": true, "budget_ms": 700, "mr_commit": "departure",
           "morning_fresh": true, "split_morning": true, "sbfix": true, "mustfix": true, "tickfix": true, "one_pass": true, "chain_nights": true, "fc_live": true, "tier_first": true, "tier_ladder": true, "nopk": true, "fc_days": 7, "fc_live_days": 7, "req_budget_ms": 900,
           "light_tb": "all", "arrive_start": true, "protect_long_big": true, "version": "BN"}'::jsonb);
  insert into planner_t_trips (trip_id, config, note)
  select t.id, v_model,
         'T by default (model copied from Teton Live): no once-only / keep-together / booking rules beyond the stops'' own settings yet.'
    from trips t
   where not coalesce(t.archived, false)
     and t.id <> '7e57bed0-0000-4000-8000-000000000001'
     and exists (select 1 from stops s join solver_stop_settings ss on ss.stop_id = s.id where s.trip_id = t.id and ss.tier is not null)
     and exists (select 1 from days d where d.trip_id = t.id and d.date >= current_date)
  on conflict (trip_id) do nothing;
  get diagnostics n = row_count;
  return n;
end $function$;
