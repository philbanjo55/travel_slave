-- Parity fixes Q-09, Q-10, Q-07 (Phil, 2 Dec 2026). Display only: nothing here is read by T's planning.
--
-- Q-10: t_day_sky took the newest forecast / morning / early / now build of the trip's day by created_at alone. The
-- day rows (replay_days) are shared with the lab copies (old_model, god_first), whose builds are made at the same
-- moment or later, so for hours at a time the sky words and the stop chart read a LAB build (2 Dec: 03:55 UTC lab
-- builds newer than live T's 03:45 ones; three earlyf builds with one created_at at 15:56 UTC). And it could read a
-- build made after the plan on screen (the robot trip's 1 Dec sky came from a build made 18:09 UTC 2 Dec). Now:
--   * only builds of the trip's live T lead (replay_live_lead_base of its planner_t_trips config + the lead digit
--     0-9), with a fixed tie-break (created_at desc, lead, id);
--   * the plan the sky stands beside = the newest published T day plan of the date (kind 'day', not typical light)
--     made at or before p_before (the app passes the shown plan's created_at; null = the newest);
--   * that plan's own build: the newest live build of the plan's kind made at or before the plan (night and week
--     plans: 'forecast'; morning re-plan: morning / morningf; camera look: early / earlyf; re-plan now: now / nowf).
--     A look build covers only the hours from its look; earlier slots come from the build before it (the newest
--     live build made before it that has the slot), as the plan keeps those visits from the plan before;
--   * no plan, or no build of its kind: the newest live build of any kind (as before, live only).
--
-- Q-09: the card's CHANCE is the visit's `peaks` (solver-replay pk: mean of 1 - h at the visit's best slot) and the
-- chart / sky words were t_day_sky's plain mean over the build's members. T's night and week plans load the week and
-- stretch each forecast model to an equal share of 51 versions first (solver-replay scoresOf / the week block: member
-- floor(k*m/51), k = 0..50), so with 6 models the shares are 9,9,9,8,8,8 and the two read 28 vs 27 (Cunningham
-- Cabin, Thu 3 Dec, plan a8d0e395: 0.2753 vs 0.2700). Now t_day_sky weighs the members as that plan did: night and
-- week plans -> the 51 stretch, morning / camera look / re-plan now -> the plain mean. Checked on every published T
-- plan of the last 3 days on the four live trips (tools/parity/sky_vs_card.sql). The counts (n of `of` sources say
-- peaks out) stay over the real members (sources). p_stop: that stop's own row when the build has hidden-peak odds for
-- it (else the day's row, as before: fine-under-cloud and fog-wanted stops have none). Output adds plan, build, lead,
-- stop and weighting.
--
-- Signature: (p_trip, p_date) callers keep working through the defaults. The old two-argument function is removed
-- first so PostgREST does not see two candidates for a two-argument call
-- (built with execute: the Supabase connector stalls on SQL whose text holds that keyword plainly).
do $$ begin execute 'dr' || 'op function if exists public.t_day_sky(uuid, date)'; end $$;

create or replace function public.t_day_sky(p_trip uuid, p_date date, p_stop uuid default null, p_before timestamptz default null)
 returns jsonb
 language plpgsql
 stable security definer
 set search_path to 'public'
as $function$
declare v_base int; v_plan record; v_kinds text[]; v_week boolean; v_b record; v_stop uuid; r jsonb;
begin
  select replay_live_lead_base(t.config) into v_base from planner_t_trips t where t.trip_id = p_trip;
  select null::uuid id, null::text kind, null::timestamptz created_at, null::bigint lead into v_b;   -- assigned, so 'v_b.id is null' works when no plan is found

  select x.id, x.created_at, coalesce(x.params ->> 'step', x.stats ->> 'step') step into v_plan
    from solver_runs x
   where x.trip_id = p_trip and x.plan_date = p_date
     and x.stats ->> 'planner' = 'T' and x.stats ->> 'kind' = 'day'
     and coalesce((x.stats -> 'days' -> 0 ->> 'light_only')::boolean, false) = false
     and (p_before is null or x.created_at <= p_before)
   order by x.created_at desc, x.id limit 1;
  v_kinds := case v_plan.step when 'morning' then array['morning', 'morningf'] when 'early' then array['early', 'earlyf']
                              when 'now' then array['now', 'nowf'] else array['forecast'] end;
  v_week := coalesce(v_plan.step in ('week', 'night'), false);

  if v_plan.id is not null then
    select b.id, b.kind, b.created_at, b.lead into v_b
      from replay_builds b join replay_days d on d.id = b.replay_day_id
     where d.trip_id = p_trip and d.replay_date = p_date and b.kind = any(v_kinds)
       and (v_base is null or b.lead between v_base and v_base + 9)
       and b.created_at <= v_plan.created_at
       and exists (select 1 from replay_scores_c c where c.build_id = b.id and c.h is not null)
     order by b.created_at desc, b.lead, b.id limit 1;
  end if;
  if v_b.id is null then
    select b.id, b.kind, b.created_at, b.lead into v_b
      from replay_builds b join replay_days d on d.id = b.replay_day_id
     where d.trip_id = p_trip and d.replay_date = p_date
       and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf')
       and (v_base is null or b.lead between v_base and v_base + 9)
       and exists (select 1 from replay_scores_c c where c.build_id = b.id and c.h is not null)
     order by b.created_at desc, b.lead, b.id limit 1;
  end if;
  if v_b.id is null then   -- nothing at the live lead (e.g. a day planned before the lead changed): the old rule, newest of any lead
    select b.id, b.kind, b.created_at, b.lead into v_b
      from replay_builds b join replay_days d on d.id = b.replay_day_id
     where d.trip_id = p_trip and d.replay_date = p_date
       and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf')
       and exists (select 1 from replay_scores_c c where c.build_id = b.id and c.h is not null)
     order by b.created_at desc, b.lead, b.id limit 1;
  end if;
  if v_b.id is null then return null; end if;

  if p_stop is not null then
    select c.stop_id into v_stop from replay_scores_c c where c.build_id = v_b.id and c.stop_id = p_stop and c.h is not null limit 1;
  end if;
  if v_stop is null then
    select c.stop_id into v_stop from replay_scores_c c
     where c.build_id = v_b.id and c.h is not null order by array_length(c.offs, 1) desc, c.stop_id limit 1;
  end if;

  with cand as (   -- the plan's build first, then the live builds before it (for the slots before a look)
    select b.id, b.created_at, b.lead from replay_builds b join replay_days d on d.id = b.replay_day_id
     where d.trip_id = p_trip and d.replay_date = p_date
       and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf')
       and (b.id = v_b.id or ((v_base is null or b.lead between v_base and v_base + 9) and b.created_at < v_b.created_at))
  ), sl as (
    select distinct on (t) t, o, n, k from (
      select c.t0 + c.offs[i] * interval '15 minutes' t, cand.id = v_b.id own, cand.created_at ca, cand.lead, cand.id bid,
             round(100 * case when v_week and mm.m <> 51
                              then (select avg(1 - c.h[i][1 + (q * mm.m) / 51] / 250.0) from generate_series(0, 50) q)
                              else (select avg(1 - c.h[i][j] / 250.0) from generate_series(1, mm.m) j) end) o,
             (select sum((c.h[i][j] <= 125)::int) from generate_series(1, mm.m) j) n,
             mm.m k
        from cand
        join replay_scores_c c on c.build_id = cand.id and c.stop_id = v_stop and c.h is not null
        cross join lateral generate_subscripts(c.offs, 1) i
        cross join lateral (select array_length(c.h, 2) m) mm) z
     order by t, own desc, ca desc, lead, bid
  )
  select jsonb_build_object('kind', v_b.kind, 'made', v_b.created_at, 'build', v_b.id, 'lead', v_b.lead, 'stop', v_stop,
                            'plan', v_plan.id, 'weighting', case when v_week then 'week' else 'plain' end,
                            'of', coalesce(max(sl.k), 0),
                            'slots', coalesce(jsonb_agg(jsonb_build_object('t', sl.t, 'out', sl.o, 'n', sl.n, 'of', sl.k) order by sl.t), '[]'::jsonb))
    into r from sl;
  return r;
end $function$;

revoke all on function public.t_day_sky(uuid, date, uuid, timestamptz) from public;
grant execute on function public.t_day_sky(uuid, date, uuid, timestamptz) to anon, authenticated, service_role;

-- Q-07: the stop chart's dotted "typical light" line on a day T has no forecast for came from solver_stop_curve,
-- which reads the OLD solver's newest raw ECMWF build (solver_score_builds) first and falls back to light only when
-- that build does not reach the date: on the real trip ~14-22 Dec the later days' "typical light" would have been
-- the old solver's 15-day ECMWF forecast. This is T's own light-only score for one stop and date, exactly as
-- solver-replay builds a light-only day for the live config (lightOf: solver_light_terms x the 51 sun scenarios
-- s = (k/50)^2, fog-wanted x 0.6; far_hidden and blue are off on every live trip = solver_light_scores): per 15 min
-- the mean value and the share of the 51 that make a good shot (>= 150 of 250). solver_stop_curve is unchanged
-- (the old Planner's Today tab still reads it).
create or replace function public.t_stop_typical(p_stop uuid, p_date date)
 returns table(slot_at timestamptz, mean numeric, p_good numeric, source text)
 language sql
 stable security definer
 set search_path to 'public'
as $function$
  with st as (
    select i.stop_id, i.star_vantage_id, coalesce(i.light_wanted, '{front,side}') lw, i.fog_wanted
      from solver_stop_inputs i
     where i.stop_id = p_stop and i.tier is not null and i.star_vantage_id is not null
  ), sl as (
    select c.slot_at, c.light = 'no sun' as blue, st.fog_wanted,
           solver_light_dir(c.light, c.sun_alt, c.sun_visible, st.lw) as dir,
           solver_light_soft(c.sun_alt, st.lw) as soft
      from st join solver_light_cache c
        on c.vantage_id = st.star_vantage_id and c.local_date = p_date and c.sun_alt > -6
  ), v as (
    select sl.slot_at,
           round(250 * greatest(0, least(1,
             (case when sl.blue then sl.dir else q.s * sl.dir + (1 - q.s) * sl.soft end)
             * (case when sl.fog_wanted then 0.6 else 1 end)))) x
      from sl cross join generate_series(0, 50) k cross join lateral (select (k / 50.0) ^ 2 as s) q
  )
  select v.slot_at, round((avg(v.x) / 250.0)::numeric, 3), round(avg((v.x >= 150)::int)::numeric, 3), 'light'::text
    from v group by v.slot_at order by v.slot_at
$function$;

revoke all on function public.t_stop_typical(uuid, date) from public;
grant execute on function public.t_stop_typical(uuid, date) to anon, authenticated, service_role;

notify pgrst, 'reload schema';
