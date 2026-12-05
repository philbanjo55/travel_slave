-- Back to the 4 Dec Accept (Phil, 5 Dec 2026: "don't add the taggart change yet I don't want it fucking things up"):
-- 20261205020000 kept T-skipped rated stops on their day, but a rolled-back test showed the hotel departure then
-- retimes to the skipped stop (6:01 AM for Taggart, T's first stop 7:45 AM) and a clash on the day. Redo when fixed.
CREATE OR REPLACE FUNCTION public.solver_apply_week(p_trip uuid, p_apply boolean DEFAULT false)
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'public'
AS $function$
declare
  v_tz text := solver_trip_tz(p_trip);
  v_now timestamptz := now();
  v_today date := (now() at time zone solver_trip_tz(p_trip))::date;
  v_visits jsonb := '[]'::jsonb; v_days jsonb := '[]'::jsonb;
  r record; v_run uuid; v_res jsonb; v_add jsonb;
begin
  for r in select d.date from days d where d.trip_id = p_trip and d.date >= v_today order by d.date loop
    select coalesce(jsonb_agg(v order by v ->> 'start'), '[]'::jsonb) into v_add
      from (select p.visits from solver_runs sr join solver_plans p on p.run_id = sr.id and p.rank = 1
             where sr.trip_id = p_trip and sr.stats ->> 'planner' = 'T' and sr.stats ->> 'kind' = 'day'
               and sr.stats -> 'days' -> 0 ->> 'trip_date' = r.date::text
             order by coalesce((sr.stats -> 'days' -> 0 ->> 'light_only')::boolean, false), sr.created_at desc
             limit 1) x,
           jsonb_array_elements(x.visits) v
     where (v ->> 'start')::timestamptz > v_now;
    if jsonb_array_length(v_add) > 0 then
      v_visits := v_visits || v_add;
      v_days := v_days || to_jsonb(r.date);
    end if;
  end loop;
  if jsonb_array_length(v_visits) = 0 then
    return jsonb_build_object('applied', false, 'nothing', true, 'week_days', v_days);
  end if;

  perform set_config('solver.frozen_after', v_now::text, true);
  perform set_config('solver.aside_unplanned', 'on', true);
  if p_apply then
    insert into solver_runs (trip_id, plan_date, params, stats)
    values (p_trip, v_today, jsonb_build_object('planner', 'T', 'week_apply', true, 'tz', v_tz),
            jsonb_build_object('kind', 'week_apply', 'planner', 'T', 'week_days', v_days))
    returning id into v_run;
    insert into solver_plans (run_id, rank, objective, mean, cvar11, visits, note)
    values (v_run, 1, 0, 0, 0, v_visits, 'T: whole week');
    v_res := solver_apply_plan(v_run, 1, true);
  else
    begin
      insert into solver_runs (trip_id, plan_date, params, stats)
      values (p_trip, v_today, jsonb_build_object('planner', 'T', 'week_apply', true, 'tz', v_tz),
              jsonb_build_object('kind', 'week_apply', 'planner', 'T', 'week_days', v_days))
      returning id into v_run;
      insert into solver_plans (run_id, rank, objective, mean, cvar11, visits, note)
      values (v_run, 1, 0, 0, 0, v_visits, 'T: whole week');
      v_res := solver_apply_plan(v_run, 1, false);
      raise exception using errcode = 'U0001', message = 'preview rollback';
    exception when sqlstate 'U0001' then
      v_run := null;
    end;
  end if;
  perform set_config('solver.frozen_after', '', true);
  perform set_config('solver.aside_unplanned', '', true);
  return v_res || jsonb_build_object('week_days', v_days, 'run_id', v_run, 'frozen_after', v_now);
end $function$;
