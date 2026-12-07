-- 7 Dec 2026: the bench's size pause in replay_run_tick moved from 2048 MiB to 2560 MiB (database 2,159 MB on 7 Dec;
-- Pro plan, 8 GB disk; db_size_check still logs the size daily). Applied by replacing the one constant in the live
-- definition:
do $$ declare d text; begin
  d := pg_get_functiondef('public.replay_run_tick'::regproc);
  d := replace(d, '> 2048::bigint * 1024 * 1024', '> 2560::bigint * 1024 * 1024');
  execute d;
end $$;
