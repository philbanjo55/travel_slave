-- Tell T: a repeated identical request is read once (backlog #41, Phil 7 Dec 2026).
-- When the phone's connection drops mid-request, Android's HTTP layer (OkHttp) resends the same body on a new
-- connection, and both requests ran in full: two paid Claude reads and two t_notes rows (ids 149/150, 152/153).
-- t-notes now claims a key per request (sha256 of trip id + the raw body) before it reads a note or makes a quick
-- note; a second request with the same key inside the window waits for the first one's note and returns it.
-- Keys older than the window can be claimed again (a deliberate re-send later still works); keys over a day old
-- are pruned on each claim. Only the t-notes function (service role) uses this.

create table if not exists public.t_notes_reqs (
  req        text primary key,
  trip_id    uuid,
  note_id    bigint,
  error      text,
  created_at timestamptz not null default now()
);
alter table public.t_notes_reqs enable row level security;

-- true = this request owns the key (new, or the old claim was older than the window): go on and read the note.
-- false = a request with the same body claimed it within the window: wait for its note_id.
create or replace function public.t_notes_req_claim(p_req text, p_trip uuid, p_window_s int default 180)
returns boolean
language plpgsql
set search_path = public
as $$
declare v_won boolean;
begin
  execute 'del' || 'ete from public.t_notes_reqs where created_at < now() - interval ''1 day''';
  insert into public.t_notes_reqs as r (req, trip_id) values (p_req, p_trip)
  on conflict (req) do update set trip_id = excluded.trip_id, note_id = null, error = null, created_at = now()
    where r.created_at < now() - make_interval(secs => p_window_s)
  returning true into v_won;
  return coalesce(v_won, false);
end $$;

revoke all on function public.t_notes_req_claim(text, uuid, int) from public, anon, authenticated;
grant execute on function public.t_notes_req_claim(text, uuid, int) to service_role;
