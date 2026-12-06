-- The robot trip's reset also empties its end-of-day review record (day_reviews), so each emulator run starts with
-- no day called done or reviewed. Only the robot trip; nothing else in e2e_prepare changes.
CREATE OR REPLACE FUNCTION public.e2e_prepare()
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare
  e constant uuid := '7e57bed0-0000-4000-8000-000000000004';
  tl constant uuid := '7e57bed0-0000-4000-8000-000000000003';
  v_sync jsonb; v_wx int; v_cols text; v_tz text; v_today date; v_ahead int; v_notes int;
begin
  if not exists (select 1 from trips where id = e) then raise exception 'no test robot trip'; end if;
  -- extra visits a test's Accept added (no twin on the main trip): set aside (never deleted), so each run starts
  -- from the main trip's itinerary
  update stops s set day_id = null
   where s.trip_id = e and s.day_id is not null
     and not exists (select 1 from training_copy_map m where m.trip_id = e and m.kind = 'stop' and m.new_id = s.id);
  update solver_stop_settings ss set tier = null
    from stops s where s.id = ss.stop_id and s.trip_id = e and s.day_id is null and ss.tier is not null
     and not exists (select 1 from training_copy_map m where m.trip_id = e and m.kind = 'stop' and m.new_id = s.id);
  v_sync := to_jsonb(training_sync(e));
  -- weather: Teton Live's newest row per stop and hour, onto the robot's twin stop and day (same day number)
  select string_agg(quote_ident(column_name), ', ' order by ordinal_position) into v_cols
    from information_schema.columns where table_schema = 'public' and table_name = 'weather_forecasts'
     and is_generated = 'NEVER' and column_name not in ('id', 'stop_id', 'day_id', 'trip_id');
  execute format($q$
    insert into weather_forecasts (stop_id, day_id, trip_id, %1$s)
    select es.id, es.day_id, %2$L::uuid, %3$s
      from weather_forecasts w
      join stops ts on ts.id = w.stop_id and ts.trip_id = %4$L
      join training_copy_map mt on mt.trip_id = %4$L and mt.kind = 'stop' and mt.new_id = ts.id
      join training_copy_map me on me.trip_id = %2$L and me.kind = 'stop' and me.old_id = mt.old_id
      join stops es on es.id = me.new_id and es.day_id is not null
     where w.fetched_at > now() - interval '7 hours'   -- later days are pulled at 05, 11, 17, 23 UTC
       and not exists (select 1 from weather_forecasts x where x.stop_id = es.id and x.fetched_at = w.fetched_at)
  $q$, v_cols, e, (select string_agg('w.' || c, ', ') from unnest(string_to_array(replace(v_cols, '"', ''), ', ')) c), tl);
  get diagnostics v_wx = row_count;
  update t_notes set status = 'cleared', cleared_at = now() where trip_id = e and status <> 'cleared';
  get diagnostics v_notes = row_count;
  update t_reports set void = true where trip_id = e and not coalesce(void, false);
  update day_reviews set items = '{}'::jsonb, done_at = null, reviewed_at = null, updated_at = now() where trip_id = e;
  update solver_stop_settings ss set shot_status = null, shot_value = null, shot_at = null
    from stops s where s.id = ss.stop_id and s.trip_id = e and ss.shot_status is not null;
  v_tz := solver_trip_tz(e);
  v_today := (now() at time zone v_tz)::date;
  select count(*) into v_ahead from stops s join days d on d.id = s.day_id
    join solver_stop_settings ss on ss.stop_id = s.id and ss.tier is not null
   where d.trip_id = e and d.date = v_today;
  return jsonb_build_object('trip_id', e, 'tz', v_tz, 'today', v_today, 'local_time', to_char(now() at time zone v_tz, 'HH24:MI'),
    'rated_stops_today', v_ahead, 'weather_rows', v_wx, 'notes_cleared', v_notes, 'sync', v_sync);
end $function$;
