-- The app's loading bar during the first part of a Re-plan (Phil, 28 Nov 2026: "What about the loading bar? We added
-- that"): while a Re-plan's forecast download is under way there is no week draft yet, so the bar had nothing to
-- show. This tells the app a Re-plan's own forecast refresh is in flight (started in the last 6 minutes; the five
-- scheduled refreshes a day run in the background and do not show).
create or replace function public.planner_t_refresh_status(p_trip uuid) returns jsonb
 language sql stable security definer set search_path to 'public' as $f$
  select coalesce((select jsonb_build_object('status', x.status, 'started', x.created_at, 'on_demand', x.on_demand)
                     from replay_live_refresh x
                    where x.trip_id = p_trip and x.status in ('fetching', 'building') and x.on_demand and x.created_at > now() - interval '6 minutes'
                    order by x.created_at desc limit 1), '{}'::jsonb)
$f$;
grant execute on function public.planner_t_refresh_status(uuid) to anon, authenticated;
