-- The emulator's "walk like Phil" (28 Nov 2026) reads the same automatic checks for the test robot trip, and the
-- robot trip gets the daytime / Re-plan forecast refresh so the walk sees the forecast step.
create or replace function public.e2e_checks() returns jsonb language sql security definer set search_path to 'public' as $f$
  select t_checks('7e57bed0-0000-4000-8000-000000000004')
$f$;
grant execute on function public.e2e_checks() to anon, authenticated;
update planner_t_trips set config = config || '{"refresh": true}'::jsonb where trip_id = '7e57bed0-0000-4000-8000-000000000004';
