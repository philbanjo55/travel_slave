-- Forecast on later days + Re-plan from now on, LIVE (Phil, 28 Nov 2026: "anything new that we're currently testing
-- ... just push that to the test app I'm pretty confident in those and then only revert if and only if those multi-day
-- tests show regressions"). solver-replay deployed with the fc_live switch (sha 1aac35a6..., = repo); every T trip's
-- config gets fc_live, so each rest-of-trip draft plans the days the forecast reaches on the forecast. Version BK is
-- the winner (BH contender). The lab side-by-side keeps running as the regression watch: A now says fc_live false
-- (it used to inherit the trip config), B true. planner_t_from_now (20261128060000) applied with this.
-- Tests before: switch off = identical plans; winters +1.15 +/- 0.23 points per re-plan (56 weeks), Faroes +1.21 +/- 0.30.
-- Undo: update planner_t_trips set config = config - 'fc_live' where trip_id is not null (and BH back to winner).
update planner_versions set status = 'contender', updated_at = now() where letter = 'BH';
insert into planner_versions (letter, name, kind, settings, built_on, result_config, code, vs_winner, status, note)
values ('BK', 'BH + forecast on the later days of every re-plan (rest-of-trip drafts)', 'mrmc',
        '{"mustfix": true, "tickfix": true, "one_pass": true, "chain_nights": true, "fc_live": true}'::jsonb, 'BH', 'fc_sim',
        'solver-replay 28 Nov 2026 (fc_live)', 'noon re-plan sim vs BH: winters +1.15 +/- 0.23 per re-plan, Faroes +1.21 +/- 0.30, places same',
        'winner', '28 Nov 2026, live on Phil''s word, lab shadow lab_fc_A / lab_fc_B is the regression watch');
update planner_t_trips set config = config || '{"fc_live": true}'::jsonb where trip_id is not null;
create or replace function lab_fc_shadow_tick() returns int
language plpgsql security definer set search_path to 'public' as $f$
declare t record; v_loc timestamp; v_slot text; n int := 0; v_at timestamptz := now();
begin
  for t in select x.id, coalesce(x.timezone, 'UTC') tz from trips x
            where x.id in ('7e57bed0-0000-4000-8000-000000000003', '7e57bed0-0000-4000-8000-000000000002') loop
    v_loc := v_at at time zone t.tz;
    v_slot := case when v_loc::time >= time '12:00' and v_loc::time < time '12:10' then 'noon'
                   when v_loc::time >= time '20:50' and v_loc::time < time '21:00' then 'evening' end;
    continue when v_slot is null;
    continue when exists (select 1 from lab_fc_runs r where r.trip_id = t.id and r.made > v_at - interval '30 minutes');
    perform lab_fc_make(t.id, 'A', v_slot || ' ' || (v_loc::date)::text, v_at, '{"fc_live": false}');
    perform lab_fc_make(t.id, 'B', v_slot || ' ' || (v_loc::date)::text, v_at, '{"fc_live": true}');
    n := n + 2;
  end loop;
  return n;
end $f$;
revoke all on function lab_fc_shadow_tick() from public, anon, authenticated;
CREATE OR REPLACE FUNCTION public.planner_t_autoadd()
 RETURNS integer
 LANGUAGE plpgsql
 SET search_path TO 'public'
AS $function$
declare n int;
begin
  insert into planner_t_trips (trip_id, config, note)
  select t.id,
         '{"kinds": ["mrmc"], "fc_days": 3, "polish_k": 7, "split_mc": true, "budget_ms": 700, "mr_commit": "departure",
           "morning_fresh": true, "split_morning": true, "sbfix": true, "mustfix": true, "tickfix": true, "one_pass": true, "chain_nights": true, "fc_live": true, "req_budget_ms": 900}'::jsonb,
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
