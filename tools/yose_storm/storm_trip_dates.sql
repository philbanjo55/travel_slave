-- Move Phil's real Yosemite trip onto a storm (Y67). Rehearsed and rolled back 25 Dec 2026: 5 days and 7 days, 1.3 s, all 26 stops kept.
-- As written it only REHEARSES: it does everything, reports, and undoes it. Set go := true to do it, only when Phil has booked.
--   start_new = the travel day (the fly day in the storm email); x = days to add to the trip's own 5 (0 = none), put in before the flight day.
-- Then, by hand: (1) set the real flight times on 'FAT - Arrive + Rental' (day 1) and 'FAT - Depart' (last day); (2) the hotel's confirmation;
-- (3) Re-plan once in the app: from tomorrow on T plans each day at 8:45 PM Pacific and after sunrise from the valley cameras.
-- Not while the Teton trip is running (28 Dec - 4 Jan). To go back: run it again with the March date and take the added empty days off.
do $x$
declare t uuid := '9aafecb8-0444-4b9e-89f6-13070c54f350'; go boolean := false; start_new date := '2027-01-06'; x int := 2; k int; r jsonb := '{}'; j jsonb; v_last uuid; i int; n0 int; n1 int; n int;
begin
  select start_new - start_date into k from trips where id = t;
  perform set_config('lock_timeout','2s',true); perform set_config('statement_timeout','25s',true);
  select count(*) into n0 from stops where trip_id=t and day_id is not null;
  update days set date = date + k where trip_id = t;
  select id into v_last from days where trip_id=t order by date desc limit 1;
  -- the flight day moves out by x days, x empty days go in before it
  update days set date = date + x, day_number = day_number + x where id = v_last;
  for i in 1..x loop
    select to_jsonb(d) into j from days d where d.trip_id=t and d.id<>v_last order by date desc limit 1;
    j := j || jsonb_build_object('id',gen_random_uuid(),'date',(j->>'date')::date + 1,'day_number',(j->>'day_number')::int + 1);
    insert into days select (jsonb_populate_record(null::days, j)).*;
  end loop;
  update accommodations set check_in = check_in + k, check_out = check_out + k + x where trip_id = t;
  update trips set start_date = start_date + k, end_date = end_date + k + x where id = t;
  update planner_t_trips set config = jsonb_set(planner_t_shift_config(config, k), '{fixed_days}', jsonb_build_array(start_new, (select max(date) from days where trip_id = t))) where trip_id = t;
  update replay_runs rr set start_date = start_date + k, nights = (select count(*) from days where trip_id = t), trip_dates = array(select date from days where trip_id=t order by date), config = jsonb_set(planner_t_shift_config(rr.config, k), '{fixed_days}', jsonb_build_array(start_new, (select max(date) from days where trip_id = t))) where trip_id = t and config->>'name'='trip_T' and status='running' and night=0; get diagnostics n = row_count;
  select count(*) into n1 from stops where trip_id=t and day_id is not null;
  r := jsonb_build_object('run_rows',n,'stops',jsonb_build_array(n0,n1),'days',(select jsonb_agg(jsonb_build_array(day_number,date,(select count(*) from stops s where s.day_id=d.id)) order by date) from days d where trip_id=t),
    'run',(select jsonb_build_object('nights',nights,'dates',trip_dates) from replay_runs where trip_id=t and config->>'name'='trip_T' and status='running'),'flight_day',(select d.date from stops s join days d on d.id=s.day_id where s.trip_id=t and s.name like 'FAT%Depart%'),
    'warn',(select jsonb_agg(left(q.item||': '||q.detail,160)) from trip_readiness(t) q where q.status in ('todo','warn')),'parity',(select count(*) from planner_t_parity()));
  if not go then raise exception 'REHEARSAL (nothing changed) %', r; end if;
end $x$;
