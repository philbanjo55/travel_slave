with v as (
  select x.config->>'name' n, x.start_date wk, st.name place, (e->>'truth')::numeric truth, d.night
    from replay_runs x join replay_run_days d on d.run_id = x.id and d.kind = 'mrmc'
    cross join jsonb_array_elements(d.visits) e join stops st on st.id = (e->>'stop_id')::uuid
   where x.config->>'name' = any(string_to_array(:'names', ',')) and x.status = 'done'),
p as (select n, wk, place, max(truth) best, count(*) visits from v group by 1,2,3),
w as (select config->>'name' n, count(*) weeks from replay_runs where config->>'name' = any(string_to_array(:'names', ',')) and status='done' group by 1)
select w.n, w.weeks,
  count(*) filter (where place like 'T.A. Moulton%') barns_wk, count(*) filter (where place like 'T.A. Moulton%' and best >= 0.6) barns_good,
  count(*) filter (where place = 'Jenny Lake') jenny_wk, count(*) filter (where place = 'Jenny Lake' and best >= 0.6) jenny_good,
  count(*) filter (where place = 'Taggart & Bradley Lakes') tag_wk, count(*) filter (where place like 'Swan Lake%') swan_wk,
  count(*) filter (where place like 'Emily%') emily_wk, count(*) filter (where place like 'Teton Park Road%') tpr_wk
 from w left join p on p.n = w.n group by 1,2 order by 1
