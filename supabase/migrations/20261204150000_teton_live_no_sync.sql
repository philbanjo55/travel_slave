-- Phil, 4 Dec 2026: "Don't have Teton live reset".
-- The twice-daily practice sync (training_sync, 10:30 / 19:30 UTC) skips Teton Live.
-- Settings still follow both ways through the triggers (solver_settings_follow / solver_settings_mirror);
-- the round roll (training_trip_roll) is unchanged.
-- Undo: reschedule without the extra condition.
select cron.schedule('training-sync', '30 10,19 * * *', $$
  select public.training_sync(t) from public.training_trips_active() t
   where t in (select id from public.trips where training_of is not null)
     and t <> '7e57bed0-0000-4000-8000-000000000003'::uuid;
$$);
