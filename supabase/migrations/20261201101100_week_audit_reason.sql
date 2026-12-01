-- App walk-through X3 (1 Dec 2026): the flight day said "Left out for bigger shots: Swan Lake (B), Teton Park Road
-- (A)" although both need skis and the skis go back Wednesday. The app could not know why a place is out of T's week,
-- so t_week_audit now gives a reason per missing place (read only; T's plans are not touched):
--   why 'gear'  = the place needs the rented gear (planner_t_trips.config.gear.stops, matched by place name) and the
--                 gear window is over (gear.to, trip time), so no day left can hold it;
--   why 'room'  = a GOD / S place no remaining day of T's week holds;
--   why 'lower' = an A / B / C place T left out (lowest rating first).
-- gear_to = the gear return ('YYYY-MM-DD HH:MM', trip time) on every place that needs the gear, so the app can say
-- "needs skis, back Wed" on a day after the return. Same 'missing' list as before (place, tier, your_days), plus these.
CREATE OR REPLACE FUNCTION public.t_week_audit(p_trip uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v_today date := (now() at time zone solver_trip_tz(p_trip))::date;
        v_now_local timestamp := (now() at time zone solver_trip_tz(p_trip));
        v_gear jsonb; v_gear_to timestamp; v_missing jsonb;
begin
  select c.config -> 'gear' into v_gear from planner_t_trips c where c.trip_id = p_trip;
  begin
    v_gear_to := ((v_gear -> 'to' ->> 'date') || ' ' || coalesce(v_gear -> 'to' ->> 'time', '23:59'))::timestamp;
  exception when others then v_gear_to := null;
  end;
  with planned as materialized (
    select distinct lower(trim(v ->> 'name')) nm, i.star_vantage_id star, sv.subject_id subj, sv.lat, sv.lng
      from days d
      cross join lateral (select p.visits from solver_runs sr join solver_plans p on p.run_id = sr.id and p.rank = 1
                           where sr.trip_id = p_trip and sr.stats ->> 'planner' = 'T' and sr.stats ->> 'kind' = 'day'
                             and sr.stats -> 'days' -> 0 ->> 'trip_date' = d.date::text
                           order by coalesce((sr.stats -> 'days' -> 0 ->> 'light_only')::boolean, false), sr.created_at desc
                           limit 1) x
      cross join lateral jsonb_array_elements(x.visits) v
      left join solver_stop_inputs i on i.stop_id = (v ->> 'stop_id')::uuid
      left join scout_vantages sv on sv.id = i.star_vantage_id
     where d.trip_id = p_trip and d.date >= v_today and (v ->> 'start')::timestamptz > now()
  ), gear_names as materialized (
    select distinct lower(trim(s.name)) nm from stops s
     where s.trip_id = p_trip and v_gear is not null
       and s.id::text in (select jsonb_array_elements_text(coalesce(v_gear -> 'stops', '[]'::jsonb)))
  ), want as (
    select lower(trim(s.name)) nm, min(s.name) as name, min(ss.tier) as tier, jsonb_agg(distinct d.date order by d.date) as days,
           (array_agg(ss.star_vantage_id))[1] star
      from stops s join days d on d.id = s.day_id join solver_stop_inputs ss on ss.stop_id = s.id
     where s.trip_id = p_trip and d.date >= v_today and ss.tier is not null
       and ss.shot_status is distinct from 'nailed' and ss.star_vantage_id is not null
       and not coalesce(s.time_locked, false)
       and not exists (select 1 from stops s2 join solver_stop_inputs n2 on n2.stop_id = s2.id
                        where s2.trip_id = p_trip and lower(trim(s2.name)) = lower(trim(s.name)) and n2.shot_status = 'nailed')
     group by lower(trim(s.name))
  )
  select coalesce(jsonb_agg(jsonb_build_object(
           'place', w.name, 'tier', w.tier, 'your_days', w.days,
           'why', case when g.nm is not null and v_gear_to is not null and v_gear_to <= v_now_local then 'gear'
                       when w.tier in ('GOD', 'S') then 'room' else 'lower' end,
           'gear_to', case when g.nm is not null and v_gear_to is not null then to_char(v_gear_to, 'YYYY-MM-DD HH24:MI') end)
         order by w.name), '[]'::jsonb)
    into v_missing
    from want w left join scout_vantages wv on wv.id = w.star
    left join gear_names g on g.nm = w.nm
   where not exists (select 1 from planned p
                      where p.nm = w.nm or p.star = w.star
                         or (p.subj is not null and p.subj = wv.subject_id
                             and sqrt(power((p.lat - wv.lat) * 111, 2) + power((p.lng - wv.lng) * 111 * cos(radians(wv.lat)), 2)) <= 1.5));
  return jsonb_build_object('ok', jsonb_array_length(v_missing) = 0, 'missing', v_missing, 'today', v_today, 'at', now());
end $function$;
grant execute on function public.t_week_audit(uuid) to anon, authenticated;
