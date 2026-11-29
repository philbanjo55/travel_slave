-- How a shot went follows the place (29 Nov 2026, bug bash): Nailed it / Go back for better / Missed it set on one visit
-- now goes to every other visit of the same place in the trip, like tier and light (solver_settings_mirror). Before, the
-- planner treated the place as done but the app's card for the other visit (Teton Live: Blacktail Ponds, Glacier View)
-- still showed it unmarked.

create or replace function solver_shot_mirror()
returns trigger language plpgsql security definer set search_path to 'public' as $function$
declare v_trip uuid; v_key text;
begin
  if coalesce(current_setting('pf.pairs_mirror', true), '') = 'off' then return null; end if;
  if (new.shot_status, new.shot_value, new.shot_at) is not distinct from (old.shot_status, old.shot_value, old.shot_at) then return null; end if;
  select trip_id into v_trip from stops where id = new.stop_id;
  v_key := stop_place_key(new.stop_id);
  if v_trip is null or v_key is null then return null; end if;
  perform set_config('pf.pairs_mirror', 'off', true);
  update solver_stop_settings ss
     set shot_status = new.shot_status, shot_value = new.shot_value, shot_at = new.shot_at, updated_at = now()
    from stops s
   where s.trip_id = v_trip and s.id <> new.stop_id and stop_place_key(s.id) = v_key and ss.stop_id = s.id
     and (ss.shot_status, ss.shot_value, ss.shot_at) is distinct from (new.shot_status, new.shot_value, new.shot_at);
  perform set_config('pf.pairs_mirror', '', true);
  return null;
end $function$;

drop trigger if exists solver_shot_mirror on solver_stop_settings;
create trigger solver_shot_mirror after update of shot_status, shot_value, shot_at on solver_stop_settings
  for each row execute function solver_shot_mirror();

-- Places already marked on one visit only: the newest mark goes to the visits with none.
with marked as (
  select distinct on (s.trip_id, stop_place_key(s.id)) s.trip_id, stop_place_key(s.id) k, ss.shot_status, ss.shot_value, ss.shot_at
    from solver_stop_settings ss join stops s on s.id = ss.stop_id
   where ss.shot_status is not null
   order by s.trip_id, stop_place_key(s.id), ss.updated_at desc)
update solver_stop_settings ss
   set shot_status = m.shot_status, shot_value = m.shot_value, shot_at = m.shot_at
  from stops s, marked m
 where ss.stop_id = s.id and s.trip_id = m.trip_id and stop_place_key(s.id) = m.k and ss.shot_status is null;
