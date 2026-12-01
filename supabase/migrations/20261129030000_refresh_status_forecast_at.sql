-- The loading bar also says how new the forecast is (Phil, 28 Nov 2026: "Yes add that"): forecast_at = when the
-- newest forecast for the trip's points was downloaded (a Re-plan's own pull, a scheduled refresh or the evening pull).
create or replace function public.planner_t_refresh_status(p_trip uuid) returns jsonb
 language sql stable security definer set search_path to 'public' as $f$
  select coalesce((select jsonb_build_object('status', x.status, 'started', x.created_at, 'on_demand', x.on_demand)
                     from replay_live_refresh x
                    where x.trip_id = p_trip and x.status in ('fetching', 'building') and x.on_demand and x.created_at > now() - interval '6 minutes'
                    order by x.created_at desc limit 1), '{}'::jsonb)
         || jsonb_build_object('forecast_at', (select max(f.updated_at) from replay_fetch f
                                                where f.kind = 'live' and f.status = 'done'
                                                  and f.point_key in (select p.point_key from replay_live_points(p_trip, 'fc') p)
                                                  and f.start_date >= current_date - 1))
$f$;
grant execute on function public.planner_t_refresh_status(uuid) to anon, authenticated;
