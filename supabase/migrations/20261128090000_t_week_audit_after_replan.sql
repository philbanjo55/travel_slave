-- Week audit after every re-plan (Phil, 28 Nov 2026: "Does the audit also run when I do a replan? It should right").
-- Every re-plan ends with a rest-of-trip draft (Re-plan now / a Tell T note / the camera look go on to one with
-- one_pass; the evening plan is followed by the nightly week draft), so when a draft_T run finishes the week Accept
-- would apply is checked (t_week_audit) and the result kept in t_week_audits; the app reads the newest row per trip.
create table if not exists t_week_audits (id bigserial primary key, trip_id uuid not null, run_id bigint, at timestamptz default now(),
  ok boolean, missing jsonb);
create index if not exists t_week_audits_trip on t_week_audits (trip_id, id desc);
do $$ begin
  if not exists (select 1 from pg_policies where tablename = 't_week_audits' and policyname = 'app_read') then
    create policy app_read on t_week_audits for select to anon, authenticated using (true);
  end if;
end $$;
create or replace function t_week_audit_after_draft() returns trigger
language plpgsql security definer set search_path to 'public' as $f$
declare a jsonb;
begin
  begin
    a := t_week_audit(new.trip_id);
    insert into t_week_audits (trip_id, run_id, ok, missing) values (new.trip_id, new.id, (a ->> 'ok')::boolean, a -> 'missing');
  exception when others then
    insert into app_logs (level, message, data) values ('warn', 't_week_audit failed', jsonb_build_object('run', new.id, 'err', sqlerrm));
  end;
  return new;
end $f$;
revoke all on function t_week_audit_after_draft() from public, anon, authenticated;
create trigger t_week_audit_after_draft after update of status on replay_runs
  for each row when (new.status = 'done' and old.status is distinct from 'done' and (new.config ->> 'name') = 'draft_T')
  execute function t_week_audit_after_draft();
-- First rows now, so the app has something to read.
insert into t_week_audits (trip_id, ok, missing)
select p.trip_id, (t_week_audit(p.trip_id) ->> 'ok')::boolean, t_week_audit(p.trip_id) -> 'missing' from planner_t_trips p where p.trip_id is not null;
