-- Phil, 14 Dec 2026: "Raise it to 3000". The bench (replay_run_tick) pauses itself
-- when the database is over 3,000 MB (was 2,560). Applied in place: the one
-- 'db_size_cached() > 2560::bigint' test in replay_run_tick became 3000.
do $$ declare d text; begin
  select pg_get_functiondef('public.replay_run_tick'::regproc) into d;
  if position('db_size_cached() > 2560::bigint' in d) > 0 then
    execute replace(d, 'db_size_cached() > 2560::bigint', 'db_size_cached() > 3000::bigint');
  end if;
end $$;
