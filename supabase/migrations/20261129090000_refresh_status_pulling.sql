-- Make every weather pull visible in the app (Phil, 28 Nov 2026: "It needs to be obvious when a weather pull happens
-- bc it's not happening or showing me when it does happen"): 'pulling' = any download of the trip's forecast in flight
-- (a Re-plan's own, a scheduled refresh or the 7:30 PM evening pull); 'status' stays the Re-plan's own (it drives the bar).
create or replace function public.planner_t_refresh_status(p_trip uuid) returns jsonb
 language sql stable security definer set search_path to 'public' as $f$
  with pts as (select p.point_key from replay_live_points(p_trip, 'fc') p)
  select coalesce((select jsonb_build_object('status', x.status, 'started', x.created_at, 'on_demand', x.on_demand)
                     from replay_live_refresh x
                    where x.trip_id = p_trip and x.status in ('fetching', 'building') and x.on_demand and x.created_at > now() - interval '6 minutes'
                    order by x.created_at desc limit 1), '{}'::jsonb)
         || jsonb_build_object(
              'forecast_at', (select max(f.updated_at) from replay_fetch f
                               where f.kind = 'live' and f.status = 'done' and f.point_key in (select point_key from pts)
                                 and f.start_date >= current_date - 1),
              'pulling', exists (select 1 from replay_fetch f where f.kind = 'live' and f.status in ('queued', 'sent')
                                    and f.point_key in (select point_key from pts) and f.updated_at > now() - interval '30 minutes')
                      or exists (select 1 from replay_live_refresh x where x.trip_id = p_trip and x.status in ('fetching', 'building')
                                    and x.created_at > now() - interval '30 minutes'))
$f$;
grant execute on function public.planner_t_refresh_status(uuid) to anon, authenticated;
