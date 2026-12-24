-- STATUS 24 Dec 2026: only job 2 (yose-storm-deadman) has been scheduled. Jobs 1, 3 and 4 call the edge function
-- storm-backup-dispatch, which is NOT deployed yet (the deploy needs the owner's go-ahead): run them after it is.
-- Schedules for the on-time storm-watch backup (NOT RUN: for review). Run once, after
--   (1) migration 20261225010000_storm_backup_dispatch.sql is applied, and
--   (2) the edge function storm-backup-dispatch is deployed (--no-verify-jwt, like e2e-nightly) and answers
--       {"ok":true,...} to a call with {"dry": true}.
-- pg_cron runs in UTC. Every line is safe to run twice (it adds a job only when the name is free).
-- The 30 s timeout matters: pg_net's default is 5 s, and a function that is still working when the caller hangs up is
-- cut off (CLAUDE.md, "Database conventions").

-- 1. The storm backup. The morning task fires at 12:10 UTC and its row lands by about 12:15.
--    12:40 UTC: no good row for today -> start yose-storm-backup.yml on master (it reads the forecast itself, asks the
--               heartbeat again, and opens the alert that reaches the owner).
--    13:10 UTC: the same check again. It starts nothing when the 12:40 start went through (one start per day);
--               it is the second try when GitHub refused the first, and the first when the row went missing later.
select cron.schedule('storm-backup-dispatch-1240', '40 12 * * *',
  $c$select net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/storm-backup-dispatch', body := '{"workflow":"yose-storm-backup.yml"}'::jsonb, headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 30000);$c$)
 where not exists (select 1 from cron.job where jobname = 'storm-backup-dispatch-1240');

select cron.schedule('storm-backup-dispatch-1310', '10 13 * * *',
  $c$select net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/storm-backup-dispatch', body := '{"workflow":"yose-storm-backup.yml"}'::jsonb, headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 30000);$c$)
 where not exists (select 1 from cron.job where jobname = 'storm-backup-dispatch-1310');

-- 2. Dead-man check, independent of GitHub and of the edge function: at 13:30 UTC a warning row in app_logs
--    (level 'warning', message 'yose_storm_watch_missing') when today still has no good morning row.
--    One row per day at most; nothing out of season.
select cron.schedule('yose-storm-deadman', '30 13 * * *', $c$select public.yose_storm_deadman();$c$)
 where not exists (select 1 from cron.job where jobname = 'yose-storm-deadman');

-- 3. The TIGGE fetch job, every two hours on the odd hours at :53 (GitHub's own schedule for it, even hours at :23,
--    ran once in 10 hours on 24 Dec). The function skips the start when a run of the workflow is queued, running or
--    began in the last 100 minutes, so the two schedules never stack.
select cron.schedule('tigge-fetch-dispatch', '53 1-23/2 * * *',
  $c$select net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/storm-backup-dispatch', body := '{"workflow":"tigge-fetch.yml"}'::jsonb, headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 30000);$c$)
 where not exists (select 1 from cron.job where jobname = 'tigge-fetch-dispatch');

-- 4. Weekly self-test of the whole backup path, Sundays 13:20 UTC: the function starts the backup workflow although
--    the morning row is there. The run reads the forecast, asks the heartbeat, finds the main watch ran and ends green
--    without any alert. A row 'dispatched' with slot '<day>:selftest' in workflow_dispatch_log proves the token and
--    GitHub's answer; a broken workflow shows as a failed run on GitHub (which emails the token's owner).
select cron.schedule('storm-backup-selftest', '20 13 * * 0',
  $c$select net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/storm-backup-dispatch', body := '{"workflow":"yose-storm-backup.yml","selftest":true}'::jsonb, headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 30000);$c$)
 where not exists (select 1 from cron.job where jobname = 'storm-backup-selftest');

-- Check afterwards:
--   select jobname, schedule, active from cron.job where jobname in ('storm-backup-dispatch-1240', 'storm-backup-dispatch-1310', 'yose-storm-deadman', 'tigge-fetch-dispatch', 'storm-backup-selftest');
--   select at, workflow, slot, action, ok, http_status, reason from workflow_dispatch_log order by at desc limit 20;
--   select jobname, status, return_message, start_time from cron.job_run_details d join cron.job j using (jobid) where jobname like 'storm-backup%' order by start_time desc limit 10;
