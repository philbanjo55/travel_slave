-- End-of-day review (TEST app, Phil 6 Dec 2026: "when a final stop is done or I mark the day done, I go thru and review
-- and mark etc."; mockup "End-of-Day Review"). One row per trip day: when Phil called the day done, when he saved its
-- review, and per stop what he said in the review (nailed / got / missed) with a one-line note.
-- The marks themselves stay where they are (solver_stop_settings, written by solver_mark_shot through solver-actions):
-- "Missed it" and "no mark" are both stored there as no mark, so the review keeps "reviewed as missed" here.
-- Display and record only: T reads nothing from this table, no trigger, no change to any plan.
-- NOT APPLIED by the session that wrote it.

create table if not exists public.day_reviews (
  trip_id     uuid not null references public.trips(id) on delete cascade,
  trip_date   date not null,
  done_at     timestamptz,
  reviewed_at timestamptz,
  -- per stop id: {"status": "nailed" | "got" | "missed" | null, "note": text | null}
  items       jsonb not null default '{}'::jsonb,
  updated_at  timestamptz not null default now(),
  primary key (trip_id, trip_date)
);

alter table public.day_reviews enable row level security;

do $$
begin
  if not exists (select 1 from pg_policies where schemaname = 'public' and tablename = 'day_reviews' and policyname = 'app_read') then
    create policy app_read on public.day_reviews for select to anon, authenticated using (true);
  end if;
end $$;

-- The app's one write (anon key, like its other writes). Upsert of one trip day:
--   p_items    per stop id {status?, note?}, merged INTO the stored items field by field (a note-only save keeps the
--              status, a status-only save keeps the note). Only stops of this trip are kept, status is one of
--              nailed / got / missed (anything else = null), a note is cut at 500 characters.
--   p_done     true = stamp done_at if it is not set yet, false = clear it (undo of "Done for today"), null = leave it.
--   p_reviewed true = stamp reviewed_at if it is not set yet, false = clear it, null = leave it.
-- Returns the stored row: {trip_id, trip_date, done_at, reviewed_at, items, updated_at}.
create or replace function public.day_review_save(
  p_trip uuid, p_date date, p_items jsonb default null, p_done boolean default null, p_reviewed boolean default null)
returns jsonb
language plpgsql security definer
set search_path = public
as $$
declare v_new jsonb; v_row public.day_reviews;
begin
  if p_trip is null or p_date is null then raise exception 'trip and date are needed'; end if;
  if not exists (select 1 from days d where d.trip_id = p_trip and d.date = p_date) then
    raise exception 'not a day of this trip';
  end if;

  select coalesce(jsonb_object_agg(e.key,
           (case when e.value ? 'status'
                 then jsonb_build_object('status', case when e.value ->> 'status' in ('nailed', 'got', 'missed') then e.value ->> 'status' end)
                 else '{}'::jsonb end)
        || (case when e.value ? 'note'
                 then jsonb_build_object('note', nullif(left(btrim(coalesce(e.value ->> 'note', '')), 500), ''))
                 else '{}'::jsonb end)), '{}'::jsonb)
    into v_new
    from jsonb_each(case when jsonb_typeof(p_items) = 'object' then p_items else '{}'::jsonb end) e
   where jsonb_typeof(e.value) = 'object'
     and exists (select 1 from stops s where s.trip_id = p_trip and s.id::text = e.key);

  insert into day_reviews as r (trip_id, trip_date, items, done_at, reviewed_at, updated_at)
  values (p_trip, p_date, v_new, case when p_done then now() end, case when p_reviewed then now() end, now())
  on conflict (trip_id, trip_date) do update set
    items = (select coalesce(jsonb_object_agg(m.k, m.v), '{}'::jsonb)
               from (select coalesce(o.key, n.key) k, coalesce(o.value, '{}'::jsonb) || coalesce(n.value, '{}'::jsonb) v
                       from jsonb_each(r.items) o full join jsonb_each(v_new) n on n.key = o.key) m),
    done_at = case when p_done is null then r.done_at when p_done then coalesce(r.done_at, now()) end,
    reviewed_at = case when p_reviewed is null then r.reviewed_at when p_reviewed then coalesce(r.reviewed_at, now()) end,
    updated_at = now()
  returning r.* into v_row;

  return to_jsonb(v_row);
end $$;

revoke all on function public.day_review_save(uuid, date, jsonb, boolean, boolean) from public;
grant execute on function public.day_review_save(uuid, date, jsonb, boolean, boolean) to anon, authenticated, service_role;
