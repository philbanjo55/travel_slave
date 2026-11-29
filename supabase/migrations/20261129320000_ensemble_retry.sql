-- Ensemble pull retry (29 Nov 2026): the pull takes ~100 s against the edge function's 150 s limit; on 28 Nov 10:17 UTC
-- it ran slow, was cut off (504 at 150 s) and saved nothing, so that day's plans used the evening before's ensemble.
-- A second call 30 min after each pull: the function skips when a pull was saved in the last hour, so it only runs
-- when the first one failed.
select cron.schedule('weather-ensemble-retry', '47 10,19 * * *', $c$
  select net.http_post(
    url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/weather-ensemble-pull',
    body := '{}'::jsonb,
    headers := '{"Content-Type":"application/json"}'::jsonb,
    timeout_milliseconds := 1000);
$c$);
