-- App walk-through pictures (Phil, 30 Nov 2026: "you never did app testing or even running through the app to see if
-- it even makes sense"). The emulator's read-only tour of Teton Live (e2e section sense_tour) saves a small JPEG of
-- every screen here through e2e_shot (anon, size and daily limits), because this container cannot download a run's
-- artifact zip. Read with the Management API; rows are scratch and can be cleared after each review.
create table if not exists public.e2e_shots (
  id bigserial primary key,
  run text not null,
  seq int not null,
  tag text not null,
  jpeg text not null,
  created_at timestamptz not null default now()
);
alter table public.e2e_shots enable row level security;
create or replace function public.e2e_shot(p_run text, p_seq int, p_tag text, p_jpeg text)
returns void language plpgsql security definer set search_path to 'public' as $function$
begin
  if length(p_jpeg) > 600000 or length(p_tag) > 80 or length(p_run) > 40 then raise exception 'too big'; end if;
  if (select count(*) from e2e_shots where created_at > now() - interval '1 day') >= 400 then raise exception 'daily limit'; end if;
  insert into e2e_shots (run, seq, tag, jpeg) values (p_run, p_seq, p_tag, p_jpeg);
end $function$;
revoke all on function public.e2e_shot(text, int, text, text) from public;
grant execute on function public.e2e_shot(text, int, text, text) to anon, authenticated, service_role;
