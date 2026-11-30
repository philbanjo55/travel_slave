-- Settings follow both ways at once (Phil, 30 Nov 2026: "confirm and test the changes work both ways"). Until now a
-- change on the real trip reached the practice copies only at the next training_sync (10:30 / 19:30 UTC); now
-- solver_settings_follow also sends it at once from a real stop to its twins on every practice copy (their own
-- solver_settings_mirror then spreads it to the copy's other visits). The practice -> real direction is unchanged
-- (20261130020000). The starred shot is sent only when it was the thing changed. Same fields, same exclusions: a set-aside (tier null) is not sent, shot marks stay per trip.
create or replace function public.solver_settings_follow()
 returns trigger language plpgsql security definer set search_path to 'public'
as $$
declare v_main uuid; v_trip uuid; r record;
begin
  if coalesce(current_setting('pf.training_sync', true), '') = 'on'
     or coalesce(current_setting('pf.pairs_mirror', true), '') = 'off' then return null; end if;
  if (new.tier, new.light_wanted, new.fog_wanted, new.needs_peaks, new.star_vantage_id) is not distinct from
     (old.tier, old.light_wanted, old.fog_wanted, old.needs_peaks, old.star_vantage_id) then return null; end if;
  select trip_id into v_trip from stops where id = new.stop_id;
  if v_trip is null then return null; end if;
  if exists (select 1 from trips where id = v_trip and training_of is not null) then
    -- practice stop: its real twin (an Accept entry has none: then the twin of another visit of the same place)
    select c.old_id into v_main from training_copy_map c join stops s on s.id = c.new_id
     where c.kind = 'stop' and c.trip_id = v_trip and s.trip_id = v_trip
       and (s.id = new.stop_id or stop_place_key(s.id) = stop_place_key(new.stop_id))
     order by (s.id = new.stop_id) desc limit 1;
    if v_main is null then return null; end if;
    -- the real twin: the usual triggers (mirror to other visits, star fallback) run on it
    update solver_stop_settings ms
       set tier = case when new.tier is not null and ms.tier is not null then new.tier else ms.tier end,
           light_wanted = new.light_wanted, fog_wanted = new.fog_wanted, needs_peaks = new.needs_peaks,
           star_vantage_id = case when new.star_vantage_id is distinct from old.star_vantage_id and new.star_vantage_id is not null and exists (select 1 from stop_sun_pairs q where q.stop_id = v_main and q.vantage_id = new.star_vantage_id)
                                  then new.star_vantage_id else ms.star_vantage_id end,
           source = 'phil', updated_at = now()
     where ms.stop_id = v_main;
  else
    -- real stop: send to its practice twins
    v_main := new.stop_id;
  end if;
  -- the twins on the practice copies (other than the one the change came from), without sending them back
  perform set_config('pf.training_sync', 'on', true);
  for r in select c.new_id from training_copy_map c join trips t on t.id = c.trip_id
            where c.kind = 'stop' and c.old_id = v_main and c.trip_id <> v_trip and t.training_of is not null loop
    update solver_stop_settings ts
       set tier = case when new.tier is not null and ts.tier is not null then new.tier else ts.tier end,
           light_wanted = new.light_wanted, fog_wanted = new.fog_wanted, needs_peaks = new.needs_peaks,
           star_vantage_id = case when new.star_vantage_id is distinct from old.star_vantage_id and new.star_vantage_id is not null and exists (select 1 from stop_sun_pairs q where q.stop_id = r.new_id and q.vantage_id = new.star_vantage_id)
                                  then new.star_vantage_id else ts.star_vantage_id end,
           source = 'phil', updated_at = now()
     where ts.stop_id = r.new_id;
  end loop;
  perform set_config('pf.training_sync', '', true);
  return null;
end $$;
revoke all on function public.solver_settings_follow() from public, anon, authenticated;
