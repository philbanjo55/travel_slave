-- Daily emulator walk (edge function e2e-nightly): its log, and the daily call at 18:10 UTC (11:10 AM Jackson, 1:10 PM
-- Eastern: today's stops are partly ahead, so the walk sees both "today + the rest" and the later days).
create table if not exists public.e2e_nightly_runs (id bigserial primary key, at timestamptz not null default now(), ok boolean, status int, note text);
select cron.schedule('e2e-nightly-walk', '10 18 * * *', $c$select net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/e2e-nightly', body := '{}'::jsonb, headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 5000);$c$)
 where not exists (select 1 from cron.job where jobname = 'e2e-nightly-walk');
