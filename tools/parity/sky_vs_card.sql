-- Parity Q-09 / Q-10 check (SELECT only): every published T plan of the last few days on the live trips, each visit's
-- CHANCE (peaks) vs the sky t_day_sky gives for that plan (its own live build, filled from the builds before it, weighed
-- as the plan weighed it). Run 2 Dec 2026: now 50 / 50, morning 30 / 32, early 27 / 31, night 29 / 37 (2 pruned builds;
-- the misses are the robot trip's 2 Dec 18:09 UTC revival, which re-planned a passed day, and one Faroes Live 1 Dec
-- morning plan); week plans 17 / 17 in an earlier run.
with runs as materialized (
  select r.id, r.trip_id, r.plan_date, r.created_at, coalesce(r.params->>'step', r.stats->>'step') step
    from solver_runs r
   where r.trip_id in ('7e57bed0-0000-4000-8000-000000000003','7e57bed0-0000-4000-8000-000000000002','7e57bed0-0000-4000-8000-000000000004')
     and r.stats->>'planner'='T' and r.stats->>'kind'='day' and coalesce((r.stats->'days'->0->>'light_only')::boolean,false)=false
     and r.created_at > now() - interval '50 hours' and coalesce(r.params->>'step', r.stats->>'step') <> 'week'),
v as materialized (select runs.*, (x->>'stop_id')::uuid sid, (x->>'peak_at')::timestamptz pk, (x->>'peaks')::numeric peaks, replay_live_lead_base(t.config) base,
         case runs.step when 'morning' then array['morning','morningf'] when 'early' then array['early','earlyf'] when 'now' then array['now','nowf'] else array['forecast'] end kinds
        from runs join planner_t_trips t on t.trip_id=runs.trip_id join solver_plans p on p.run_id = runs.id and p.rank in (0,1), jsonb_array_elements(p.visits) x where x ? 'peaks'),
blds as materialized (select d.trip_id, d.replay_date, b.id, b.kind, b.created_at, b.lead from replay_builds b join replay_days d on d.id=b.replay_day_id
   where d.trip_id in (select distinct trip_id from runs) and d.replay_date in (select distinct plan_date from runs) and b.created_at > now() - interval '5 days'
     and b.kind in ('forecast','morning','morningf','early','earlyf','now','nowf')),
vp as materialized (select v.*, (select b.created_at from blds b where b.trip_id=v.trip_id and b.replay_date=v.plan_date and b.kind = any(v.kinds)
            and b.lead between v.base and v.base+9 and b.created_at <= v.created_at
          order by b.created_at desc, b.lead, b.id limit 1) bat from v),
res as (select vp.step, round(100*vp.peaks) cp, vp.bat,
   (select round(100 * case when vp.step in ('week','night') and array_length(c.h,2) <> 51 then (select avg(1 - c.h[i][1 + (k*array_length(c.h,2))/51]/250.0) from generate_series(0,50) k) else (select avg(1 - c.h[i][j]/250.0) from generate_series(1,array_length(c.h,2)) j) end)
      from blds b join replay_scores_c c on c.build_id=b.id and c.stop_id=vp.sid and c.h is not null
      cross join lateral generate_subscripts(c.offs,1) i
     where b.trip_id=vp.trip_id and b.replay_date=vp.plan_date
       and b.lead between vp.base and vp.base+9 and b.created_at <= vp.bat and c.t0 + c.offs[i]*interval '15 minutes' = vp.pk
     order by b.created_at desc, b.lead, b.id limit 1) sky
  from vp)
select step, count(*) n, count(*) filter (where bat is null) nobuild, count(*) filter (where sky is null and bat is not null) noslot, count(*) filter (where sky=cp) ok,
  count(*) filter (where sky<>cp) bad, max(abs(sky-cp)) maxd from res group by 1
