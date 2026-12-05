-- Bench grading counts a place by its starred shot, not its stop name (5 Dec 2026, Faroes tie-break check:
-- the four Bøur stops are two starred shots, so a repeat visit under another name counted as another GOD).
-- Same place = same starred shot (else the stop name); tier = the highest tier among its stops.
create or replace function public.bench_weeks_scored(p_name text, p_kind text default 'mrmc')
 returns table(wk date, god integer, s integer, a integer, b integer, c integer, good integer, places integer, all_gods boolean)
 language sql stable set search_path to 'public'
as $function$
  with v as (
    select x.start_date wk, coalesce(ss.star_vantage_id::text, lower(trim(st.name))) place,
           case ss.tier when 'GOD' then 5 when 'S' then 4 when 'A' then 3 when 'B' then 2 when 'C' then 1 else 0 end tr,
           (e ->> 'truth')::numeric truth
      from replay_runs x join replay_run_days d on d.run_id = x.id and d.kind = p_kind
      cross join jsonb_array_elements(d.visits) e
      join stops st on st.id = (e ->> 'stop_id')::uuid
      join solver_stop_settings ss on ss.stop_id = st.id
     where x.config ->> 'name' = p_name and x.status = 'done' and ss.tier is not null),
  p as (select wk, place, max(tr) tr, max(truth) best from v group by 1, 2),
  ng as (select count(distinct coalesce(ss.star_vantage_id::text, lower(trim(s.name)))) n
           from stops s join days d on d.id = s.day_id join solver_stop_settings ss on ss.stop_id = s.id
          where d.trip_id = (select trip_id from replay_runs where config ->> 'name' = p_name limit 1) and ss.tier = 'GOD')
  select r.start_date,
         (count(*) filter (where p.tr = 5 and p.best >= 0.6))::int, (count(*) filter (where p.tr = 4 and p.best >= 0.6))::int,
         (count(*) filter (where p.tr = 3 and p.best >= 0.6))::int, (count(*) filter (where p.tr = 2 and p.best >= 0.6))::int,
         (count(*) filter (where p.tr = 1 and p.best >= 0.6))::int, (count(*) filter (where p.best >= 0.6))::int, count(p.place)::int,
         count(*) filter (where p.tr = 5 and p.best >= 0.6) = (select n from ng)
    from replay_runs r left join p on p.wk = r.start_date
   where r.config ->> 'name' = p_name and r.status = 'done' group by r.start_date
$function$;
