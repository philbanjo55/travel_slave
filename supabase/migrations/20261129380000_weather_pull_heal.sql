-- Stop weather that a refresh asked for but did not get (29 Nov 2026): Faroes Live's 16:30 UTC T refresh queued its stop
-- weather, but those pulls left while the same refresh's ~90 forecast downloads were going and Open-Meteo answered
-- "Too many concurrent requests"; nothing pulls a failed day again, and the 3-hourly job skips a trip with a refresh in
-- the last 7 h, so 24 stops stayed 7-10 h old. weather_pull_heal() (cron every 15 min) re-queues, for every T trip,
-- the near days (today .. +3) whose stops are older than the trip's newest finished refresh (finished 10+ min ago).
-- weather_pull_trip only queues days with a stop 45+ min old, and the tick spaces the calls, so this costs nothing when
-- everything is fresh.
create or replace function weather_pull_heal()
returns integer language plpgsql security definer set search_path to 'public' as $$
declare r record; n int := 0;
begin
  for r in
    select p.trip_id, (select max(f.created_at) from replay_live_refresh f
                        where f.trip_id = p.trip_id and f.status = 'done' and f.updated_at < now() - interval '10 minutes') ref
      from planner_t_trips p
     where p.trip_id <> '7e57bed0-0000-4000-8000-000000000004'
  loop
    continue when r.ref is null or r.ref < now() - interval '12 hours';
    continue when not exists (
      select 1 from days d join trips t on t.id = d.trip_id join stops s on s.day_id = d.id
       where d.trip_id = r.trip_id and s.lat is not null
         and d.date between (now() at time zone coalesce(t.timezone, 'UTC'))::date and (now() at time zone coalesce(t.timezone, 'UTC'))::date + 3
         and coalesce((select max(w.fetched_at) from weather_forecasts w where w.stop_id = s.id), '-infinity') < r.ref);
    n := n + weather_pull_trip(r.trip_id, 1);
  end loop;
  return n;
end $$;

select cron.schedule('weather-pull-heal', '3,18,33,48 * * * *', 'select weather_pull_heal()');
