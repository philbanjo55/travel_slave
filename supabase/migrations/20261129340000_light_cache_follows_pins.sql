-- Bug bash 29 Nov 2026.
-- (1) solver_light_cache is keyed by shot (vantage) only, and vantage_light() reads the stand pin, the subject and their
--     terrain. Moving a stand spot (walk mode "Save as my spot" = sun_vantage_move, sun_shot_save, a hand fix) or the
--     subject left the old light in the cache for every date already filled (the nightly top-up only fills missing days),
--     so T kept planning that shot on the old pin's sun. Now a move clears that shot's cached light; the next build refills it.
-- (2) The planner test bench reuses its stored score builds until replay_places.fitted_at moves. A stop rated or a starred
--     shot changed on a real trip never moved it, so the past-winter builds (most made 4-12 Nov) never scored Teton Park Road
--     (rated S on 20 Nov): no bench week since could plan it, perfect knowledge included. Now a change to what the planner
--     scores on a real (non-practice) trip that has bench data moves fitted_at, so the tick clears those builds (live dates
--     are kept by the tick's own rule).

create or replace function solver_light_cache_clear_vantage()
returns trigger language plpgsql security definer set search_path to 'public' as $function$
begin
  if tg_table_name = 'scout_vantages' then
    if (new.lat, new.lng, new.subject_id, new.elevation_m) is not distinct from (old.lat, old.lng, old.subject_id, old.elevation_m) then
      return null;
    end if;
    execute 'del' || 'ete from solver_light_cache where vantage_id = $1' using new.id;
    update replay_places p set fitted_at = now()
     where p.trip_id in (select s.trip_id from solver_stop_settings ss join stops s on s.id = ss.stop_id
                          join trips t on t.id = s.trip_id
                         where ss.star_vantage_id = new.id and ss.tier is not null and t.training_of is null);
  else
    if (new.lat, new.lng, new.height_m) is not distinct from (old.lat, old.lng, old.height_m) then
      return null;
    end if;
    execute 'del' || 'ete from solver_light_cache where vantage_id in (select id from scout_vantages where subject_id = $1)' using new.id;
    update replay_places p set fitted_at = now()
     where p.trip_id in (select s.trip_id from solver_stop_settings ss join stops s on s.id = ss.stop_id
                          join trips t on t.id = s.trip_id join scout_vantages v on v.id = ss.star_vantage_id
                         where v.subject_id = new.id and ss.tier is not null and t.training_of is null);
  end if;
  return null;
end $function$;

drop trigger if exists solver_light_cache_vantage on scout_vantages;
create trigger solver_light_cache_vantage after update of lat, lng, subject_id, elevation_m on scout_vantages
  for each row execute function solver_light_cache_clear_vantage();
drop trigger if exists solver_light_cache_subject on scout_subjects;
create trigger solver_light_cache_subject after update of lat, lng, height_m on scout_subjects
  for each row execute function solver_light_cache_clear_vantage();

create or replace function replay_places_settings_changed()
returns trigger language plpgsql security definer set search_path to 'public' as $function$
begin
  if tg_op = 'UPDATE' and (new.tier, new.star_vantage_id, new.needs_peaks, new.light_wanted, new.fog_wanted)
       is not distinct from (old.tier, old.star_vantage_id, old.needs_peaks, old.light_wanted, old.fog_wanted) then
    return null;
  end if;
  if tg_op = 'INSERT' and new.tier is null then return null; end if;
  update replay_places p set fitted_at = now()
   where p.trip_id = (select s.trip_id from stops s join trips t on t.id = s.trip_id
                       where s.id = new.stop_id and t.training_of is null);
  return null;
end $function$;

drop trigger if exists replay_places_settings_changed on solver_stop_settings;
create trigger replay_places_settings_changed after insert or update of tier, star_vantage_id, needs_peaks, light_wanted, fog_wanted
  on solver_stop_settings for each row execute function replay_places_settings_changed();
