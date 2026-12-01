-- Walk-through T22 (1 Dec 2026): the TEST app's "Claude this month: $0.00 of $200" started over at
-- 7 PM Eastern on 30 Nov, because claude_spend_summary() counted the month (and "today") in UTC.
-- Phil lives on US Eastern time: count both in America/New_York. Display only: claude_spend_month(),
-- which gates paid camera reading, is NOT changed. Same return shape, same security definer, so
-- the existing grants (anon / authenticated execute) stay.
create or replace function public.claude_spend_summary()
 returns jsonb
 language sql
 stable security definer
 set search_path to 'public'
as $function$
  select jsonb_build_object(
    'month_usd', round(coalesce(sum(cost_usd), 0), 2),
    'cap_usd', 200,
    'calls', count(*),
    'today_usd', round(coalesce(sum(cost_usd) filter (
       where at >= date_trunc('day', now() at time zone 'America/New_York') at time zone 'America/New_York'), 0), 2),
    'last_at', max(at))
  from public.claude_usage
  where at >= date_trunc('month', now() at time zone 'America/New_York') at time zone 'America/New_York';
$function$;
