-- Week audit, second fix (28 Nov 2026): T counts two stops as one place when they shoot the same thing (the same
-- starred shot, or the same subject from stand spots within 1.5 km: Bøur — Evening / West Viewpoint / Panoramic /
-- Bøur Viewpoint are one place to T, so it plans one of them). The audit matched by name only and flagged the others.
-- A place is now covered when the week holds a visit of the same name, the same starred shot, or the same subject
-- from a stand spot within 1.5 km.
create or replace function t_week_audit(p_trip uuid) returns jsonb
language plpgsql stable security definer set search_path to 'public' as $f$
declare v_today date := (now() at time zone solver_trip_tz(p_trip))::date; v_missing jsonb;
begin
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
  ), want as (
    select lower(trim(s.name)) nm, min(s.name) as name, min(ss.tier) as tier, jsonb_agg(distinct d.date order by d.date) as days,
           (array_agg(ss.star_vantage_id))[1] star
      from stops s join days d on d.id = s.day_id join solver_stop_inputs ss on ss.stop_id = s.id
     where s.trip_id = p_trip and d.date >= v_today and ss.tier is not null
       and ss.shot_status is distinct from 'nailed' and ss.star_vantage_id is not null
       and not coalesce(s.time_locked, false)
     group by lower(trim(s.name))
  )
  select coalesce(jsonb_agg(jsonb_build_object('place', w.name, 'tier', w.tier, 'your_days', w.days) order by w.name), '[]'::jsonb)
    into v_missing
    from want w left join scout_vantages wv on wv.id = w.star
   where not exists (select 1 from planned p
                      where p.nm = w.nm or p.star = w.star
                         or (p.subj is not null and p.subj = wv.subject_id
                             and sqrt(power((p.lat - wv.lat) * 111, 2) + power((p.lng - wv.lng) * 111 * cos(radians(wv.lat)), 2)) <= 1.5));
  return jsonb_build_object('ok', jsonb_array_length(v_missing) = 0, 'missing', v_missing, 'today', v_today, 'at', now());
end $f$;
grant execute on function t_week_audit(uuid) to anon, authenticated;
