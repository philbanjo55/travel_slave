-- #64 (Phil, 24 Dec 2026: "Yes ... test it let's go"): three more camera passes an hour. A plain call saves only the
-- cameras with no picture yet for the hour, so each pass picks up what the earlier ones missed at dawn.
-- Undo: select cron.unschedule('webcam-archive-pass2'); same for pass3 and pass4.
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
