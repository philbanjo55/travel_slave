-- Yosemite airport stops as bookings, like the Faroes FAE stops (Phil approved, 12 Dec 2026; applied live by hand).
-- Why: T ends a last day at the airport only when the departure is a booking (solver_stop_settings.time_locked) and
-- its name contains "Depart"; "FAT — Return car + fly home" was neither, so T planned 7 Mar past the 12:15 PM car
-- return (Tunnel View 1:15-5:45 PM) and never counted the ~2.5 h drive to Fresno. Three independent checkers agreed.
-- After: 7 Mar ends Bridalveil 10:00 AM, then the drive to FAT. The Accept check is clean.
insert into solver_stop_settings (stop_id, time_locked, note, source) values
  ('d664008e-1bcc-421d-a1a8-f8c1401ef156', true, 'Flight / car return time: locked (12 Dec 2026, like the Faroes FAE stops)', 'phil'),
  ('26365db2-4262-4684-a101-c1940c274ceb', true, 'Flight / car return time: locked (12 Dec 2026, like the Faroes FAE stops)', 'phil'),
  ('67412c08-59d6-4125-81d3-346ee30f78d2', true, 'Flight / car return time: locked (12 Dec 2026, like the Faroes FAE stops)', 'phil'),
  ('d323bf23-b1a5-4162-b6ae-8644ac326c86', true, 'Flight / car return time: locked (12 Dec 2026, like the Faroes FAE stops)', 'phil')
on conflict (stop_id) do update set time_locked = true;
update stops set name = 'FAT — Depart (return car, fly home)'
 where id in ('d664008e-1bcc-421d-a1a8-f8c1401ef156', '67412c08-59d6-4125-81d3-346ee30f78d2');
