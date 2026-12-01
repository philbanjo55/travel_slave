-- Slot check for the light tie-break (30 Nov 2026, Phil: "run a test that makes sure it does what we need it do").
-- Same forecast, same stop, same 15 minutes: the build with the old light rule (lead base 7060) against the tie-break
-- build (lead base 335551380) of Teton Live's next 3 days. Per stop and day: the time each rule likes best, the
-- peaks-out odds there, the day's best odds, and the smallest / largest value ratio new / old.
-- Pass: ratio 1.00 before sunrise and after sunset, 1.0 - 1.67 in daylight (0.9 + 0.1 L over L, L 0.6 - 1), and the
-- tie-break pick within a few points of the best odds unless rain / wind marks the better-odds hour down.
-- Edit the trip id, the dates and the lead bases for another trip or day.
with b as (
  select distinct on (d.replay_date, (b.lead >= 335544320)) d.replay_date as dy, (b.lead >= 335544320) tb, b.id, b.lead, b.created_at
    from replay_builds b join replay_days d on d.id = b.replay_day_id
   where d.trip_id = '7e57bed0-0000-4000-8000-000000000003' and d.replay_date between '2026-12-01' and '2026-12-03' and b.kind = 'forecast'
     and b.lead % 10 = (d.replay_date - date '2026-11-30') and b.lead - (b.lead % 10) in (7060, 335551380)
   order by d.replay_date, (b.lead >= 335544320), b.created_at desc),
s as materialized (
  select b.dy, b.tb, c.stop_id, c.t0 + c.offs[i] * interval '15 minutes' t,
         (select avg(c.v[i][m]) from generate_series(1, array_length(c.v, 2)) m) / 250.0 val,
         case when c.h is null then null else 1 - (select avg(c.h[i][m]) from generate_series(1, array_length(c.h, 2)) m) / 250.0 end peaks
    from b join replay_scores_c c on c.build_id = b.id, generate_subscripts(c.offs, 1) i),
j as (
  select o.dy, o.stop_id, o.t, o.val old_val, n.val new_val, coalesce(n.peaks, o.peaks) peaks
    from s o join s n on n.dy = o.dy and n.stop_id = o.stop_id and n.t = o.t and n.tb where not o.tb),
st as (select distinct on (lower(s.name)) s.id, s.name, ss.tier, coalesce(ss.needs_peaks, true) np from stops s join days d on d.id = s.day_id
        join solver_stop_settings ss on ss.stop_id = s.id where d.trip_id = '7e57bed0-0000-4000-8000-000000000003' and ss.tier is not null order by lower(s.name), s.id),
pick as (
  select j.dy, j.stop_id,
         (array_agg(j.t order by j.old_val desc, j.t))[1] t_old, (array_agg(j.peaks order by j.old_val desc, j.t))[1] p_old,
         (array_agg(j.t order by j.new_val desc, j.t))[1] t_new, (array_agg(j.peaks order by j.new_val desc, j.t))[1] p_new,
         max(j.peaks) p_best, min(j.new_val / nullif(j.old_val, 0)) rmin, max(j.new_val / nullif(j.old_val, 0)) rmax, count(*) slots
    from j where j.peaks is not null and j.old_val > 0.02 group by 1, 2)
select to_char(p.dy, 'Dy') as dname, st.tier, left(st.name, 24) stop,
       to_char(p.t_old at time zone 'America/Denver', 'HH12:MI AM') old_time, round(p.p_old * 100) old_odds,
       to_char(p.t_new at time zone 'America/Denver', 'HH12:MI AM') new_time, round(p.p_new * 100) new_odds,
       round(p.p_best * 100) best_odds, round(p.rmin::numeric, 2) rmin, round(p.rmax::numeric, 2) rmax
  from pick p join st on st.id = p.stop_id where st.np
 order by p.dy, case st.tier when 'GOD' then 0 when 'S' then 1 when 'A' then 2 when 'B' then 3 else 4 end, st.name
