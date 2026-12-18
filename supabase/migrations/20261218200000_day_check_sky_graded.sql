-- #51 (Phil, 18 Dec 2026): the day check grades a fine-in-cloud stop on T's cloud forecast (the number the app shows),
-- not T's own value for the stop; and t_day_sky never reads a forecast made after the plan (hindsight on past days after
-- the 16 Dec lead change). T unchanged. Undo: docs/tests/day_check_sky_before_20261218.sql; old rows in t_day_checks_before_20261218.

CREATE OR REPLACE FUNCTION public.t_day_sky(p_trip uuid, p_date date, p_stop uuid DEFAULT NULL::uuid, p_before timestamp with time zone DEFAULT NULL::timestamp with time zone)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v_base int; v_plan record; v_kinds text[]; v_week boolean; v_b record; v_stop uuid; r jsonb; v_cut timestamptz; v_series int[];
begin
  select replay_live_lead_base(t.config) into v_base from planner_t_trips t where t.trip_id = p_trip;
  select null::uuid id, null::text kind, null::timestamptz created_at, null::bigint lead into v_b;   -- assigned, so 'v_b.id is null' works when no plan is found

  select x.id, x.created_at, coalesce(x.params ->> 'step', x.stats ->> 'step') step into v_plan
    from solver_runs x
   where x.trip_id = p_trip and x.plan_date = p_date
     and x.stats ->> 'planner' = 'T' and x.stats ->> 'kind' = 'day'
     and coalesce((x.stats -> 'days' -> 0 ->> 'light_only')::boolean, false) = false
     and (p_before is null or x.created_at <= p_before)
   order by x.created_at desc, x.id limit 1;
  v_kinds := case v_plan.step when 'morning' then array['morning', 'morningf'] when 'early' then array['early', 'earlyf']
                              when 'now' then array['now', 'nowf'] else array['forecast'] end;
  v_week := coalesce(v_plan.step in ('week', 'night'), false);
  -- never a forecast made after the plan (or after p_before when no plan): #51, 18 Dec 2026
  v_cut := coalesce(v_plan.created_at, p_before);

  if v_plan.id is not null then
    select b.id, b.kind, b.created_at, b.lead into v_b
      from replay_builds b join replay_days d on d.id = b.replay_day_id
     where d.trip_id = p_trip and d.replay_date = p_date and b.kind = any(v_kinds)
       and (v_base is null or b.lead between v_base and v_base + 9)
       and b.created_at <= v_plan.created_at
       and exists (select 1 from replay_scores_c c where c.build_id = b.id and c.h is not null)
     order by b.created_at desc, b.lead, b.id limit 1;
  end if;
  -- #51 (18 Dec 2026): a plan made on an older forecast series (the live lead base changes with T's build switches, e.g.
  -- the overcast cap on 16 Dec) reads the newest build of its kinds made by then in one of T's own series (the bases of
  -- this trip's publishing runs; lab lanes' own series left out), ties to the higher lead. Before this the lookup fell
  -- through to the newest build of the day at any lead with no time limit: a later camera build (hindsight).
  if v_b.id is null and v_plan.id is not null then
    select array_agg(distinct replay_live_lead_base(x.config)) into v_series
      from replay_runs x where x.trip_id = p_trip and x.config ->> 'publish' = 'true';
    select b.id, b.kind, b.created_at, b.lead into v_b
      from replay_builds b join replay_days d on d.id = b.replay_day_id
     where d.trip_id = p_trip and d.replay_date = p_date and b.kind = any(v_kinds)
       and (b.lead / 10) * 10 = any(coalesce(v_series, array[]::int[]))
       and b.created_at <= v_plan.created_at
       and exists (select 1 from replay_scores_c c where c.build_id = b.id and c.h is not null)
     order by b.created_at desc, b.lead desc, b.id limit 1;
  end if;
  if v_b.id is null then
    select b.id, b.kind, b.created_at, b.lead into v_b
      from replay_builds b join replay_days d on d.id = b.replay_day_id
     where d.trip_id = p_trip and d.replay_date = p_date
       and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf')
       and (v_base is null or b.lead between v_base and v_base + 9)
       and (v_cut is null or b.created_at <= v_cut)
       and exists (select 1 from replay_scores_c c where c.build_id = b.id and c.h is not null)
     order by b.created_at desc, b.lead, b.id limit 1;
  end if;
  if v_b.id is null then   -- nothing at the live lead (e.g. a day planned before the lead changed): the newest of any lead, made by the cut
    select b.id, b.kind, b.created_at, b.lead into v_b
      from replay_builds b join replay_days d on d.id = b.replay_day_id
     where d.trip_id = p_trip and d.replay_date = p_date
       and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf')
       and (v_cut is null or b.created_at <= v_cut)
       and exists (select 1 from replay_scores_c c where c.build_id = b.id and c.h is not null)
     order by b.created_at desc, b.lead, b.id limit 1;
  end if;
  if v_b.id is null then return null; end if;

  if p_stop is not null then
    select c.stop_id into v_stop from replay_scores_c c where c.build_id = v_b.id and c.stop_id = p_stop and c.h is not null limit 1;
  end if;
  if v_stop is null then
    select c.stop_id into v_stop from replay_scores_c c
     where c.build_id = v_b.id and c.h is not null order by array_length(c.offs, 1) desc, c.stop_id limit 1;
  end if;

  with cand as (   -- the plan's build first, then the live builds before it (for the slots before a look)
    select b.id, b.created_at, b.lead from replay_builds b join replay_days d on d.id = b.replay_day_id
     where d.trip_id = p_trip and d.replay_date = p_date
       and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf')
       and (b.id = v_b.id or (b.lead between (v_b.lead / 10) * 10 and (v_b.lead / 10) * 10 + 9 and b.created_at < v_b.created_at))
  ), sl as (
    select distinct on (t) t, o, n, k from (
      select c.t0 + c.offs[i] * interval '15 minutes' t, cand.id = v_b.id own, cand.created_at ca, cand.lead, cand.id bid,
             round(100 * case when v_week and mm.m <> 51
                              then (select avg(1 - c.h[i][1 + (q * mm.m) / 51] / 250.0) from generate_series(0, 50) q)
                              else (select avg(1 - c.h[i][j] / 250.0) from generate_series(1, mm.m) j) end) o,
             (select sum((c.h[i][j] <= 125)::int) from generate_series(1, mm.m) j) n,
             mm.m k
        from cand
        join replay_scores_c c on c.build_id = cand.id and c.stop_id = v_stop and c.h is not null
        cross join lateral generate_subscripts(c.offs, 1) i
        cross join lateral (select array_length(c.h, 2) m) mm) z
     order by t, own desc, ca desc, lead, bid
  )
  select jsonb_build_object('kind', v_b.kind, 'made', v_b.created_at, 'build', v_b.id, 'lead', v_b.lead, 'stop', v_stop,
                            'plan', v_plan.id, 'weighting', case when v_week then 'week' else 'plain' end,
                            'of', coalesce(max(sl.k), 0),
                            'slots', coalesce(jsonb_agg(jsonb_build_object('t', sl.t, 'out', sl.o, 'n', sl.n, 'of', sl.k) order by sl.t), '[]'::jsonb))
    into r from sl;
  return r;
