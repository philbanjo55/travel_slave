-- Day check judges a stop by its whole stay (Phil, 4 Dec 2026: "Yes put it in", after a test on Teton Live 16 Nov - 3 Dec:
-- 16 of 57 stops of 3+ hours turn from hidden to out (the ski outings that cleared partway), 4 of 332 shorter ones;
-- misjudged 26 -> 24, too hopeful 12 -> 8, too gloomy 14 -> 16). Checks only: nothing in T reads t_day_checks.
-- The per-rule table (old / a / b / c) stays at the best-moment hour. Undo: the definition in 20261203040000_t_checkup_fixes.sql.
CREATE OR REPLACE FUNCTION public.t_day_check(p_trip uuid, p_date date)
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'public'
AS $function$
declare v_tz text; v_lat double precision; v_lng double precision; v_hours jsonb; v_visits jsonb; v_miss jsonb;
        v_sum text; v_rules jsonb; v_clear int; v_day int; v_first text; v_last text; v_n int; v_m int; v_exp float8;
begin
  select coalesce(t.timezone, 'UTC') into v_tz from trips t where t.id = p_trip;
  select avg(s.lat), avg(s.lng) into v_lat, v_lng from stops s where s.trip_id = p_trip and s.lat is not null;
  if v_tz is null or v_lat is null then return null; end if;

  -- Daylight hours: what the truth said, and the nearby cameras.
  with hrs as (
    select g.hr from generate_series(((p_date + time '05:00') at time zone v_tz), ((p_date + time '19:00') at time zone v_tz), interval '1 hour') g(hr)
     where (select sp.altitude from sun_position(g.hr, v_lat, v_lng) sp) > 0
  ), cams as (
    select f.captured_at hr, count(*) filter (where f.hills_visible) clear, count(*) n
      from webcam_frames f join webcam_cameras c on c.code = f.camera_code
     where c.active and abs(c.lat - v_lat) < 0.45 and abs(c.lng - v_lng) < 0.65
       and f.captured_at >= (p_date::timestamp at time zone v_tz) - interval '1 hour'
       and f.captured_at < ((p_date + 1)::timestamp at time zone v_tz)
       and f.hills_visible is not null and not coalesce(f.stale, false)
       and coalesce(f.label, '') not in ('dark', 'camera_problem')
     group by 1
  )
  select jsonb_agg(jsonb_build_object('at', to_char(h.hr at time zone v_tz, 'HH24:MI'),
           'hidden', coalesce((tt->>'a')::int, (select o.hidden from replay_hidden_truth o where o.trip_id = p_trip and o.hr = h.hr limit 1)),
           'cams_clear', c.clear, 'cams', c.n, 'rules', tt) order by h.hr)
    into v_hours
    from hrs h left join cams c on c.hr = h.hr
    cross join lateral (select t_truth(p_trip, h.hr, v_lat, v_lng) tt) z;
  select count(*) filter (where (x->>'hidden')::int = 0), count(*) filter (where x->>'hidden' is not null),
         min(x->>'at') filter (where (x->>'hidden')::int = 0), max(x->>'at') filter (where (x->>'hidden')::int = 0)
    into v_clear, v_day, v_first, v_last
    from jsonb_array_elements(coalesce(v_hours, '[]')) x;

  -- T's plans for the day: the newest evening plan, morning re-plan, and its "your day".
  with runs as (
    select distinct on (p.note) r.id, p.rank, p.note, p.visits
      from solver_runs r join solver_plans p on p.run_id = r.id
     where r.trip_id = p_trip and r.plan_date = p_date
       and coalesce(r.stats->>'planner', r.stats->>'variant') = 'T'
       and p.note in ('T: evening plan', 'T: morning re-plan', 'T: morning re-plan (cameras)', 'T: re-plan now', 'T: your day')
     order by p.note, r.created_at desc
  ), vis as (
    select r.note, v->>'name' name, (v->>'stop_id')::uuid sid, (v->>'start')::timestamptz st, coalesce((v->>'peaks')::float8, (v->>'chance')::float8, (v->>'p_good')::float8) pg, (v->>'value')::float8 val,
           coalesce((v->>'peak_at')::timestamptz, (v->>'start')::timestamptz) pk,
           -- end of the stay (4 Dec 2026): the plan's own end, else start + the stop's length (your-day rows)
           coalesce(nullif((v->>'end')::timestamptz, (v->>'start')::timestamptz),
                    (v->>'start')::timestamptz + make_interval(mins => coalesce((select s.duration_minutes from stops s where s.id = (v->>'stop_id')::uuid), 30))) en,
           coalesce((select i.fog_wanted from solver_stop_inputs i where i.stop_id = (v->>'stop_id')::uuid), false) fog
      from runs r cross join jsonb_array_elements(r.visits) v
     where (v ? 'p_good' or v ? 'chance' or v ? 'peaks') and (v->>'value') is not null
       -- only stops T expected in daylight (visible = good shot applies there; blue hour depends on light too)
       and (select sp.altitude from sun_position(coalesce((v->>'peak_at')::timestamptz, (v->>'start')::timestamptz), v_lat, v_lng) sp) > 0
  ), j as (
    -- Judged at the time T expected the stop at its best (peak_at), on the nearest hourly report.
    -- Fog shots (fog_wanted) want the hills in cloud: their "hidden" is a good outcome (4 Nov 2026).
    select vis.*, date_trunc('hour', vis.pk + interval '30 minutes') hr,
           (select case when vis.fog then 1 - o.hidden else o.hidden end from replay_hidden_truth o
             where o.trip_id = p_trip and o.hr = date_trunc('hour', vis.pk + interval '30 minutes') limit 1) hidden
      from vis
  ), k as (
    -- The same stop under the four rules of t_truth (5 Nov 2026), fog shots reversed the same way.
    select j.*, (select jsonb_build_object(
                   'old', case when j.fog then 1 - (t->>'old')::int else (t->>'old')::int end,
                   'a', case when j.fog then 1 - (t->>'a')::int else (t->>'a')::int end,
                   'b', case when j.fog then 1 - (t->>'b')::int else (t->>'b')::int end,
                   'c', case when j.fog then 1 - (t->>'c')::int else (t->>'c')::int end,
                   'b_cam', t->>'b_cam')
                  from (select t_truth(p_trip, j.hr, coalesce(s.lat, v_lat), coalesce(s.lng, v_lng)) t from stops s where s.id = j.sid
                        union all select t_truth(p_trip, j.hr, v_lat, v_lng) where j.sid is null) x) tr
      from j
  ), w as (
    -- Whole stay (Phil, 4 Dec 2026: a ski that clears halfway counts): every daylight hour from the start to the end of
    -- the stay (rounded to the nearest hour, the best-moment hour always in), by the same camera-majority rule at the
    -- stop's spot; out if the peaks showed in any of them. Fog shots keep the best-moment hour (fog is wanted then).
    select k.*, (select case when count(z.h) = 0 then null when min(z.h) = 0 then 0 else 1 end
                   from (select coalesce((tt->>'a')::int, (select o.hidden from replay_hidden_truth o where o.trip_id = p_trip and o.hr = g.hr limit 1)) h
                           from generate_series(date_trunc('hour', k.st + interval '30 minutes'), date_trunc('hour', k.en + interval '30 minutes'), interval '1 hour') g(hr)
                           cross join lateral (select t_truth(p_trip, g.hr, coalesce(s.lat, v_lat), coalesce(s.lng, v_lng)) tt
                                                 from (select 1) one left join stops s on s.id = k.sid) y
                          where g.hr = k.hr or (select sp.altitude from sun_position(g.hr, v_lat, v_lng) sp) > 0) z) stay_hidden
      from k
  )
  -- 3 Dec 2026: judged by the camera majority (t_truth 'a', what live T plans on), else the old rule; symmetric bands
  -- (said <= 30% and out = too gloomy, >= 70% and hidden = too hopeful); 'expect' = the misses a perfectly
  -- calibrated T would still have on these stops (a 70% call is hidden 3 times in 10).
  , m as (select w.*, coalesce((tr->>'a')::int, hidden) jh_peak,
                case when w.fog then coalesce((tr->>'a')::int, hidden) else coalesce(stay_hidden, (tr->>'a')::int, hidden) end jh
             from w)
  select jsonb_agg(jsonb_build_object('plan', replace(note, 'T: ', ''), 'stop', name, 'at', to_char(st at time zone v_tz, 'HH24:MI'), 'fog_shot', fog,
                                      'end', to_char(en at time zone v_tz, 'HH24:MI'),
                                      'said', round(pg::numeric, 2), 'value', round(val::numeric, 2), 'hidden', jh, 'hidden_best_moment', jh_peak, 'hidden_old', hidden,
                                      'miss', case when jh = 0 and pg <= 0.3 then 'too gloomy' when jh = 1 and pg >= 0.7 then 'too hopeful' end,
                                      'rules', tr)
                   order by note, st),
         count(*) filter (where jh is not null),
         count(*) filter (where (jh = 0 and pg <= 0.3) or (jh = 1 and pg >= 0.7)),
         sum(case when jh is null then 0 when pg <= 0.3 then pg when pg >= 0.7 then 1 - pg else 0 end)
    into v_visits, v_n, v_m, v_exp
    from m;
  -- Misses per truth rule over the stops each rule could judge.
  select jsonb_object_agg(r, jsonb_build_object('checked', n, 'misses', m, 'too_gloomy', g, 'too_hopeful', hh)) into v_rules
    from (select r, count(*) filter (where (x->'rules'->>r) is not null) n,
                 count(*) filter (where ((x->'rules'->>r)::int = 0 and (x->>'said')::float8 <= 0.3) or ((x->'rules'->>r)::int = 1 and (x->>'said')::float8 >= 0.7)) m,
                 count(*) filter (where (x->'rules'->>r)::int = 0 and (x->>'said')::float8 <= 0.3) g,
                 count(*) filter (where (x->'rules'->>r)::int = 1 and (x->>'said')::float8 >= 0.7) hh
            from jsonb_array_elements(coalesce(v_visits, '[]')) x cross join unnest(array['old', 'a', 'b', 'c']) r group by r) z;
  select jsonb_agg(x) into v_miss from jsonb_array_elements(coalesce(v_visits, '[]')) x where x->>'miss' is not null;

  v_sum := case when coalesce(v_day, 0) = 0 then 'No truth for this day yet.'
                when v_clear = 0 then format('Peaks hidden all %s daylight hours.', v_day)
                when v_clear = v_day then format('Peaks visible all %s daylight hours.', v_day)
                else format('Peaks visible %s of %s daylight hours (%s-%s).', v_clear, v_day, v_first, v_last) end
           || case when coalesce(v_n, 0) = 0 then ' No T plan to check.'
                   else format(' T: %s of %s planned stops misjudged (a well-judged T would miss about %s)', v_m, v_n, round(coalesce(v_exp, 0)::numeric, 1))
                        || coalesce(': ' || (select string_agg(format('%s %s %s said %s%%', x->>'plan', x->>'stop', x->>'at', round(100 * (x->>'said')::numeric))
                                                                 || case when (x->>'fog_shot')::boolean then case x->>'miss' when 'too gloomy' then ', fog came (fog shot)' else ', no fog (fog shot)' end
                                                                         when x->>'miss' = 'too gloomy' then ', peaks out' else ', peaks hidden' end, '; ')
                                               from jsonb_array_elements(v_miss) x), '') || '.' end
           || coalesce(format(' Misses by rule: now %s, majority %s, nearest camera %s, any camera %s.',
                              v_rules->'old'->>'misses', v_rules->'a'->>'misses', v_rules->'b'->>'misses', v_rules->'c'->>'misses'), '');

  insert into t_day_checks (trip_id, plan_date, made_at, summary, misses, checked, detail)
  values (p_trip, p_date, now(), v_sum, coalesce(v_m, 0), coalesce(v_n, 0),
          jsonb_build_object('hours', v_hours, 'visits', v_visits, 'rules', v_rules, 'judge', 'majority, whole stay', 'bands', '30/70', 'expect', round(coalesce(v_exp, 0)::numeric, 2)))
  on conflict (trip_id, plan_date) do update set made_at = excluded.made_at, summary = excluded.summary,
         misses = excluded.misses, checked = excluded.checked, detail = excluded.detail;
  return jsonb_build_object('summary', v_sum, 'misses', v_miss, 'rules', v_rules, 'expect', round(coalesce(v_exp, 0)::numeric, 2));
end $function$;
