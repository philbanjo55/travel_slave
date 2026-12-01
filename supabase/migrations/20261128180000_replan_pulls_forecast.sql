-- A tap on Re-plan also pulls the newest forecast (Phil, 28 Nov 2026: "this should also happen whenever I do a full
-- replan by clicking the button"). planner_t_replan_one asks for a refresh first; today's re-plan goes ahead at once;
-- the rest-of-trip draft is made straight away (the app shows T planning) but held until the downloads and builds are
-- done (about 2 minutes for one forecast point), then released. Nothing waits when refresh is off for the trip, when
-- the last refresh is under 20 minutes old, or after the evening download. The refresh tick runs every 20 s and moves
-- a refresh's downloads along itself.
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
      update replay_fetch set status = 'done', updated_at = now() where id = r.id;
      n_done := n_done + 1;
    elsif (r.status_code = 429 or r.timed_out or r.error_msg is not null) and r.tries < 6 then
      update replay_fetch set status = 'queued', tries = tries + 1, note = coalesce(r.error_msg, 'http ' || r.status_code), updated_at = now() where id = r.id;
    else
      update replay_fetch set status = 'failed', note = left(coalesce(r.content, r.error_msg, 'http ' || r.status_code), 200), updated_at = now() where id = r.id;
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
end $function$;

CREATE OR REPLACE FUNCTION public.replay_fetchx_tick()
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'public', 'extensions'
AS $function$
declare r record; c jsonb; p record; v_url text; n_done int := 0; n_sent int := 0; m text; ld int; v_pr text; v_gu text; one boolean;
begin
  if not pg_try_advisory_xact_lock(7391002) then return jsonb_build_object('busy', true); end if;
  for r in select f.*, h.status_code, h.content, h.timed_out, h.error_msg
             from replay_fetchx f left join net._http_response h on h.id = f.req_id
            where f.status = 'sent' loop
    if r.status_code is null and coalesce(r.timed_out, false) is false and r.error_msg is null then
      if r.updated_at < now() - interval '10 minutes' then
        update replay_fetchx set status = 'queued', tries = tries + 1, note = 'no response', updated_at = now() where id = r.id;
      end if;
      continue;
    end if;
    if r.status_code = 200 then
      -- 15 Nov 2026: Open-Meteo once answered 200 with 'Unexpected error while streaming data: timeoutReached';
      -- the cast failed every minute and blocked the queue. A body that is not JSON is retried (6 tries), then failed.
      begin
        c := r.content::jsonb;
      exception when others then
        update replay_fetchx set status = case when r.tries < 6 then 'queued' else 'failed' end, tries = tries + 1,
               note = left('bad body: ' || coalesce(r.content, ''), 200), updated_at = now() where id = r.id;
        continue;
      end;
      one := cardinality(r.models) = 1;
      if r.kind = 'era' then
        insert into replay_wx_x (point_key, model, day, precip, gust)
        select r.point_key, 'era5', (t.v #>> '{}')::timestamp::date,
               array_agg((a.v #>> '{}')::real order by t.i), array_agg((b.v #>> '{}')::real order by t.i)
          from jsonb_array_elements(c->'hourly'->'time') with ordinality t(v, i)
          join jsonb_array_elements(c->'hourly'->'precipitation') with ordinality a(v, j) on a.j = t.i
          join jsonb_array_elements(c->'hourly'->'wind_gusts_10m') with ordinality b(v, k) on b.k = t.i
         group by 3 having count(*) = 24
        on conflict (point_key, model, day) do update set precip = excluded.precip, gust = excluded.gust;
      elsif r.kind = 'live' then
        -- The newest run of each model, as replay_fetch 'live' stores the sun.
        foreach m in array r.models loop
          v_pr := 'precipitation' || case when one then '' else '_' || m end;
          v_gu := 'wind_gusts_10m' || case when one then '' else '_' || m end;
          insert into replay_wx_x (point_key, model, day, precip, gust)
          select r.point_key, m || case l.lead when 1 then '' else '@' || l.lead end, x.day, x.pr, x.gu
            from (select (t.v #>> '{}')::timestamp::date as day,
                         array_agg((a.v #>> '{}')::real order by t.i) pr, array_agg((b.v #>> '{}')::real order by t.i) gu
                    from jsonb_array_elements(c->'hourly'->'time') with ordinality t(v, i)
                    left join jsonb_array_elements(c->'hourly'->v_pr) with ordinality a(v, j) on a.j = t.i
                    left join jsonb_array_elements(c->'hourly'->v_gu) with ordinality b(v, k) on b.k = t.i
                   group by 1 having count(*) = 24 and (count(a.v #>> '{}') > 0 or count(b.v #>> '{}') > 0)) x
            join (values (1, 0), (1, 1), (2, 1), (2, 2), (3, 2), (3, 3), (4, 3), (4, 4), (5, 4), (5, 5), (6, 5), (6, 6), (7, 6), (7, 7), (8, 7), (8, 8), (9, 8), (9, 9), (10, 9), (10, 10), (11, 10), (11, 11), (12, 11), (12, 12), (13, 12), (13, 13), (14, 13), (14, 14), (15, 14)) l(lead, off) on x.day = r.start_date + l.off
          on conflict (point_key, model, day) do update set precip = excluded.precip, gust = excluded.gust;
        end loop;
      else
        foreach m in array r.models loop
          for ld in 1..3 loop
            v_pr := 'precipitation_previous_day' || ld || case when one then '' else '_' || m end;
            v_gu := 'wind_gusts_10m_previous_day' || ld || case when one then '' else '_' || m end;
            insert into replay_wx_x (point_key, model, day, precip, gust)
            select r.point_key, m || case when ld = 1 then '' else '@' || ld end, (t.v #>> '{}')::timestamp::date,
                   array_agg((a.v #>> '{}')::real order by t.i), array_agg((b.v #>> '{}')::real order by t.i)
              from jsonb_array_elements(c->'hourly'->'time') with ordinality t(v, i)
              left join jsonb_array_elements(c->'hourly'->v_pr) with ordinality a(v, j) on a.j = t.i
              left join jsonb_array_elements(c->'hourly'->v_gu) with ordinality b(v, k) on b.k = t.i
             group by 3
            having count(*) = 24 and (count(a.v #>> '{}') > 0 or count(b.v #>> '{}') > 0)
            on conflict (point_key, model, day) do update set precip = excluded.precip, gust = excluded.gust;
          end loop;
        end loop;
      end if;
      update replay_fetchx set status = 'done', updated_at = now() where id = r.id;
      n_done := n_done + 1;
    elsif (r.status_code = 429 or r.timed_out or r.error_msg is not null) and r.tries < 6 then
      update replay_fetchx set status = 'queued', tries = tries + 1, note = coalesce(r.error_msg, 'http ' || r.status_code), updated_at = now() where id = r.id;
    else
      update replay_fetchx set status = 'failed', note = left(coalesce(r.content, r.error_msg, 'http ' || r.status_code), 200), updated_at = now() where id = r.id;
    end if;
  end loop;

  for r in select * from replay_fetchx where status = 'queued' order by (kind = 'live') desc, tries, start_date desc, id limit 2 loop
    select * into p from replay_points where point_key = r.point_key;
    v_url := case when r.kind = 'era'
      then 'https://archive-api.open-meteo.com/v1/archive?hourly=precipitation,wind_gusts_10m'
      when r.kind = 'live'
      then 'https://previous-runs-api.open-meteo.com/v1/forecast?hourly=precipitation,wind_gusts_10m&models=' || array_to_string(r.models, ',')
      else 'https://previous-runs-api.open-meteo.com/v1/forecast?hourly='
           || 'precipitation_previous_day1,wind_gusts_10m_previous_day1,precipitation_previous_day2,wind_gusts_10m_previous_day2,'
           || 'precipitation_previous_day3,wind_gusts_10m_previous_day3&models=' || array_to_string(r.models, ',') end
      || '&latitude=' || p.lat || '&longitude=' || p.lng || '&start_date=' || r.start_date || '&end_date=' || r.end_date || '&timezone=UTC';
    update replay_fetchx set req_id = net.http_get(v_url, timeout_milliseconds := 60000), status = 'sent', updated_at = now() where id = r.id;
    n_sent := n_sent + 1;
  end loop;

  if not exists (select 1 from replay_fetchx where status in ('queued', 'sent')) then
    perform cron.unschedule('replay-fetchx');
  end if;
  return jsonb_build_object('parsed', n_done, 'sent', n_sent);
end $function$;

CREATE OR REPLACE FUNCTION public.planner_t_rest(p_trip uuid, p_at timestamp with time zone DEFAULT now(), p_req bigint DEFAULT NULL::bigint)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare v_hold boolean := false; p record; v_tz text; v_today date; v_dates date[]; v_seed jsonb; v_run bigint; v_chain boolean; i int; v_shadow boolean;
begin
  select * into p from planner_t_trips where trip_id = p_trip;
  if p.trip_id is null then return jsonb_build_object('ok', false, 'error', 'T does not plan this trip'); end if;
  v_shadow := coalesce(p.config ->> 'one_pass' = 'shadow', false);
  select coalesce(t.timezone, 'UTC') into v_tz from trips t where t.id = p_trip;
  v_today := (p_at at time zone v_tz)::date;
  v_dates := array(select d.date from days d where d.trip_id = p_trip and d.date >= v_today + 1 order by d.date);
  if coalesce(cardinality(v_dates), 0) = 0 then return jsonb_build_object('ok', true, 'run', null, 'reason', 'no days after today'); end if;
  -- 26 Nov 2026: seed only from a plan for today when today is a day of this trip. A practice round restarted
  -- mid-week (Teton Live, Day 1 = tomorrow) still had the old round's plan for today, and its afternoon
  -- visits (Swan Lake) counted as done, so the new week left them out.
  v_seed := case when exists (select 1 from days d where d.trip_id = p_trip and d.date = v_today)
                 then planner_t_rest_seed(p_trip, v_today, p_at)
                 else jsonb_build_object('plan', null, 'step', null, 'state', '{}'::jsonb, 'seen', '[]'::jsonb, 'n', 0) end;
  update replay_runs set status = 'stopped', updated_at = now()
   where trip_id = p_trip and config ->> 'name' = case when v_shadow then 'op_shadow_T' else 'draft_T' end and status in ('queued', 'running');
  v_chain := coalesce((p.config ->> 'chain_nights')::boolean, false);
  -- A forecast refresh this Re-plan asked for (or a scheduled one) is still downloading: the draft is made now, so the
  -- app shows T planning, and waits (state 'held') until replay_live_refresh_tick releases it (planner_t_rest_release).
  v_hold := not v_shadow and exists (select 1 from replay_live_refresh x where x.trip_id = p_trip and x.status in ('fetching', 'building') and x.created_at > now() - interval '6 minutes');
  insert into replay_runs (trip_id, start_date, trip_dates, nights, config, status)
  values (p_trip, v_dates[1], v_dates, cardinality(v_dates),
          p.config || jsonb_build_object('name', case when v_shadow then 'op_shadow_T' else 'draft_T' end, 'draft', true, 'live', true, 'publish', true,
                                         'fc_days', 0, 'kinds', '["mrmc"]'::jsonb, 'made', now(),
                                         'rest_of', jsonb_build_object('date', v_today, 'at', now(), 'asked', p_at, 'req', p_req,
                                                                        'plan', v_seed -> 'plan', 'step', v_seed -> 'step', 'seeded', v_seed -> 'n'))
            || case when v_chain then jsonb_build_object('chain', true, 'chain_nights', true) else '{}'::jsonb end
            || case when v_shadow then jsonb_build_object('whatif', true) else '{}'::jsonb end,
          case when v_chain or v_hold then 'running' else 'queued' end)
  returning id into v_run;
  -- v53: the past counts through Phil's ticks (solver-replay reads them); today's plan still ahead counts as done.
  insert into replay_run_state (run_id, kind, night, state, sets, status, started_at)
  values (v_run, 'mrmc', 0, v_seed -> 'state', jsonb_build_object('seen', v_seed -> 'seen'),
          case when v_hold then 'held' when v_chain then 'planning' else 'idle' end, case when v_chain and not v_hold then now() end);
  if v_chain then
    -- What the tick does before a run's first night: its days, the light geometry (topped up nightly anyway).
    for i in 1 .. least(3, cardinality(v_dates)) loop
      insert into replay_days (trip_id, replay_date, trip_date) values (p_trip, v_dates[i], v_dates[i]) on conflict do nothing;
    end loop;
    perform solver_fill_light_cache(p_trip, v_dates, 5);
    if not v_hold then perform net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/solver-replay',
      body := jsonb_build_object('run_id', v_run, 'kind', 'mrmc'),
      headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 1000); end if;
  elsif not exists (select 1 from cron.job where jobname = 'replay-run') then
    perform cron.schedule('replay-run', '20 seconds', 'set statement_timeout = ''10min''; select public.replay_run_tick();');
  end if;
  return jsonb_build_object('ok', true, 'run', v_run, 'seeded', v_seed -> 'n', 'from', v_seed -> 'step', 'chain', v_chain, 'shadow', v_shadow, 'held', v_hold);
end $function$;

CREATE OR REPLACE FUNCTION public.planner_t_replan_one(p_trip uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare m jsonb; r jsonb; w jsonb; v_wait boolean;
begin
  m := planner_t_replan_mode(p_trip);
  if not coalesce((m ->> 'ok')::boolean, false) then return m; end if;
  -- The newest forecast for the later days first (Phil, 28 Nov 2026: "this should also happen whenever I do a full
  -- replan by clicking the button"): today's re-plan goes ahead at once, the rest of the trip waits for it.
  v_wait := replay_live_refresh_request(p_trip, case when m ->> 'mode' = 'today' then null else 'week' end);
  if m ->> 'mode' = 'today' then
    r := planner_t_now(p_trip);
    if not coalesce((r ->> 'ok')::boolean, false) then
      w := planner_t_replan(p_trip);
      return jsonb_build_object('ok', coalesce((w ->> 'ok')::boolean, false), 'mode', 'rest', 'week', w, 'now_error', r ->> 'error');
    end if;
    if not coalesce((m ->> 'one_pass')::boolean, false) then w := planner_t_replan(p_trip); end if;
    return jsonb_build_object('ok', true, 'mode', 'today', 'now', r, 'week', w, 'one_pass', (m -> 'one_pass'));
  end if;
  -- Tomorrow on: with a refresh under way the week is planned when it is done (replay_live_refresh_tick).
  if v_wait then
    return jsonb_build_object('ok', true, 'mode', 'rest', 'week', jsonb_build_object('ok', true, 'run', null, 'waiting', 'forecast', 'since', now()));
  end if;
  w := planner_t_replan(p_trip);
  return jsonb_build_object('ok', coalesce((w ->> 'ok')::boolean, false), 'mode', 'rest', 'week', w);
end $function$;

alter table public.replay_live_refresh add column if not exists on_demand boolean not null default false;
alter table public.replay_live_refresh add column if not exists after text;

-- Queue one refresh: the newest run again for p_day onward, as background rows.
create or replace function public.replay_live_refresh_start(p_trip uuid, p_slot timestamptz, p_day date, p_wx boolean, p_on_demand boolean default false, p_after text default null)
 returns void language plpgsql set search_path to 'public', 'extensions' as $f$
begin
  insert into replay_fetch (kind, point_key, model, start_date, end_date, bg)
  select 'live', p.point_key, m.model, p_day, p_day + 14, true
    from replay_live_points(p_trip, 'fc') p
    cross join lateral (select distinct w.model from replay_wx_day w where w.point_key = p.point_key and w.model not like '%@%' and w.day < date '2026-06-30') m
  on conflict (kind, model, point_key, start_date) do update
    set status = 'queued', tries = 0, bg = true, end_date = excluded.end_date, note = null, updated_at = now()
    where replay_fetch.bg and replay_fetch.status in ('done', 'error');
  if p_wx then
    update replay_fetchx x set status = 'queued', tries = 0, note = null, updated_at = now()
     where x.kind = 'live' and x.bg and x.status in ('done', 'error') and x.start_date = p_day
       and x.point_key in (select p.point_key from replay_live_points(p_trip, 'fc') p);
    insert into replay_fetchx (kind, point_key, models, start_date, end_date, bg)
    select 'live', p.point_key,
           array(select distinct w.model from replay_wx_day w where w.point_key = p.point_key and w.model not like '%@%' and w.day < date '2026-06-30' order by 1),
           p_day, p_day + 14, true
      from replay_live_points(p_trip, 'fc') p
     where not exists (select 1 from replay_fetchx x where x.kind = 'live' and x.point_key = p.point_key and x.start_date = p_day)
    on conflict do nothing;
  end if;
  insert into replay_live_refresh (trip_id, slot_at, start_day, status, on_demand, after) values (p_trip, p_slot, p_day, 'fetching', p_on_demand, p_after);
end $f$;

-- A Re-plan asks for the newest forecast. True = a refresh is under way (just started, or already running) and the
-- rest of the trip should wait for it. False = nothing to wait for: refresh off for the trip, tomorrow is not a trip
-- day, the evening download already holds tomorrow, or the last refresh is under 20 minutes old (the same model runs).
create or replace function public.replay_live_refresh_request(p_trip uuid, p_after text default null)
 returns boolean language plpgsql security definer set search_path to 'public', 'extensions' as $f$
declare t record; q record; v_tz text; v_day date;
begin
  select * into t from planner_t_trips p where p.trip_id = p_trip;
  if t.trip_id is null or not coalesce((t.config ->> 'refresh')::boolean, false) then return false; end if;
  if exists (select 1 from replay_live_refresh x where x.trip_id = p_trip and x.status in ('fetching', 'building') and x.created_at > now() - interval '6 minutes') then
    if p_after is not null then update replay_live_refresh set after = p_after where trip_id = p_trip and status in ('fetching', 'building'); end if;
    return true;
  end if;
  select x.* into q from replay_runs x
   where x.trip_id = p_trip and x.status = 'running' and coalesce((x.config ->> 'live')::boolean, false)
     and coalesce((x.config ->> 'publish')::boolean, false) and not coalesce((x.config ->> 'draft')::boolean, false) and x.config ->> 'lane' is null
   order by x.id desc limit 1;
  if q.id is null then return false; end if;
  select coalesce(tr.timezone, 'UTC') into v_tz from trips tr where tr.id = p_trip;
  v_day := (now() at time zone v_tz)::date + 1;
  if v_day not between q.start_date and q.start_date + q.nights - 1 then return false; end if;
  if exists (select 1 from replay_live_refresh x where x.trip_id = p_trip and x.status = 'done' and x.start_day = v_day and x.updated_at > now() - interval '20 minutes') then return false; end if;
  -- The evening download already made tomorrow's rows (not background ones): they are the newest there is to plan on.
  if exists (select 1 from replay_fetch f where f.kind = 'live' and f.start_date = v_day and not f.bg
              and f.point_key in (select p.point_key from replay_live_points(p_trip, 'fc') p)) then return false; end if;
  perform replay_live_refresh_start(p_trip, date_trunc('second', now()), v_day, coalesce((q.config ->> 'wx')::boolean, false), true, p_after);
  if not exists (select 1 from cron.job where jobname = 'replay-fetch') then
    perform cron.schedule('replay-fetch', '0-6,8-59 * * * *', 'select public.replay_fetch_tick();');
  end if;
  if coalesce((q.config ->> 'wx')::boolean, false) and not exists (select 1 from cron.job where jobname = 'replay-fetchx') then
    perform cron.schedule('replay-fetchx', '0-6,8-59 * * * *', 'select public.replay_fetchx_tick();');
  end if;
  return true;
exception when others then
  -- A Re-plan never fails because the refresh could not start.
  insert into app_logs (level, message, data) values ('warn', 'replay_live_refresh_request', jsonb_build_object('trip', p_trip, 'error', sqlerrm));
  return false;
end $f$;

-- Start the rest-of-trip drafts that waited for a refresh (planner_t_rest state 'held').
create or replace function public.planner_t_rest_release(p_trip uuid) returns integer language plpgsql security definer set search_path to 'public', 'extensions' as $f$
declare x record; n int := 0;
begin
  for x in select r.id, r.config from replay_runs r join replay_run_state s on s.run_id = r.id
            where r.trip_id = p_trip and r.status = 'running' and s.status = 'held' loop
    update replay_runs set config = jsonb_set(config, '{rest_of,at}', to_jsonb(now())), updated_at = now() where id = x.id;
    if coalesce((x.config ->> 'chain')::boolean, false) then
      update replay_run_state set status = 'planning', started_at = now(), updated_at = now() where run_id = x.id and status = 'held';
      perform net.http_post(url := 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/solver-replay',
        body := jsonb_build_object('run_id', x.id, 'kind', 'mrmc'),
        headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 1000);
    else
      update replay_run_state set status = 'idle', updated_at = now() where run_id = x.id and status = 'held';
    end if;
    n := n + 1;
  end loop;
  return n;
end $f$;

create or replace function public.replay_live_refresh_tick() returns jsonb language plpgsql set search_path to 'public', 'extensions' as $f$
declare t record; q record; f record; v_tz text; v_now timestamp; v_min int; v_h int; v_req int; v_slot timestamptz; v_day date;
  v_base int; v_maxk int; k int; v_d date; v_did bigint; v_all boolean; v_end text; n_started int := 0; n_built int := 0; n_rel int := 0;
  v_t0 timestamptz := clock_timestamp();
begin
  if not pg_try_advisory_xact_lock(7391003) then return jsonb_build_object('busy', true); end if;
  -- Downloads of a refresh go at this tick's pace (every 20 s, 3 at a time), not the once-a-minute cron's.
  -- (Each download tick unschedules its own cron job when nothing is left, and fails if that job is not there: so only
  -- with rows waiting, and with the job in place.)
  if exists (select 1 from replay_live_refresh x where x.status = 'fetching') and extract(minute from now())::int <> 7 then
    begin
      if exists (select 1 from replay_fetch where status in ('queued', 'sent')) then
        if not exists (select 1 from cron.job where jobname = 'replay-fetch') then
          perform cron.schedule('replay-fetch', '0-6,8-59 * * * *', 'select public.replay_fetch_tick();');
        end if;
        perform replay_fetch_tick();
      end if;
      if exists (select 1 from replay_fetchx where status in ('queued', 'sent')) then
        if not exists (select 1 from cron.job where jobname = 'replay-fetchx') then
          perform cron.schedule('replay-fetchx', '0-6,8-59 * * * *', 'select public.replay_fetchx_tick();');
        end if;
        perform replay_fetchx_tick();
      end if;
    exception when others then
      insert into app_logs (level, message, data) values ('warn', 'replay_live_refresh_tick: downloads', jsonb_build_object('error', sqlerrm));
    end;
  end if;
  for t in select p.trip_id, p.config from planner_t_trips p where coalesce((p.config ->> 'refresh')::boolean, false) loop
    select x.* into q from replay_runs x
     where x.trip_id = t.trip_id and x.status = 'running' and coalesce((x.config ->> 'live')::boolean, false)
       and coalesce((x.config ->> 'publish')::boolean, false) and not coalesce((x.config ->> 'draft')::boolean, false)
       and x.config ->> 'lane' is null
     order by x.id desc limit 1;
    continue when q.id is null;
    select coalesce(tr.timezone, 'UTC') into v_tz from trips tr where tr.id = t.trip_id;
    v_now := now() at time zone v_tz;
    v_day := v_now::date + 1;
    -- A scheduled refresh: tomorrow must be a trip day, the time between 04:30 and 19:30, and nothing of this trip in flight.
    v_min := extract(hour from v_now)::int * 60 + extract(minute from v_now)::int;
    if v_day between q.start_date and q.start_date + q.nights - 1 and v_min >= 270 and v_min < 1170
       and not exists (select 1 from replay_live_refresh x where x.trip_id = t.trip_id and x.status in ('fetching', 'building')) then
      select count(*) into v_req from replay_live_points(t.trip_id, 'fc') p
        cross join lateral (select distinct w.model from replay_wx_day w where w.point_key = p.point_key and w.model not like '%@%' and w.day < date '2026-06-30') m;
      v_h := case when v_req <= 30 then 180 else 360 end;
      v_slot := (v_now::date + make_interval(mins => 270 + ((v_min - 270) / v_h) * v_h)) at time zone v_tz;
      if not exists (select 1 from replay_live_refresh x where x.trip_id = t.trip_id and x.slot_at = v_slot)
         -- a Re-plan's own refresh in this slot's time already did the job
         and not exists (select 1 from replay_live_refresh x where x.trip_id = t.trip_id and x.status = 'done' and x.start_day = v_day and x.created_at >= v_slot) then
        perform replay_live_refresh_start(t.trip_id, v_slot, v_day, coalesce((q.config ->> 'wx')::boolean, false));
        if not exists (select 1 from cron.job where jobname = 'replay-fetch') then
          perform cron.schedule('replay-fetch', '0-6,8-59 * * * *', 'select public.replay_fetch_tick();');
        end if;
        if coalesce((q.config ->> 'wx')::boolean, false) and not exists (select 1 from cron.job where jobname = 'replay-fetchx') then
          perform cron.schedule('replay-fetchx', '0-6,8-59 * * * *', 'select public.replay_fetchx_tick();');
        end if;
        n_started := n_started + 1;
      end if;
    end if;
    -- Refreshes in flight.
    for f in select * from replay_live_refresh x where x.trip_id = t.trip_id and x.status in ('fetching', 'building') order by x.slot_at loop
      v_end := null;
      if f.status = 'fetching' then
        if exists (select 1 from replay_fetch x where x.kind = 'live' and x.start_date = f.start_day and x.status in ('queued', 'sent')
                      and x.point_key in (select p.point_key from replay_live_points(t.trip_id, 'fc') p))
           or exists (select 1 from replay_fetchx x where x.kind = 'live' and x.start_date = f.start_day and x.status in ('queued', 'sent')
                      and x.point_key in (select p.point_key from replay_live_points(t.trip_id, 'fc') p)) then
          -- A Re-plan waits 5 minutes at most; a scheduled refresh has 90.
          if (f.on_demand and f.created_at < now() - interval '5 minutes') or f.created_at < now() - interval '90 minutes' then
            update replay_live_refresh set status = 'error', note = 'downloads not done in time', updated_at = now() where trip_id = f.trip_id and slot_at = f.slot_at;
            v_end := 'error';
          else
            continue;
          end if;
        elsif not exists (select 1 from replay_fetch x where x.kind = 'live' and x.start_date = f.start_day and x.bg
                        and x.point_key in (select p.point_key from replay_live_points(t.trip_id, 'fc') p)) then
          -- The evening download took these rows over (19:30): the evening plan makes the builds itself.
          update replay_live_refresh set status = 'done', note = 'taken over by the evening download', updated_at = now() where trip_id = f.trip_id and slot_at = f.slot_at;
          v_end := 'done';
        else
          update replay_live_refresh set status = 'building', updated_at = now() where trip_id = f.trip_id and slot_at = f.slot_at;
        end if;
      end if;
      if v_end is null then
        v_base := replay_live_lead_base(q.config);
        v_maxk := least(greatest(coalesce((t.config ->> 'fc_live_days')::int, 3), 1), 7);
        v_all := true;
        for k in 1 .. v_maxk loop
          v_d := f.start_day + k - 1;
          exit when v_d > q.start_date + q.nights - 1;
          insert into replay_days (trip_id, replay_date, trip_date) values (t.trip_id, v_d, q.trip_dates[v_d - q.start_date + 1]) on conflict do nothing;
          select id into v_did from replay_days where trip_id = t.trip_id and replay_date = v_d;
          continue when exists (select 1 from replay_builds b where b.replay_day_id = v_did and b.kind = 'forecast' and b.lead = k + v_base and b.created_at >= f.created_at);
          if clock_timestamp() - v_t0 > interval '40 seconds' then v_all := false; exit; end if;
          begin
            perform replay_build(v_did, 'forecast', k + v_base);
            n_built := n_built + 1;
            update replay_live_refresh set built = built + 1, updated_at = now() where trip_id = f.trip_id and slot_at = f.slot_at;
          exception when others then
            -- No forecast at this lead for that day (a model run that does not reach it): the days before it stand.
            update replay_live_refresh set note = left(coalesce(note || ' | ', '') || 'lead ' || k || ': ' || sqlerrm, 500), updated_at = now() where trip_id = f.trip_id and slot_at = f.slot_at;
            exit;
          end;
        end loop;
        if v_all then
          update replay_live_refresh set status = 'done', updated_at = now() where trip_id = f.trip_id and slot_at = f.slot_at and status = 'building';
          v_end := 'done';
        end if;
      end if;
      -- Done (or given up): a "tomorrow on" Re-plan that waited is planned now.
      if v_end is not null and f.after = 'week' then perform planner_t_replan(t.trip_id); end if;
    end loop;
    -- Nothing in flight any more: the rest-of-trip drafts that waited start.
    if not exists (select 1 from replay_live_refresh x where x.trip_id = t.trip_id and x.status in ('fetching', 'building')) then
      n_rel := n_rel + planner_t_rest_release(t.trip_id);
    end if;
  end loop;
  -- A draft held for a trip whose refresh was switched off meanwhile, or held too long: never left waiting.
  for t in select distinct r.trip_id from replay_runs r join replay_run_state s on s.run_id = r.id
            where r.status = 'running' and s.status = 'held' and s.updated_at < now() - interval '6 minutes' loop
    n_rel := n_rel + planner_t_rest_release(t.trip_id);
  end loop;
  return jsonb_build_object('started', n_started, 'built', n_built, 'released', n_rel);
end $f$;

revoke all on function public.replay_live_refresh_start(uuid, timestamptz, date, boolean, boolean, text) from public, anon, authenticated;
revoke all on function public.replay_live_refresh_request(uuid, text) from public, anon, authenticated;
revoke all on function public.planner_t_rest_release(uuid) from public, anon, authenticated;

select cron.schedule('replay-live-refresh', '20 seconds', $c$set statement_timeout = '4min'; select public.replay_live_refresh_tick();$c$);
