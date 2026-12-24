-- On-time backup and dead-man check for the Yosemite storm watch (audit of 24 Dec 2026). NOT APPLIED: for review.
--
-- Why: the morning watch is a scheduled Claude task (12:07 UTC). Its only backup was a GitHub Actions workflow on a
-- GitHub schedule, and GitHub starts this repository's scheduled workflows a median 8 hours late (65 runs, 20 Oct -
-- 24 Dec 2026; none within an hour). A manual start (workflow_dispatch) begins within seconds. So the database starts
-- the backup workflow itself, on time, the way e2e-nightly already does: pg_cron -> edge function
-- storm-backup-dispatch -> GitHub workflow_dispatch.
--
-- This file holds no secret and no schedule. It adds:
--   yose_storm_read_day(at)        the watcher's own day (UTC minus 8 hours, all year: watch.py line 161)
--   yose_storm_in_season(day)      1 Nov .. 15 Apr (rule.json "season")
--   yose_storm_watch_state(at)     did the morning watch leave a good row for that day, and is it due yet
--   yose_storm_deadman(at)         writes ONE warning row to app_logs when the morning row is missing (no GitHub involved)
--   workflow_dispatch_log          what the edge function did, one row per call that got as far as a decision
--   workflow_dispatch_claim / _finish / _note   the function's writes (one successful start per workflow and slot)
--   yose_storm_watch_days          monitoring view: one row per day of the season
-- The schedules are in sql/storm_backup_cron.sql (run after the edge function is deployed).
-- Undo: sql/storm_backup_undo.sql.

-- ---------------------------------------------------------------------------------------------------------------
-- 1. Which day is "today" for the watch, and is it in season
-- The watcher reads the day as UTC minus 8 hours the whole year (no daylight saving): at 12:07 UTC that is the UTC
-- date. The heartbeat function uses America/Los_Angeles; the two differ only between 07:00 and 08:00 UTC from
-- mid-March, when nothing is scheduled.
create or replace function public.yose_storm_read_day(p_at timestamptz default now())
returns date language sql stable set search_path = public as $$
  select ((p_at at time zone 'UTC') - interval '8 hours')::date
$$;

create or replace function public.yose_storm_in_season(p_day date)
returns boolean language sql immutable set search_path = public as $$
  select (extract(month from p_day)::int * 100 + extract(day from p_day)::int) >= 1101
      or (extract(month from p_day)::int * 100 + extract(day from p_day)::int) <= 415
$$;

