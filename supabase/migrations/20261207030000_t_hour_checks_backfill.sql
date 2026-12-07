-- Score check backfill (run once, at a quiet time: one t_day_sky a day plus one t_truth and one t_day_sky an hour,
-- ~40 daylight hours a trip, a few seconds). Teton Live's current round from its first day (Fri 4 Dec 2026), and the
-- test robot trip (same dates; the emulator's weather grid and day review read it). Re-running only rewrites the rows.
-- NOT APPLIED by the session that wrote it. Needs 20261207020000_t_hour_checks first.
select public.t_hour_check_fill('7e57bed0-0000-4000-8000-000000000003', '2026-12-04 00:00'::timestamp at time zone 'America/Denver', now()) as teton_live;
select public.t_hour_check_fill('7e57bed0-0000-4000-8000-000000000004', '2026-12-04 00:00'::timestamp at time zone 'America/Denver', now()) as robot;
