-- T check-up fixes 1-4 (Phil, 3 Dec 2026: "Yes"). Checks and weather plumbing only; T's planning is unchanged.
-- 1 t_week_audit: a begun or passed visit of today's plan counts as planned (Snake River 3 Dec, Jenny 1 Dec, barns 2 Dec
--   were flagged 'not in T's week' while T was there).
-- 2 weather_pull_tick resends after 5 min (was 15); hourly-weather-pull skip window 2 h (was 2 h 45 min).
-- 3 t_day_check judges by the camera majority, symmetric 30/70 bands, the peaks-out number where the visit has one,
--   and says how many misses a well-judged T would have.
-- 4 replay_fetch_tick: a retry that worked no longer keeps the 'http 429' note; a live download that fails for good
--   is logged to app_logs.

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
     where d.trip_id = p_trip and d.date >= v_today
       -- 3 Dec 2026: every visit of the day's newest plan counts, begun or passed too (a begun visit read as 'not in T's week')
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
end $function$
;

CREATE OR REPLACE FUNCTION public.weather_pull_tick()
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare q record; v_old boolean;
begin
  if not pg_try_advisory_xact_lock(7391101) then return 0; end if;
  loop
    select * into q from weather_pull_queue
     where (sent_at is null or sent_at < now() - interval '5 minutes')
       and (prio = 0
            or not exists (select 1 from net._http_response r
                            where r.created > now() - interval '20 minutes' and r.content like '%Hourly API request limit%'))
     order by prio, coalesce(sent_at, queued_at) limit 1 for update skip locked;
    if q.day_id is null then return 0; end if;
    -- a mapped stop on the day whose weather is older than 45 min, or than the last send of this row
    v_old := exists (select 1 from stops s where s.day_id = q.day_id and s.lat is not null
                       and coalesce((select max(w.fetched_at) from weather_forecasts w where w.stop_id = s.id), '-infinity')
                           < least(now() - interval '45 minutes', coalesce(q.sent_at, 'infinity')));
    if not v_old then
      delete from weather_pull_queue where day_id = q.day_id;   -- done (by this row's send or by any other pull)
      continue;
    end if;
    if q.tries >= 3 then
      delete from weather_pull_queue where day_id = q.day_id;
      insert into app_logs (level, message, data)
      values ('warning', 'weather_pull_tick gave up', jsonb_build_object('day_id', q.day_id, 'tries', q.tries, 'sent_at', q.sent_at));
      continue;
    end if;
    update weather_pull_queue set sent_at = now(), tries = tries + 1 where day_id = q.day_id;
    perform net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/weather-pull',
                          body := jsonb_build_object('day_id', q.day_id) || q.body,
                          headers := '{"Content-Type":"application/json"}'::jsonb,
                          timeout_milliseconds := 120000);
    return 1;
  end loop;
end $function$
;

