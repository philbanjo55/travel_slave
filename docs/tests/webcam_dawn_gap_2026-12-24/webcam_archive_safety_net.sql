-- webcam-archive: the dawn gap (24 Dec 2026). NOT APPLIED. Prepared for review.
--
-- Why: the hourly call at :37 is one request that runs every camera from inside itself. The platform stops a
-- worker at 2 s of CPU and gives up on a request after 150 s, so in the two hours when the Faroes and the Tetons are
-- both in daylight (14:37 and 15:37 UTC in December) the run often saved only the first 11 cameras, on the good
-- days it still lost its last two groups, and twice this month the :37 job itself did not start ('job startup
-- timeout', 15 Dec 01:37 and 24 Dec 20:37 UTC). Nothing called the function again that hour.
--
-- Part 1 works with the function as deployed today (version 35) and with the patched one (v26, index.ts in this
-- folder): a plain call saves only the cameras that have no picture yet for the hour, so each later pass picks up
-- exactly what the earlier ones missed. With today's function three passes are needed in the worst hour (pass 2:
-- the rest of group 0 and groups 1-5; pass 3: groups 6-7; pass 4: spare); with v26 two are enough and the third
-- is a spare. Each pass is over inside 150 s, so none overlaps the next and none reaches the end of the hour.
--
-- Cost: a Claude reading (about $0.013-0.017 each, December average $0.0166) is paid only for a picture that
-- the :37 run failed to save, i.e. readings that were meant to happen anyway: at most about 46 a day when both
-- dawn hours fail (18 read Teton cameras at 14:37, 18 + 10 Yosemite at 15:37), under $0.80 a day, usually
-- about half that. The passes themselves are free (a few dozen light requests an hour).

-- ---------------------------------------------------------------------------------------------------------
-- Part 1: three more passes each hour (every hour: the function itself skips cameras in the dark).
-- The passes give the call 30 s to get out instead of the 1 s the :37 job has: on 24 Dec, with the database
-- slowed down, calls with a 1 s limit ended 'Timeout of 1000 ms reached (DNS time: 1000 ms ...)' before they
-- had even connected (net._http_response, 20:42-20:44 UTC), and neither the 20:37 nor the 21:37 run reached
-- the function. The function does not wait for its caller, so a longer limit changes nothing else.
-- ---------------------------------------------------------------------------------------------------------
select cron.schedule('webcam-archive-pass2', '43 * * * *', $job$
  select net.http_post(
    url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/webcam-archive',
    body := '{}'::jsonb,
    headers := '{"Content-Type":"application/json"}'::jsonb,
    timeout_milliseconds := 30000);
$job$);

select cron.schedule('webcam-archive-pass3', '48 * * * *', $job$
  select net.http_post(
    url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/webcam-archive',
    body := '{}'::jsonb,
    headers := '{"Content-Type":"application/json"}'::jsonb,
    timeout_milliseconds := 30000);
$job$);

select cron.schedule('webcam-archive-pass4', '53 * * * *', $job$
  select net.http_post(
    url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/webcam-archive',
    body := '{}'::jsonb,
    headers := '{"Content-Type":"application/json"}'::jsonb,
    timeout_milliseconds := 30000);
$job$);

-- Part 1b (optional, same reason): the same 30 s for the :37 job itself (job 21 'webcam-archive'; today 1000).
--   select cron.alter_job(21, command := $job$
--     select net.http_post(
--       url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/webcam-archive',
--       body := '{}'::jsonb,
--       headers := '{"Content-Type":"application/json"}'::jsonb,
--       timeout_milliseconds := 30000);
--   $job$);

-- ---------------------------------------------------------------------------------------------------------
-- Part 2 (optional): a watchdog, so a gap like this one is seen the same hour instead of two weeks later.
-- At :58 it compares this hour's saved pictures with the same UTC hour of the last 3 days (daylight moves
-- about a minute a day) for the cameras that vote and are read, and writes one warning to app_logs when three
-- or more of them have no picture. Read only apart from that one app_logs row. T is not touched.
-- ---------------------------------------------------------------------------------------------------------
create or replace function public.webcam_gap_check(p_at timestamptz default now())
returns jsonb
language plpgsql
security definer
set search_path to 'public'
as $fn$
declare v_slot timestamptz := date_trunc('hour', p_at); v_missing text[]; v_expected int;
begin
  -- expected = the voting, read cameras that had a picture in this same UTC hour on any of the last 3 days
  -- (one short day must not lower the bar for the next)
  with y as (
    select distinct f.camera_code
      from webcam_frames f
      join webcam_cameras c on c.code = f.camera_code and c.active and c.votes and not c.label_paused
     where f.captured_at in (v_slot - interval '1 day', v_slot - interval '2 days', v_slot - interval '3 days')
  )
  select count(*), coalesce(array_agg(y.camera_code order by y.camera_code) filter (where t.camera_code is null), '{}')
    into v_expected, v_missing
    from y left join webcam_frames t on t.camera_code = y.camera_code and t.captured_at = v_slot;
  if coalesce(array_length(v_missing, 1), 0) >= 3 then
    insert into app_logs (level, message, data)
    values ('warning', 'webcam gap', jsonb_build_object('slot', v_slot, 'expected', v_expected, 'missing', v_missing));
  end if;
  return jsonb_build_object('slot', v_slot, 'expected', v_expected, 'missing', v_missing);
end
$fn$;

revoke all on function public.webcam_gap_check(timestamptz) from public, anon, authenticated;

select cron.schedule('webcam-gap-check', '58 * * * *', $job$ select public.webcam_gap_check(); $job$);

-- Dry look at what it would say for one past hour (read only, writes nothing, needs the function):
--   it inserts a row when 3+ are missing, so for a dry look run the query inside it by hand, e.g.
--   with y as (select distinct f.camera_code from webcam_frames f
--                join webcam_cameras c on c.code = f.camera_code and c.active and c.votes and not c.label_paused
--               where f.captured_at in (timestamptz '2026-12-22 15:00+00' - interval '1 day',
--                                       timestamptz '2026-12-22 15:00+00' - interval '2 days',
--                                       timestamptz '2026-12-22 15:00+00' - interval '3 days'))
--   select count(*) expected, array_agg(y.camera_code) filter (where t.camera_code is null) missing
--     from y left join webcam_frames t on t.camera_code = y.camera_code and t.captured_at = '2026-12-22 15:00+00';
--   (22 Dec 15:00 UTC: expected 14, missing 12.)

-- ---------------------------------------------------------------------------------------------------------
-- Undo
-- ---------------------------------------------------------------------------------------------------------
--   select cron.unschedule('webcam-archive-pass2');
--   select cron.unschedule('webcam-archive-pass3');
--   select cron.unschedule('webcam-archive-pass4');
--   select cron.unschedule('webcam-gap-check');
--   (then remove the function public.webcam_gap_check(timestamptz) if Part 2 was applied)
