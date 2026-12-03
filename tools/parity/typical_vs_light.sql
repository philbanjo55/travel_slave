-- Parity Q-07 check (SELECT only): t_stop_typical's body for one stop and date vs solver_light_scores (T's light-only
-- scores). 2 Dec 2026, Oxbow Bend (Teton Live) 4 Dec: 41 of 41 slots identical (mean and good share).
with mine as (
  with st as (
    select i.stop_id, i.star_vantage_id, coalesce(i.light_wanted, '{front,side}') lw, i.fog_wanted
      from solver_stop_inputs i
     where i.stop_id = '1c0132d0-151f-4728-8475-0a0a46874324' and i.tier is not null and i.star_vantage_id is not null
  ), sl as (
    select c.slot_at, c.light = 'no sun' as blue, st.fog_wanted,
           solver_light_dir(c.light, c.sun_alt, c.sun_visible, st.lw) as dir,
           solver_light_soft(c.sun_alt, st.lw) as soft
      from st join solver_light_cache c
        on c.vantage_id = st.star_vantage_id and c.local_date = '2026-12-04' and c.sun_alt > -6
  ), v as (
    select sl.slot_at,
           round(250 * greatest(0, least(1,
             (case when sl.blue then sl.dir else q.s * sl.dir + (1 - q.s) * sl.soft end)
             * (case when sl.fog_wanted then 0.6 else 1 end)))) x
      from sl cross join generate_series(0, 50) k cross join lateral (select (k / 50.0) ^ 2 as s) q
  )
  select v.slot_at, round((avg(v.x) / 250.0)::numeric, 3) mean, round(avg((v.x >= 150)::int)::numeric, 3) p_good
    from v group by v.slot_at
), theirs as (
  select l.slot_at, round((select avg(x) from unnest(l.v) x) / 250.0, 3) mean, round((select avg((x >= 150)::int) from unnest(l.v) x), 3) p_good, array_length(l.v,1) n
    from solver_light_scores('7e57bed0-0000-4000-8000-000000000003', array['2026-12-04'::date]) l
   where l.stop_id = '1c0132d0-151f-4728-8475-0a0a46874324'
)
select count(*) both_, count(*) filter (where m.mean = t.mean and m.p_good = t.p_good) same, min(t.n) n,
       (select count(*) from mine) mine_n, (select count(*) from theirs) theirs_n,
       max(abs(m.mean - t.mean)) dmean, max(abs(m.p_good - t.p_good)) dgood
  from mine m join theirs t using (slot_at)