end $function$
;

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
    select distinct on (p.note) r.id, p.rank, p.note, p.visits, r.created_at,
           exists (select 1 from jsonb_array_elements(p.visits) q where q ? 'peaks') plan_peaks
      from solver_runs r join solver_plans p on p.run_id = r.id
     where r.trip_id = p_trip and r.plan_date = p_date
       and coalesce(r.stats->>'planner', r.stats->>'variant') = 'T'
       and p.note in ('T: evening plan', 'T: morning re-plan', 'T: morning re-plan (cameras)', 'T: re-plan now', 'T: your day')
     order by p.note, r.created_at desc
  ), vis0 as (
    select r.created_at ca, r.plan_peaks, (v ? 'peaks') hp,
           r.note, v->>'name' name, (v->>'stop_id')::uuid sid, (v->>'start')::timestamptz st, coalesce((v->>'peaks')::float8, (v->>'chance')::float8, (v->>'p_good')::float8) pg0, (v->>'value')::float8 val,
           coalesce((v->>'peak_at')::timestamptz, (v->>'start')::timestamptz) pk,
           -- end of the stay (4 Dec 2026): the plan's own end, else start + the stop's length (your-day rows)
           coalesce(nullif((v->>'end')::timestamptz, (v->>'start')::timestamptz),
                    (v->>'start')::timestamptz + make_interval(mins => coalesce((select s.duration_minutes from stops s where s.id = (v->>'stop_id')::uuid), 30))) en,
           coalesce((select i.fog_wanted from solver_stop_inputs i where i.stop_id = (v->>'stop_id')::uuid), false) fog
      from runs r cross join jsonb_array_elements(r.visits) v
     where (v ? 'p_good' or v ? 'chance' or v ? 'peaks') and (v->>'value') is not null
       -- only stops T expected in daylight (visible = good shot applies there; blue hour depends on light too)
       and (select sp.altitude from sun_position(coalesce((v->>'peak_at')::timestamptz, (v->>'start')::timestamptz), v_lat, v_lng) sp) > 0
  ), vis as (
    -- #51 (Phil, 18 Dec 2026: "it's whether or not T predicted that it was going to be cloudier"): a visit with no peaks
    -- number of its own in a plan that gives other stops one (a fine-in-cloud stop) is graded on the number the app shows
    -- for it: T's sky (chance the peaks are out) over the stay from the plan's own build (t_day_sky before the plan was
    -- made), the best daylit 15-min slot from 8 min before the start to the end, else the nearest slot within 31 min
    -- (plannerWords skyOver). No sky = not graded. Fog shots and every other visit: unchanged.
    select vis0.*, case when sw then sk.o else vis0.pg0 end pg, sw sky_graded
      from vis0
      cross join lateral (select vis0.plan_peaks and not vis0.hp and not vis0.fog sw) z
      left join lateral (
        select coalesce(
                 (select max((x->>'out')::float8) / 100 from jsonb_array_elements(d->'slots') x
                   where (x->>'t')::timestamptz between vis0.st - interval '8 minutes' and greatest(vis0.en, vis0.st)
                     and (select sp.altitude from sun_position((x->>'t')::timestamptz + interval '450 seconds', coalesce(s.lat, v_lat), coalesce(s.lng, v_lng)) sp) >= -0.833),
                 (select (x->>'out')::float8 / 100 from jsonb_array_elements(d->'slots') x
                   where abs(extract(epoch from (x->>'t')::timestamptz - vis0.st)) < 31 * 60
                   order by abs(extract(epoch from (x->>'t')::timestamptz - vis0.st)) limit 1)) o
          from (select t_day_sky(p_trip, p_date, vis0.sid, vis0.ca) d) dd left join stops s on s.id = vis0.sid
         where z.sw) sk on true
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
                                      'said', round(pg::numeric, 2), 'said_from', case when sky_graded then 'sky' end, 'value', round(val::numeric, 2), 'hidden', jh, 'hidden_best_moment', jh_peak, 'hidden_old', hidden,
                                      'miss', case when jh = 0 and pg <= 0.3 then 'too gloomy' when jh = 1 and pg >= 0.7 then 'too hopeful' end,
                                      'rules', tr)
                   order by note, st),
         count(*) filter (where jh is not null and pg is not null),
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
end $function$
;
