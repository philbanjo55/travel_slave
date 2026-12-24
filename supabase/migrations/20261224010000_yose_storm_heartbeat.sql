-- Storm watch heartbeat (Phil, 23 Dec 2026: "Do these too": an independent backup runner). Read only.
-- The backup runner on GitHub Actions has no database credentials (the repo is public), so it asks this with the
-- publishable key: did the main morning watch log a row for today (Yosemite date), and at what level?
-- It returns the level and the two dates only; nothing private.
create or replace function yose_storm_heartbeat()
returns jsonb language sql stable security definer set search_path = public as $$
  with r as (
    select data->>'verdict' as verdict, data->>'status' as status, data->>'read' as read_day, created_at
    from app_logs
    where message like 'yose_storm_watch3:%' and created_at > now() - interval '36 hours'
      and data->>'read' = to_char(now() at time zone 'America/Los_Angeles', 'YYYY-MM-DD')
    order by created_at desc limit 1)
  select jsonb_build_object(
    'today', to_char(now() at time zone 'America/Los_Angeles', 'YYYY-MM-DD'),
    'ran', exists (select 1 from r),
    'verdict', (select verdict from r), 'status', (select status from r),
    'logged_at', (select to_char(created_at at time zone 'UTC', 'YYYY-MM-DD HH24:MI') || ' UTC' from r))
$$;
revoke all on function yose_storm_heartbeat() from public;
grant execute on function yose_storm_heartbeat() to anon, authenticated;
