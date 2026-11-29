-- The emulator walk writes its results here (the nightly review reads them; it has no GitHub access). Anon may add a
-- report only through e2e_report, capped in size; reading stays with the backend.
create table if not exists public.e2e_reports (id bigserial primary key, at timestamptz not null default now(), section text, passed int, failed int, results jsonb);
create or replace function public.e2e_report(p_section text, p_results jsonb) returns void language sql security definer set search_path to 'public' as $f$
  insert into e2e_reports (section, passed, failed, results)
  select left(p_section, 40),
         (select count(*) from jsonb_array_elements(p_results) r where r ->> 'tag' = 'PASS'),
         (select count(*) from jsonb_array_elements(p_results) r where r ->> 'tag' = 'FAIL'),
         p_results
   where jsonb_typeof(p_results) = 'array' and jsonb_array_length(p_results) <= 80 and length(p_results::text) < 40000
     and (select count(*) from e2e_reports where at > now() - interval '1 hour') < 20
$f$;
grant execute on function public.e2e_report(text, jsonb) to anon, authenticated;
