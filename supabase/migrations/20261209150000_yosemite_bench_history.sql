-- Yosemite on the planner's test bench (9 Dec 2026): forecast points and past winters' forecasts,
-- so T can plan the Yosemite practice copy (and later the real trip) on real weather.
-- Past downloads are queued as background rows (bg) so no Teton plan waits for them, and a trigger
-- pins their finish time to 4 Nov 2026 so replay_run_tick does not start a long refit of every place
-- (Yosemite has no airport history, so there is nothing to fit yet).

insert into replay_points (point_key, kind, lat, lng) values
  ('fc:37.7500000000000000,-119.5000000000000000', 'fc', 37.75, -119.5),
  ('fc:37.7500000000000000,-119.7500000000000000', 'fc', 37.75, -119.75),
  ('sat:37.7000000000000000,-119.5000000000000000', 'sat', 37.7, -119.5),
  ('sat:37.7000000000000000,-119.6000000000000000', 'sat', 37.7, -119.6),
  ('sat:37.7000000000000000,-119.7000000000000000', 'sat', 37.7, -119.7),
  ('sat:37.8000000000000000,-119.6000000000000000', 'sat', 37.8, -119.6)
on conflict do nothing;

create or replace function replay_fetch_yose_pin() returns trigger language plpgsql set search_path = public as $$
begin
  if new.status = 'done' and new.kind <> 'live' and new.start_date < date '2026-06-30'
     and new.point_key like 'fc:37.75%' then
    new.updated_at := timestamptz '2026-11-04 00:00:00+00';
  end if;
  return new;
end $$;
create trigger replay_fetch_yose_pin before update on replay_fetch
  for each row execute function replay_fetch_yose_pin();

insert into replay_fetch (kind, point_key, model, start_date, end_date, bg)
select 'fc', p, m, w.s, w.e, true
  from unnest(array['fc:37.7500000000000000,-119.5000000000000000', 'fc:37.7500000000000000,-119.7500000000000000']) p
 cross join unnest(array['ecmwf_ifs025','ecmwf_ifs025@23','ecmwf_ifs025@4567','gem_seamless','gem_seamless@23','gem_seamless@4567',
                         'gfs_seamless','gfs_seamless@23','gfs_seamless@4567','icon_seamless','icon_seamless@23','icon_seamless@4567',
                         'jma_seamless','meteofrance_seamless','meteofrance_seamless@23','meteofrance_seamless@4567',
                         'ncep_hrrr_conus','ncep_hrrr_conus@23','ukmo_seamless','ukmo_seamless@23','ukmo_seamless@4567']) m
 cross join (values (date '2024-12-01', date '2025-01-31'), (date '2025-02-01', date '2025-03-31'),
                    (date '2025-12-01', date '2026-01-31'), (date '2026-02-01', date '2026-03-31')) w(s, e)
on conflict do nothing;

insert into replay_fetchx (kind, point_key, models, start_date, end_date, bg)
select k, p, case when k = 'era' then array['era5'] else array['ecmwf_ifs025','gfs_seamless','icon_seamless','ukmo_seamless',
       'meteofrance_seamless','gem_seamless','jma_seamless','ncep_hrrr_conus'] end, w.s, w.e, true
  from unnest(array['fc:37.7500000000000000,-119.5000000000000000', 'fc:37.7500000000000000,-119.7500000000000000']) p
 cross join unnest(array['fc', 'era']) k
 cross join (values (date '2024-11-29', date '2025-03-31'), (date '2025-11-29', date '2026-03-31')) w(s, e)
on conflict do nothing;