-- ---------------------------------------------------------------------------------------------------------------
-- 2. The state of the morning watch at a given moment
-- A "good row" = a row the watcher wrote with --log for that read day whose verdict is not ERROR
-- (message 'yose_storm_watch3: <verdict>'; the afternoon read writes 'yose_storm_watch3_pm: ...' and does not count).
-- due = the morning run (12:07 UTC, row by about 12:15) should have finished: from 12:30 UTC of the read day.
-- Before that a missing row is normal and nothing may act on it.
create or replace function public.yose_storm_watch_state(p_at timestamptz default now(), p_due_minutes int default 750)
returns jsonb language sql stable security definer set search_path = public as $$
  with d as (select public.yose_storm_read_day(p_at) as day),
  r as (
    select a.created_at, a.data->>'verdict' as verdict, a.data->>'status' as status
    from public.app_logs a, d
    where a.message like 'yose_storm_watch3:%'
      and a.data->>'read' = d.day::text
      and a.created_at >= (d.day::timestamp at time zone 'UTC')
      and a.created_at <= p_at)
  select jsonb_build_object(
    'read_day', d.day,
    'at', to_char(p_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"'),
    'in_season', public.yose_storm_in_season(d.day),
    'due', p_at >= ((d.day::timestamp + make_interval(mins => p_due_minutes)) at time zone 'UTC'),
    'rows', (select count(*) from r),
    'good_rows', (select count(*) from r where verdict is distinct from 'ERROR'),
    'error_rows', (select count(*) from r where verdict = 'ERROR'),
    'first_at', (select to_char(min(created_at) at time zone 'UTC', 'YYYY-MM-DD HH24:MI:SS') from r),
    'last_verdict', (select verdict from r order by created_at desc limit 1),
    'last_good_verdict', (select verdict from r where verdict is distinct from 'ERROR' order by created_at desc limit 1))
  from d
$$;
revoke all on function public.yose_storm_watch_state(timestamptz, int) from public, anon, authenticated;

-- ---------------------------------------------------------------------------------------------------------------
-- 3. Dead-man check: one warning row when the morning row is missing. Independent of GitHub and of the edge function.
-- Safe to call any number of times: one warning per read day. Out of season, or before the run is due, it does nothing.
create or replace function public.yose_storm_deadman(p_at timestamptz default now())
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  s jsonb := public.yose_storm_watch_state(p_at);
  v_day text := s->>'read_day';
  v_id uuid;
begin
  if not (s->>'in_season')::boolean then return jsonb_build_object('action', 'out_of_season', 'read_day', v_day); end if;
  if not (s->>'due')::boolean then return jsonb_build_object('action', 'not_due', 'read_day', v_day); end if;
  if (s->>'good_rows')::int > 0 then return jsonb_build_object('action', 'row_present', 'read_day', v_day, 'verdict', s->>'last_good_verdict'); end if;
  if exists (select 1 from public.app_logs where message = 'yose_storm_watch_missing' and data->>'read_day' = v_day
             and created_at > p_at - interval '36 hours') then
    return jsonb_build_object('action', 'already_flagged', 'read_day', v_day);
  end if;
  insert into public.app_logs (level, message, data)
  values ('warning', 'yose_storm_watch_missing',
          s || jsonb_build_object('what', case when (s->>'error_rows')::int > 0
                                               then 'the morning storm watch logged only ERROR rows for this day'
                                               else 'the morning storm watch logged no row for this day' end,
                                  'meaning', 'this day has NOT been checked for storms by the main watch: run it by hand'))
  returning id into v_id;
  return jsonb_build_object('action', 'flagged', 'read_day', v_day, 'id', v_id);
end $$;
revoke all on function public.yose_storm_deadman(timestamptz) from public, anon, authenticated;

-- ---------------------------------------------------------------------------------------------------------------
-- 4. The dispatcher's log
-- action: claiming (a start is being sent) -> dispatched (GitHub accepted it) or failed (GitHub refused, or the call
-- died); row_present / skipped / too_early = a call that decided to do nothing. One row per (workflow, slot) may be
-- claiming or dispatched: that is what stops a double start. A failed row frees the slot for the next call.
-- slot: the storm backup = the read day ('2026-12-25'); any other workflow = the start of its time window.
create table if not exists public.workflow_dispatch_log (
  id bigint generated always as identity primary key,
  at timestamptz not null default now(),
  workflow text not null,
  slot text not null,
  action text not null check (action in ('claiming', 'dispatched', 'failed', 'row_present', 'skipped', 'too_early')),
  ok boolean,
  http_status int,
  reason text,
  detail jsonb,
  finished_at timestamptz
);
create unique index if not exists workflow_dispatch_log_one_start
  on public.workflow_dispatch_log (workflow, slot) where action in ('claiming', 'dispatched');
create index if not exists workflow_dispatch_log_at on public.workflow_dispatch_log (at desc);
alter table public.workflow_dispatch_log enable row level security;      -- no policy: backend only

-- Take the slot. Returns {claimed: true, id} or {claimed: false, existing: {...}}.
-- A claim that never finished (the function died between the claim and GitHub's answer) is closed as failed after
-- 3 minutes, loudly, so it cannot block the next call for the rest of the day.
create or replace function public.workflow_dispatch_claim(p_workflow text, p_slot text, p_reason text default null, p_detail jsonb default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare v_id bigint; v_old record;
begin
  for v_old in
    update public.workflow_dispatch_log
       set action = 'failed', ok = false, finished_at = now(),
           reason = 'the claim never finished: the function died before GitHub answered'
     where workflow = p_workflow and slot = p_slot and action = 'claiming' and at < now() - interval '3 minutes'
    returning id
  loop
    insert into public.app_logs (level, message, data)
    values ('error', 'workflow_dispatch_failed: ' || p_workflow, jsonb_build_object('slot', p_slot, 'log_id', v_old.id, 'reason', 'the claim never finished'));
  end loop;
  insert into public.workflow_dispatch_log (workflow, slot, action, reason, detail)
  values (p_workflow, p_slot, 'claiming', p_reason, p_detail)
  on conflict (workflow, slot) where action in ('claiming', 'dispatched') do nothing
  returning id into v_id;
  if v_id is null then
    return jsonb_build_object('claimed', false, 'existing',
      (select jsonb_build_object('id', l.id, 'action', l.action, 'at', l.at) from public.workflow_dispatch_log l
        where l.workflow = p_workflow and l.slot = p_slot and l.action in ('claiming', 'dispatched') limit 1));
  end if;
  return jsonb_build_object('claimed', true, 'id', v_id);
end $$;

-- Close a claim with GitHub's answer. A failure also goes to app_logs at level 'error' (what the other checks read).
create or replace function public.workflow_dispatch_finish(p_id bigint, p_ok boolean, p_http_status int, p_reason text default null, p_detail jsonb default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare v record;
begin
  update public.workflow_dispatch_log
     set action = case when p_ok then 'dispatched' else 'failed' end, ok = p_ok, http_status = p_http_status,
         reason = coalesce(p_reason, reason), detail = coalesce(detail, '{}'::jsonb) || coalesce(p_detail, '{}'::jsonb), finished_at = now()
   where id = p_id and action = 'claiming'
  returning * into v;
  if v.id is null then return jsonb_build_object('updated', false); end if;
  if not p_ok then
    insert into public.app_logs (level, message, data)
    values ('error', 'workflow_dispatch_failed: ' || v.workflow,
            jsonb_build_object('slot', v.slot, 'log_id', v.id, 'http_status', p_http_status, 'reason', p_reason, 'detail', p_detail));
  end if;
  return jsonb_build_object('updated', true, 'action', v.action);
end $$;

-- A call that decided to do nothing (kept so the monitoring view can show that the check ran).
create or replace function public.workflow_dispatch_note(p_workflow text, p_slot text, p_action text, p_reason text default null, p_detail jsonb default null)
returns bigint language sql security definer set search_path = public as $$
  insert into public.workflow_dispatch_log (workflow, slot, action, ok, reason, detail, finished_at)
  values (p_workflow, p_slot, p_action, true, p_reason, p_detail, now()) returning id
$$;
revoke all on function public.workflow_dispatch_claim(text, text, text, jsonb) from public, anon, authenticated;
revoke all on function public.workflow_dispatch_finish(bigint, boolean, int, text, jsonb) from public, anon, authenticated;
revoke all on function public.workflow_dispatch_note(text, text, text, text, jsonb) from public, anon, authenticated;
grant execute on function public.yose_storm_watch_state(timestamptz, int) to service_role;
grant execute on function public.workflow_dispatch_claim(text, text, text, jsonb) to service_role;
grant execute on function public.workflow_dispatch_finish(bigint, boolean, int, text, jsonb) to service_role;
grant execute on function public.workflow_dispatch_note(text, text, text, text, jsonb) to service_role;

-- ---------------------------------------------------------------------------------------------------------------
-- 5. Monitoring: one row per day of the season, newest first.
--   select * from yose_storm_watch_days;                       every day since the watch went live
--   select * from yose_storm_watch_days where problem is not null;
--   select * from yose_storm_watch_days_at('2027-01-15 21:00+00');     the same table as it stood at a past moment
-- run_seconds_at_most: the row's time minus the minute the run started (the watcher stores the start to the minute),
-- so the real run time is this or up to 60 s less.
-- afternoon: the afternoon task writes a row ONLY on a call day (morning FLY TOMORROW / POSSIBLE / UNDER THE BAR); on
-- other days it leaves nothing in the database, so afternoon_row = false there says nothing about whether it ran.
create or replace function public.yose_storm_watch_days_at(p_at timestamptz default now())
returns table (day date, morning_rows int, morning_ok boolean, first_verdict text, last_verdict text, last_status text,
               first_logged_utc text, first_logged_eastern text, minutes_after_1207_utc int, run_seconds_at_most int,
               afternoon_expected boolean, afternoon_row boolean, afternoon_level text, deadman_flagged boolean,
               backup_checks int, backup_started timestamptz, backup_start_failed timestamptz, problem text)
language sql stable set search_path = public as $fn$
with days as (
  select g::date as day
  from generate_series(date '2026-12-23', public.yose_storm_read_day(p_at), interval '1 day') g
  where public.yose_storm_in_season(g::date)),
m as (
  select case when a.data->>'read' ~ '^\d{4}-\d{2}-\d{2}$' then (a.data->>'read')::date end as day,
         a.created_at, a.data->>'verdict' as verdict, a.data->>'status' as status, a.data->>'generated_at' as generated_at
  from public.app_logs a
  where a.message like 'yose_storm_watch3:%' and a.created_at <= p_at),
ms as (
  select day, count(*) as morning_rows,
         count(*) filter (where verdict is distinct from 'ERROR') as good_rows,
         min(created_at) as first_logged,
         (array_agg(verdict order by created_at))[1] as first_verdict,
         (array_agg(verdict order by created_at desc))[1] as last_verdict,
         (array_agg(status order by created_at desc))[1] as last_status,
         (array_agg(verdict order by created_at desc) filter (where verdict is distinct from 'ERROR'))[1] as last_good_verdict,
         (array_agg(extract(epoch from created_at - (replace(generated_at, ' UTC', '')::timestamp at time zone 'UTC'))::int order by created_at)
            filter (where generated_at ~ '^\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC$'))[1] as run_seconds_at_most
  from m where day is not null and created_at >= (day::timestamp at time zone 'UTC') group by day),
pm as (
  select case when a.data->>'read' ~ '^\d{4}-\d{2}-\d{2}$' then (a.data->>'read')::date end as day,
         count(*) as afternoon_rows, max(a.created_at) as afternoon_logged,
         (array_agg(a.data->>'forecast_level_on_this_run' order by a.created_at desc))[1] as afternoon_level
  from public.app_logs a
  where a.message like 'yose_storm_watch3_pm:%'
  group by 1),
dm as (
  select case when a.data->>'read_day' ~ '^\d{4}-\d{2}-\d{2}$' then (a.data->>'read_day')::date end as day, min(a.created_at) as deadman_at
  from public.app_logs a where a.message = 'yose_storm_watch_missing' group by 1),
bk as (
  select case when slot ~ '^\d{4}-\d{2}-\d{2}$' then slot::date end as day,
         max(at) filter (where action = 'dispatched') as backup_started,
         max(at) filter (where action = 'failed') as backup_start_failed,
         count(*) filter (where action in ('row_present', 'dispatched', 'failed', 'skipped')) as backup_checks
  from public.workflow_dispatch_log
  where workflow = 'yose-storm-backup.yml' group by 1)
select d.day,
       coalesce(ms.morning_rows, 0)::int as morning_rows,
       coalesce(ms.good_rows, 0) > 0 as morning_ok,
       ms.first_verdict, ms.last_verdict, ms.last_status,
       to_char(ms.first_logged at time zone 'UTC', 'HH24:MI') as first_logged_utc,
       to_char(ms.first_logged at time zone 'America/New_York', 'HH12:MI AM') as first_logged_eastern,
       round(extract(epoch from ms.first_logged - ((d.day::timestamp + interval '12 hours 7 minutes') at time zone 'UTC')) / 60)::int as minutes_after_1207_utc,
       ms.run_seconds_at_most,
       ms.last_good_verdict in ('FLY TOMORROW', 'POSSIBLE', 'UNDER THE BAR') as afternoon_expected,
       coalesce(pm.afternoon_rows, 0) > 0 as afternoon_row,
       pm.afternoon_level,
       dm.deadman_at is not null as deadman_flagged,
       coalesce(bk.backup_checks, 0)::int as backup_checks,
       bk.backup_started,
       bk.backup_start_failed,
       nullif(concat_ws('; ',
         case when coalesce(ms.good_rows, 0) = 0 and p_at >= ((d.day::timestamp + interval '12 hours 30 minutes') at time zone 'UTC')
              then case when coalesce(ms.morning_rows, 0) = 0 then 'NO MORNING ROW' else 'MORNING ROWS ARE ALL ERROR' end end,
         case when ms.last_verdict = 'ERROR' and coalesce(ms.good_rows, 0) > 0 then 'the last read of the day ended in ERROR' end,
         case when ms.first_logged > ((d.day::timestamp + interval '13 hours') at time zone 'UTC') then 'first row after 13:00 UTC (8 AM Eastern in winter)' end,
         case when ms.morning_rows > 3 then ms.morning_rows || ' rows for one morning' end,
         case when ms.last_status = 'partial' then 'partial read' end,
         case when ms.last_good_verdict in ('FLY TOMORROW', 'POSSIBLE', 'UNDER THE BAR') and coalesce(pm.afternoon_rows, 0) = 0
               and p_at >= ((d.day::timestamp + interval '21 hours 30 minutes') at time zone 'UTC') then 'call day without an afternoon row' end,
         case when bk.backup_start_failed is not null and bk.backup_started is null then 'the backup could not be started' end,
         case when bk.backup_started is not null then 'the backup was started' end), '') as problem
from days d
left join ms on ms.day = d.day
left join pm on pm.day = d.day
left join dm on dm.day = d.day
left join bk on bk.day = d.day
order by d.day desc
$fn$;
revoke all on function public.yose_storm_watch_days_at(timestamptz) from public, anon, authenticated;
grant execute on function public.yose_storm_watch_days_at(timestamptz) to service_role;

create or replace view public.yose_storm_watch_days with (security_invoker = true) as
  select * from public.yose_storm_watch_days_at(now());
revoke all on public.yose_storm_watch_days from anon, authenticated;
