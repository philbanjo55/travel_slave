-- The day card's weather line (Phil, 29 Nov 2026: "I wanna know when the last weather pull was for each day ... and when
-- it's not being used like it's too far out"; "how long ago it was, not what time it was"; OK'd "Forecast 2 h old").
-- t_day_forecast(trip, date, plan_at): when the newest forecast T could have planned that day on was made (the newest
-- planner build of that date, any kind, at or before the plan), and from which date the forecast reaches it
-- (date - the trip's forecast days: fc_live_days, else fc_days, else 3). Read only; the app shows the age.

create or replace function t_day_forecast(p_trip uuid, p_date date, p_plan_at timestamptz default now())
returns jsonb language sql stable security definer set search_path to 'public' as $$
  select jsonb_build_object(
    'forecast_at', (select max(b.created_at) from replay_days rd join replay_builds b on b.replay_day_id = rd.id
                     where rd.trip_id = p_trip and rd.replay_date = p_date
                       and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf', 'depart', 'departf')
                       and b.created_at <= coalesce(p_plan_at, now()) + interval '1 minute'),
    'days', coalesce((select coalesce((p.config ->> 'fc_live_days')::int, (p.config ->> 'fc_days')::int, 3)
                        from planner_t_trips p where p.trip_id = p_trip), 3),
    'reach_from', p_date - coalesce((select coalesce((p.config ->> 'fc_live_days')::int, (p.config ->> 'fc_days')::int, 3)
                                       from planner_t_trips p where p.trip_id = p_trip), 3))
$$;
grant execute on function t_day_forecast(uuid, date, timestamptz) to anon, authenticated;
