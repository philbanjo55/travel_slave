do $t$
declare r jsonb; s text;
begin
  -- everything in this block is rolled back by the exception at its end: the test row, the cron entry, any request
  insert into replay_fetchx (kind, point_key, models, start_date, end_date, bg) values ('live', 'fc:test-67', '{}', current_date + 30, current_date + 44, true);
  if not exists (select 1 from cron.job where jobname = 'replay-fetchx') then perform cron.schedule('replay-fetchx', '0-6,8-59 * * * *', 'select public.replay_fetchx_tick();'); end if;
  r := replay_fetchx_tick();
  select status || ' / ' || coalesce(note, '') into s from replay_fetchx where point_key = 'fc:test-67';
  raise exception 'TEST RESULT tick=% row=%', r, s;
end $t$;
