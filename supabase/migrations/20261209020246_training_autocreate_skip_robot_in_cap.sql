-- 8 Dec 2026 (Phil: Yosemite gets the same as the Tetons, practice copy included). The emulator-only robot trip
-- (7e57bed0-...-0004) no longer counts toward the limit of 3 running practice copies, so Yosemite gets one.
CREATE OR REPLACE FUNCTION public.training_autocreate()
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare r record; v_out jsonb := '[]'::jsonb;
begin
  for r in select t.id from trips t
            where t.training_of is null and t.archived is not true and t.title not like '🧪%'
              and t.start_date > current_date + 3
              and not exists (select 1 from trips x where x.training_of = t.id)
              and exists (select 1 from stops s join solver_stop_settings ss on ss.stop_id = s.id
                           where s.trip_id = t.id and ss.tier is not null)
            order by t.start_date loop
    exit when (select count(*) from training_trips_active() a where a <> '7e57bed0-0000-4000-8000-000000000004'::uuid) >= 3;
    v_out := v_out || make_training_trip(r.id);
  end loop;
  return v_out;
end $function$;
