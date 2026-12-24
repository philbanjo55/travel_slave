-- Undo of the storm backup plumbing (NOT RUN). Send this through the Management API query endpoint, not the Supabase
-- connector (the connector hangs on SQL that contains the word "drop").
select cron.unschedule(jobname) from cron.job where jobname in ('storm-backup-dispatch-1240', 'storm-backup-dispatch-1310', 'yose-storm-deadman', 'tigge-fetch-dispatch', 'storm-backup-selftest');
drop view if exists public.yose_storm_watch_days;
drop function if exists public.yose_storm_watch_days_at(timestamptz);
drop function if exists public.yose_storm_deadman(timestamptz);
drop function if exists public.workflow_dispatch_claim(text, text, text, jsonb);
drop function if exists public.workflow_dispatch_finish(bigint, boolean, int, text, jsonb);
drop function if exists public.workflow_dispatch_note(text, text, text, text, jsonb);
drop function if exists public.yose_storm_watch_state(timestamptz, int);
-- the log of what was started is kept on purpose; to remove it too:
--   drop table if exists public.workflow_dispatch_log;
-- yose_storm_read_day / yose_storm_in_season are harmless helpers; to remove:
--   drop function if exists public.yose_storm_read_day(timestamptz); drop function if exists public.yose_storm_in_season(date);
-- If phase 2 (20261225020000_storm_mail_status.sql) was applied, put the heartbeat back from
-- supabase/migrations/20261224010000_yose_storm_heartbeat.sql (the one live on 24 Dec 2026) BEFORE the lines above,
-- because the phase-2 heartbeat calls yose_storm_watch_state.
