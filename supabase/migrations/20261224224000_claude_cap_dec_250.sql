-- Phil, 24 Dec 2026 ("Yes, raise it by $50"): December's Claude limit is $250 (secret CLAUDE_MONTHLY_CAP_USD, set back to
-- 200 at the turn of the month); the app's spend line shows it for December only.
CREATE OR REPLACE FUNCTION public.claude_spend_summary()
 RETURNS jsonb
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
  select jsonb_build_object(
    'month_usd', round(coalesce(sum(cost_usd), 0), 2),
    'cap_usd', case when (now() at time zone 'America/New_York')::date between date '2026-12-01' and date '2026-12-31' then 250 else 200 end,
    'calls', count(*),
    'today_usd', round(coalesce(sum(cost_usd) filter (
       where at >= date_trunc('day', now() at time zone 'America/New_York') at time zone 'America/New_York'), 0), 2),
    'last_at', max(at))
  from public.claude_usage
  where at >= date_trunc('month', now() at time zone 'America/New_York') at time zone 'America/New_York';
$function$;