CREATE OR REPLACE FUNCTION public.replay_fetch_tick()
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'public', 'extensions'
AS $function$
declare r record; c jsonb; n_done int := 0; n_sent int := 0; v_url text; p record; ld int; v_base text; v_dr text; v_cl text;
begin
  -- One at a time: the refresh tick calls this too (28 Nov 2026).
  if not pg_try_advisory_xact_lock(7391001) then return jsonb_build_object('busy', true); end if;
  -- Collect what came back.
  for r in select f.*, h.status_code, h.content, h.timed_out, h.error_msg
             from replay_fetch f left join net._http_response h on h.id = f.req_id
            where f.status = 'sent' loop
    if r.status_code is null and coalesce(r.timed_out, false) is false and r.error_msg is null then
      if r.updated_at < now() - interval '10 minutes' then
        update replay_fetch set status = 'queued', tries = tries + 1, note = 'no response', updated_at = now() where id = r.id;
      end if;
      continue;
    end if;
    if r.status_code = 200 then
      c := r.content::jsonb;
      if r.kind = 'sat' then
        insert into replay_sat_day (point_key, day, dni)
        select r.point_key, (t.v #>> '{}')::timestamp::date, array_agg((x.v #>> '{}')::real order by t.i)
          from jsonb_array_elements(c->'hourly'->'time') with ordinality t(v, i)
          join jsonb_array_elements(c->'hourly'->'direct_normal_irradiance') with ordinality x(v, j) on x.j = t.i
         group by 2 having count(*) = 24
        on conflict do nothing;
      elsif r.kind = 'live' then
        -- The newest run: lead 1 for UTC D and D+1, lead 2 for D+1 and D+2, ... lead 7 for D+6 and D+7 (28 Nov 2026: 7 days, was 3).
        insert into replay_wx_day (point_key, model, day, dr, cloud)
        select r.point_key, r.model || case l.lead when 1 then '' else '@' || l.lead end, x.day, x.dr, x.cloud
          from (select (t.v #>> '{}')::timestamp::date as day, array_agg((a.v #>> '{}')::real order by t.i) dr, array_agg((b.v #>> '{}')::real order by t.i) cloud
                  from jsonb_array_elements(c->'hourly'->'time') with ordinality t(v, i)
                  join jsonb_array_elements(c->'hourly'->'direct_radiation') with ordinality a(v, j) on a.j = t.i
                  join jsonb_array_elements(c->'hourly'->'cloud_cover') with ordinality b(v, k) on b.k = t.i
                 group by 1 having count(*) = 24 and (count(a.v #>> '{}') > 0 or count(b.v #>> '{}') > 0)) x
          join (values (1, 0), (1, 1), (2, 1), (2, 2), (3, 2), (3, 3), (4, 3), (4, 4), (5, 4), (5, 5), (6, 5), (6, 6), (7, 6), (7, 7), (8, 7), (8, 8), (9, 8), (9, 9), (10, 9), (10, 10), (11, 10), (11, 11), (12, 11), (12, 12), (13, 12), (13, 13), (14, 13), (14, 14), (15, 14)) l(lead, off) on x.day = r.start_date + l.off
        on conflict (point_key, model, day) do update set dr = excluded.dr, cloud = excluded.cloud;
      elsif r.kind = 'lay' then
        -- F5 (8 Nov 2026): cloud layers, day-ahead (lead 1) unless model ends '@0' (newest run).
        v_base := split_part(r.model, '@', 1);
        v_cl := case when r.model like '%@0' then '' else '_previous_day1' end;
        insert into replay_wx_layers (point_key, model, day, low, mid, high)
        select r.point_key, r.model, (t.v #>> '{}')::timestamp::date,
               array_agg((a.v #>> '{}')::real order by t.i), array_agg((b.v #>> '{}')::real order by t.i), array_agg((h.v #>> '{}')::real order by t.i)
          from jsonb_array_elements(c->'hourly'->'time') with ordinality t(v, i)
          join jsonb_array_elements(c->'hourly'->('cloud_cover_low' || v_cl)) with ordinality a(v, j) on a.j = t.i
          join jsonb_array_elements(c->'hourly'->('cloud_cover_mid' || v_cl)) with ordinality b(v, k) on b.k = t.i
          join jsonb_array_elements(c->'hourly'->('cloud_cover_high' || v_cl)) with ordinality h(v, m) on h.m = t.i
         group by 3
        having count(*) = 24 and (count(a.v #>> '{}') > 0 or count(b.v #>> '{}') > 0)
        on conflict (point_key, model, day) do update set low = excluded.low, mid = excluded.mid, high = excluded.high;
      elsif r.kind = 'layr' or (r.kind = 'run' and r.model like '%@lay') then
        -- F5 (8 Nov 2026): one ECMWF run (00 UTC of start_date) with total and layer cloud; the run's
        -- own day as 'x@r0', the next day as 'x@r1' (day-ahead, like the nightly plan).
        insert into replay_wx_layers (point_key, model, day, tot, low, mid, high)
        select r.point_key, split_part(r.model, '@', 1) || '@r' || ((t.v #>> '{}')::timestamp::date - r.start_date),
               (t.v #>> '{}')::timestamp::date,
               array_agg((o.v #>> '{}')::real order by t.i),
               array_agg((a.v #>> '{}')::real order by t.i), array_agg((b.v #>> '{}')::real order by t.i), array_agg((h.v #>> '{}')::real order by t.i)
          from jsonb_array_elements(c->'hourly'->'time') with ordinality t(v, i)
          join jsonb_array_elements(c->'hourly'->'cloud_cover') with ordinality o(v, n) on o.n = t.i
          join jsonb_array_elements(c->'hourly'->'cloud_cover_low') with ordinality a(v, j) on a.j = t.i
          join jsonb_array_elements(c->'hourly'->'cloud_cover_mid') with ordinality b(v, k) on b.k = t.i
          join jsonb_array_elements(c->'hourly'->'cloud_cover_high') with ordinality h(v, m) on h.m = t.i
         where (t.v #>> '{}')::timestamp::date - r.start_date in (0, 1)
         group by 2, 3
        having count(*) = 24 and count(a.v #>> '{}') > 0
        on conflict (point_key, model, day) do update set tot = excluded.tot, low = excluded.low, mid = excluded.mid, high = excluded.high;
      elsif r.kind = 'run' then
        -- One model run (00 UTC of start_date): its first day as 'x@f', its second as 'x@f1'.
        insert into replay_wx_day (point_key, model, day, dr, cloud)
        select r.point_key, split_part(r.model, '@', 1) || case when (t.v #>> '{}')::timestamp::date = r.start_date then '@f' else '@f1' end,
               (t.v #>> '{}')::timestamp::date, array_agg((a.v #>> '{}')::real order by t.i), array_agg((b.v #>> '{}')::real order by t.i)
          from jsonb_array_elements(c->'hourly'->'time') with ordinality t(v, i)
          join jsonb_array_elements(c->'hourly'->'direct_radiation') with ordinality a(v, j) on a.j = t.i
          join jsonb_array_elements(c->'hourly'->'cloud_cover') with ordinality b(v, k) on b.k = t.i
         group by 2, 3
        having count(*) = 24 and (count(a.v #>> '{}') > 0 or count(b.v #>> '{}') > 0)
        on conflict do nothing;
      else
        -- model 'x' = day-ahead (lead 1); 'x@23' = made 2 and 3 days ahead, stored as 'x@2', 'x@3';
        -- 'x@0' = the newest run (no _previous_day suffix).
        v_base := split_part(r.model, '@', 1);
        for ld in select unnest(case when r.model like '%@4567' then array[4, 5, 6, 7] when r.model like '%@23' then array[2, 3] when r.model like '%@0' then array[0] else array[1] end) loop
          v_dr := case when ld = 0 then 'direct_radiation' else 'direct_radiation_previous_day' || ld end;
          v_cl := case when ld = 0 then 'cloud_cover' else 'cloud_cover_previous_day' || ld end;
          insert into replay_wx_day (point_key, model, day, dr, cloud)
          select r.point_key, v_base || case when ld = 1 then '' else '@' || ld end, (t.v #>> '{}')::timestamp::date,
                 array_agg((a.v #>> '{}')::real order by t.i), array_agg((b.v #>> '{}')::real order by t.i)
            from jsonb_array_elements(c->'hourly'->'time') with ordinality t(v, i)
            join jsonb_array_elements(c->'hourly'->v_dr) with ordinality a(v, j) on a.j = t.i
            join jsonb_array_elements(c->'hourly'->v_cl) with ordinality b(v, k) on b.k = t.i
           group by 3
          having count(*) = 24 and (count(a.v #>> '{}') > 0 or count(b.v #>> '{}') > 0)
          on conflict do nothing;
        end loop;
      end if;
      -- 3 Dec 2026: a retry that worked no longer keeps the old 'http 429' note (it read as a failure)
      update replay_fetch set status = 'done', updated_at = now(),
             note = case when note is null then null else format('ok after %s tries (earlier: %s)', tries + 1, note) end
       where id = r.id;
      n_done := n_done + 1;
    elsif (r.status_code = 429 or r.timed_out or r.error_msg is not null) and r.tries < 6 then
      update replay_fetch set status = 'queued', tries = tries + 1, note = coalesce(r.error_msg, 'http ' || r.status_code), updated_at = now() where id = r.id;
    else
      update replay_fetch set status = 'failed', note = left(coalesce(r.content, r.error_msg, 'http ' || r.status_code), 200), updated_at = now() where id = r.id;
      -- 3 Dec 2026: a live forecast download that failed for good is said (the build then used older data without a word)
      if r.kind = 'live' then
        insert into app_logs (level, message, data)
        values ('warning', 'live forecast download failed', jsonb_build_object('id', r.id, 'model', r.model, 'point', r.point_key,
                'start', r.start_date, 'tries', r.tries, 'note', left(coalesce(r.content, r.error_msg, 'http ' || r.status_code), 200)));
      end if;
    end if;
  end loop;

  -- Send the next three (Open-Meteo returns 429 when too many run at once).
  for r in select * from replay_fetch where status = 'queued' order by (kind = 'live' or start_date >= current_date - 7) desc, tries, id limit 3 loop
    select * into p from replay_points where point_key = r.point_key;
    v_url := case when r.kind = 'live'
      then 'https://previous-runs-api.open-meteo.com/v1/forecast?hourly=direct_radiation,cloud_cover&models=' || r.model
      when r.kind = 'layr' or r.model like '%@lay'
      then 'https://single-runs-api.open-meteo.com/v1/forecast?hourly=cloud_cover,cloud_cover_low,cloud_cover_mid,cloud_cover_high&run=' || r.start_date || 'T00:00&models=' || split_part(r.model, '@', 1)
      when r.kind = 'run'
      then 'https://single-runs-api.open-meteo.com/v1/forecast?hourly=direct_radiation,cloud_cover&run=' || r.start_date || 'T00:00&models=' || split_part(r.model, '@', 1)
      when r.kind = 'lay' and r.model like '%@0'
      then 'https://previous-runs-api.open-meteo.com/v1/forecast?hourly=cloud_cover_low,cloud_cover_mid,cloud_cover_high&models=' || split_part(r.model, '@', 1)
      when r.kind = 'lay'
      then 'https://previous-runs-api.open-meteo.com/v1/forecast?hourly=cloud_cover_low_previous_day1,cloud_cover_mid_previous_day1,cloud_cover_high_previous_day1&models=' || r.model
      when r.kind = 'sat'
      then 'https://satellite-api.open-meteo.com/v1/archive?hourly=direct_normal_irradiance'
      when r.model like '%@23'
      then 'https://previous-runs-api.open-meteo.com/v1/forecast?hourly=direct_radiation_previous_day2,cloud_cover_previous_day2,direct_radiation_previous_day3,cloud_cover_previous_day3&models=' || split_part(r.model, '@', 1)
      when r.model like '%@4567'
      then 'https://previous-runs-api.open-meteo.com/v1/forecast?hourly=direct_radiation_previous_day4,cloud_cover_previous_day4,direct_radiation_previous_day5,cloud_cover_previous_day5,direct_radiation_previous_day6,cloud_cover_previous_day6,direct_radiation_previous_day7,cloud_cover_previous_day7&models=' || split_part(r.model, '@', 1)
      when r.model like '%@0'
      then 'https://previous-runs-api.open-meteo.com/v1/forecast?hourly=direct_radiation,cloud_cover&models=' || split_part(r.model, '@', 1)
      else 'https://previous-runs-api.open-meteo.com/v1/forecast?hourly=direct_radiation_previous_day1,cloud_cover_previous_day1&models=' || r.model end
      || '&latitude=' || p.lat || '&longitude=' || p.lng || case when r.kind in ('run', 'layr') then '&forecast_days=2'
                 else '&start_date=' || r.start_date || '&end_date=' || r.end_date end || '&timezone=UTC';
    update replay_fetch set req_id = net.http_get(v_url, timeout_milliseconds := 30000), status = 'sent', updated_at = now() where id = r.id;
    n_sent := n_sent + 1;
  end loop;

  if not exists (select 1 from replay_fetch where status in ('queued', 'sent')) then
    perform cron.unschedule('replay-fetch');
  end if;
  return jsonb_build_object('parsed', n_done, 'sent', n_sent);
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
    select distinct on (p.note) r.id, p.rank, p.note, p.visits
      from solver_runs r join solver_plans p on p.run_id = r.id
     where r.trip_id = p_trip and r.plan_date = p_date
       and coalesce(r.stats->>'planner', r.stats->>'variant') = 'T'
       and p.note in ('T: evening plan', 'T: morning re-plan', 'T: morning re-plan (cameras)', 'T: re-plan now', 'T: your day')
     order by p.note, r.created_at desc
  ), vis as (
    select r.note, v->>'name' name, (v->>'stop_id')::uuid sid, (v->>'start')::timestamptz st, coalesce((v->>'peaks')::float8, (v->>'chance')::float8, (v->>'p_good')::float8) pg, (v->>'value')::float8 val,
           coalesce((v->>'peak_at')::timestamptz, (v->>'start')::timestamptz) pk,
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
  )
  -- 3 Dec 2026: judged by the camera majority (t_truth 'a', what live T plans on), else the old rule; symmetric bands
  -- (said <= 30% and out = too gloomy, >= 70% and hidden = too hopeful); 'expect' = the misses a perfectly
  -- calibrated T would still have on these stops (a 70% call is hidden 3 times in 10).
  , m as (select k.*, coalesce((tr->>'a')::int, hidden) jh from k)
  select jsonb_agg(jsonb_build_object('plan', replace(note, 'T: ', ''), 'stop', name, 'at', to_char(st at time zone v_tz, 'HH24:MI'), 'fog_shot', fog,
                                      'said', round(pg::numeric, 2), 'value', round(val::numeric, 2), 'hidden', jh, 'hidden_old', hidden,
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
          jsonb_build_object('hours', v_hours, 'visits', v_visits, 'rules', v_rules, 'judge', 'majority', 'bands', '30/70', 'expect', round(coalesce(v_exp, 0)::numeric, 2)))
  on conflict (trip_id, plan_date) do update set made_at = excluded.made_at, summary = excluded.summary,
         misses = excluded.misses, checked = excluded.checked, detail = excluded.detail;
  return jsonb_build_object('summary', v_sum, 'misses', v_miss, 'rules', v_rules, 'expect', round(coalesce(v_exp, 0)::numeric, 2));
end $function$;

-- Fix 2b: hourly display pull skips a near day only while its weather is under 2 h old (was 2 h 45 min: a pull that
-- landed after :22 made the next 3-hourly slot skip and the stop weather reached ~6 h old, twice on 3 Dec 2026)
select cron.schedule('hourly-weather-pull', '7 * * * *', $c$
  select public.weather_pull_enqueue(d.id)
    from days d join trips t on t.id = d.trip_id
    cross join lateral (select (now() at time zone coalesce(t.timezone, 'UTC'))::date as today) l
   where d.date between l.today and l.today + 15
     and case when d.date <= l.today + 1 then extract(hour from now() at time zone 'UTC')::int % 3 = 2
              else extract(hour from now() at time zone 'UTC')::int = 11 end
     and t.archived is not true and t.id <> '7e57bed0-0000-4000-8000-000000000004'
     and (t.end_date is null or t.end_date >= l.today)
     and exists (select 1 from stops s where s.day_id = d.id and s.lat is not null
                   and coalesce((select max(w.fetched_at) from weather_forecasts w where w.stop_id = s.id), '-infinity')
                       < now() - case when d.date <= l.today + 1 then interval '2 hours' else interval '20 hours' end)
   order by d.date, d.id;
$c$);
