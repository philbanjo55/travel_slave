-- 29 Nov 2026 (Phil: Teton Park Road showed as a thin logistics row on the day, not a shoot card).
-- The app draws a stop as a shoot card only when stops.shot_type is set and not 'logistics'. Teton Park Road
-- (Signal Mountain end) was added by hand on 20 Nov with no shot_type, on the real trip and both copies.
update stops set shot_type = 'mountain'
 where shot_type is null
   and id in (select stop_id from solver_stop_settings where tier is not null);

-- Guard: a stop that gets a tier never stays without a shot type.
create or replace function stop_rated_shot_type() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.tier is not null then
    update stops set shot_type = 'landscape' where id = new.stop_id and shot_type is null;
  end if;
  return new;
end $$;
revoke all on function stop_rated_shot_type() from anon, authenticated;
drop trigger if exists stop_rated_shot_type on solver_stop_settings;
create trigger stop_rated_shot_type after insert or update of tier on solver_stop_settings
  for each row execute function stop_rated_shot_type();
