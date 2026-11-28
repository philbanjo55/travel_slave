-- Daytime forecast refresh for live T trips (Phil, 28 Nov 2026: "Start these"; tracker teton-fresh-forecast-replan).
-- Off unless planner_t_trips.config.refresh is true. With no refresh rows (bg false everywhere) replay_run_tick and
-- replay_live_queue behave as before, except that a live night's forecast builds must be made after its own 19:30
-- download (they always were: the evening plan is what made them).
alter table public.replay_fetch add column if not exists bg boolean not null default false;
alter table public.replay_fetchx add column if not exists bg boolean not null default false;
create table if not exists public.replay_live_refresh (
  trip_id uuid not null, slot_at timestamptz not null, start_day date not null, status text not null default 'fetching',
  built integer not null default 0, note text, created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
  primary key (trip_id, slot_at));

CREATE OR REPLACE FUNCTION public.replay_run_tick()
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'public', 'extensions'
AS $function$
declare v_fresh timestamptz; r record; v_day bigint; i int; v_started int := 0; v_built int := 0; v_cleared int := 0; k int; v_l int; v_hz int;
  v_slots int := 6; v_all text[] := array['fc3', 'fc1', 'lt3', 'hs3', 'my']; v_kinds text[];
  v_t0 timestamptz := clock_timestamp();
  v_live boolean; v_tz text; v_d date;
begin
  -- A plan with no answer in 5 minutes: once more, then the run stops with a note.
  update replay_run_state set status = case when note = 'retry' then 'error' else 'idle' end,
         note = case when note = 'retry' then 'no answer from solver-replay' else 'retry' end, updated_at = now()
   where status = 'planning' and started_at < now() - interval '2 minutes';
  update replay_runs rr set status = 'error', note = s.kind || ': ' || s.note, updated_at = now()
    from replay_run_state s where s.run_id = rr.id and s.status = 'error' and rr.status = 'running';
  -- Re-plan now (Phil, 5 Nov 2026): requests queued by planner_t_now. In daylight each waits for this
  -- hour's camera pictures (2 or more labelled, at most 4 min), then gets its own build (look = now) and
  -- goes to solver-replay.
  update planner_t_now set status = 'error', note = 'no answer from the planner', done_at = now()
   where status = 'planning' and planned_at < now() - interval '6 minutes';
  for r in select q.id, q.run_id, q.night, q.replay_date, q.requested_at, q.here, x.trip_id, x.config
             from planner_t_now q join replay_runs x on x.id = q.run_id where q.status = 'queued' order by q.id loop
    -- a sky report ("peaks are out / socked in", Phil's own word for this hour) needs no camera pictures: plan at once (13 Nov 2026)
    continue when now() < r.requested_at + interval '4 minutes' and (r.here ->> 'sky') is null
      and coalesce((select (t_truth(r.trip_id, date_trunc('hour', now()), s.lat, s.lng) ->> 'cams')::int from replay_places p join metar_stations s on s.icao = p.station where p.trip_id = r.trip_id), 0) < 2
      and coalesce((select (t_truth(r.trip_id, date_trunc('hour', now()) - interval '1 hour', s.lat, s.lng) ->> 'cams')::int from replay_places p join metar_stations s on s.icao = p.station where p.trip_id = r.trip_id), 0) >= 1;
    begin
      select id into v_day from replay_days where trip_id = r.trip_id and replay_date = r.replay_date;
      update planner_t_now set status = 'planning', planned_at = now(), build_id = replay_build(v_day,
               case when coalesce((r.config ->> 'morning_fresh')::boolean, false) then 'nowf' else 'now' end,
               1 + case when coalesce((r.config ->> 'wx')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end
                 + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end,
               now())
       where id = r.id;
      perform net.http_post(
        url := replay_fn_url(r.config),
        body := jsonb_build_object('run_id', r.run_id, 'kind', coalesce(r.config -> 'kinds' ->> 0, 'mrmc'), 'now', true, 'night', r.night,
                                   'build_id', (select build_id from planner_t_now where id = r.id), 'req_id', r.id, 'at', now()),
        headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 1000);
    exception when others then
      update planner_t_now set status = 'error', note = left(sqlerrm, 300), done_at = now() where id = r.id;
    end;
  end loop;
  -- All of the run's plans have done the night: on to the next (or the run is done).
  update replay_runs rr set night = rr.night + 1, status = case when rr.night + 1 >= rr.nights then 'done' else 'running' end, updated_at = now()
   where rr.status = 'running'
     and (select count(*) from replay_run_state s where s.run_id = rr.id and s.night > rr.night and s.status = 'idle')
         = coalesce(jsonb_array_length(rr.config -> 'kinds'), cardinality(v_all));
  -- Builds and past-date light geometry before every pending run's next day.
  for r in select t.trip_id, (select min(x.start_date + x.night) from replay_runs x
                               where x.trip_id = t.trip_id and x.status in ('queued', 'running')) lo
             from replay_places t loop
    execute 'del' || 'ete from replay_scores_c s using replay_builds b, replay_days d where s.build_id = b.id and d.id = b.replay_day_id '
         || 'and d.trip_id = $1 and b.created_at < (select pl.fitted_at from replay_places pl where pl.trip_id = $1) '
         || 'and not exists (select 1 from replay_run_days rd join replay_runs x on x.id = rd.run_id where x.trip_id = $1 '
         || 'and coalesce((x.config ->> ''live'')::boolean, false) and rd.realized is null and rd.replay_date between d.replay_date - 2 and d.replay_date)' using r.trip_id, r.lo;
    get diagnostics k = row_count; v_cleared := v_cleared + k;
    execute 'del' || 'ete from replay_builds b using replay_days d where d.id = b.replay_day_id '
         || 'and d.trip_id = $1 and b.created_at < (select pl.fitted_at from replay_places pl where pl.trip_id = $1) '
         || 'and not exists (select 1 from replay_run_days rd join replay_runs x on x.id = rd.run_id where x.trip_id = $1 '
         || 'and coalesce((x.config ->> ''live'')::boolean, false) and rd.realized is null and rd.replay_date between d.replay_date - 2 and d.replay_date)' using r.trip_id, r.lo;
    for v_day in select d.id from replay_days d
                  where d.trip_id = r.trip_id and not d.light_cleared and d.replay_date < date '2026-10-01'
                    and db_size_cached() > 1536::bigint * 1024 * 1024 limit 20 loop
      execute 'del' || 'ete from solver_light_cache c using replay_days d where d.id = $1 and c.local_date = d.replay_date and c.vantage_id in '
           || '(select i.star_vantage_id from solver_stop_inputs i where i.trip_id = d.trip_id and i.star_vantage_id is not null)' using v_day;
      update replay_days set light_cleared = true where id = v_day;
    end loop;
  end loop;
  -- Keep an eye on the database size (Phil): clean up always, start nothing new over 2 GB.
  if db_size_cached() > 2048::bigint * 1024 * 1024 then
    return jsonb_build_object('paused', 'database over 2 GB', 'cleared', v_cleared);
  end if;
  -- Keep 8 runs going (oldest first).
  update replay_runs set status = 'running', updated_at = now()
   where coalesce((config ->> 'live')::boolean, false) and status = 'queued'
      or id in (select id from replay_runs where status = 'queued' and not coalesce((config ->> 'live')::boolean, false) order by id
                 limit greatest(0, v_slots - (select count(*) from replay_runs where status = 'running' and not coalesce((config ->> 'live')::boolean, false))));
  insert into replay_run_state (run_id, kind, night)
  select rr.id, kk, rr.night from replay_runs rr
   cross join lateral unnest(case when rr.config ? 'kinds' then array(select jsonb_array_elements_text(rr.config -> 'kinds')) else v_all end) kk
   where rr.status = 'running'
  on conflict do nothing;
  -- Refit once a place's downloads have all arrived.
  if exists (select 1 from replay_places pl
              where (pl.fitted_at is null or pl.fitted_at < (select max(f.updated_at) from replay_fetch f join replay_points p on p.point_key = f.point_key
                                                             where f.status = 'done' and f.kind <> 'live' and f.start_date < date '2026-06-30' and (p.lat > 55) = replay_trip_north(pl.trip_id)))
                and not exists (select 1 from replay_fetch f join replay_points p on p.point_key = f.point_key
                                 where f.status in ('queued', 'sent') and (p.lat > 55) = replay_trip_north(pl.trip_id))) then
    perform replay_fit_hidden();
    perform replay_fit_morning();
    perform replay_fit_sun();
    update replay_places set fitted_at = now();
  end if;
  -- Runs with nothing in flight and a plan still to do tonight.
  for r in select * from replay_runs x where x.status = 'running'
              and not exists (select 1 from replay_run_state s where s.run_id = x.id and s.status <> 'idle')
              and exists (select 1 from replay_run_state s where s.run_id = x.id and s.night = x.night)
            order by id loop
    exit when clock_timestamp() - v_t0 > interval '60 seconds';
    -- Wait for the place's downloads (the newest runs only if the run uses them).
    continue when exists (select 1 from replay_fetch f join replay_points p on p.point_key = f.point_key
                           where f.status in ('queued', 'sent') and (p.lat > 55) = (select replay_trip_north(r.trip_id))
                             and (f.model not like '%@0' or r.config ->> 'day1_lead' = '0')
                             and not f.bg);  -- a daytime refresh (replay_live_refresh_tick) holds no plan up
    continue when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false)
                  and exists (select 1 from replay_fetchx f join replay_points p on p.point_key = f.point_key
                               where f.kind = 'live' and f.status in ('queued', 'sent') and not f.bg and (p.lat > 55) = (select replay_trip_north(r.trip_id)));
    continue when coalesce((r.config ->> 'calsun')::boolean, false)
                  and exists (select 1 from replay_fit_queue fq where fq.trip_id = r.trip_id and fq.status = 'queued');
    v_live := coalesce((r.config ->> 'live')::boolean, false);
    v_fresh := null;
    if v_live and not coalesce((r.config ->> 'draft')::boolean, false) then
      select coalesce(t.timezone, 'UTC') into v_tz from trips t where t.id = r.trip_id;
      v_d := r.start_date + r.night;
      -- A live night plans on forecast builds made from its own evening download (19:30 the evening before), never on
      -- an older build of the same day and lead left by a daytime refresh.
      v_fresh := ((v_d - 1) + time '19:30') at time zone v_tz;
      continue when now() < ((v_d - 1) + coalesce((r.config ->> 'plan_local')::time, time '20:30')) at time zone v_tz;
      continue when not exists (select 1 from replay_fetch f where f.kind = 'live' and f.start_date = v_d and f.status = 'done'
                                   and (select p.lat > 55 from replay_points p where p.point_key = f.point_key) = (select replay_trip_north(r.trip_id)));
      if exists (select 1 from replay_run_state s where s.run_id = r.id and s.night = r.night
                  and (s.sets -> 'pending' ->> 'night')::int = r.night and s.sets -> 'pending' ->> 'stage' = 'night') then
        continue when not replay_live_morning_ready(r.trip_id, v_d, (r.config ->> 'stagger_min')::int);
        continue when coalesce((r.config ->> 'morning_fresh')::boolean, false)
          and not exists (select 1 from replay_wx_day w where w.model = 'ecmwf_ifs@f' and w.day = v_d
                            and (select p.lat > 55 from replay_points p where p.point_key = w.point_key) = (select replay_trip_north(r.trip_id)));
      end if;
      -- Early look (run config early, 5 Nov 2026): the morning re-plan is saved (stage 'morning') and the
      -- camera re-plan waits for the first pictures after sunrise.
      if coalesce((r.config ->> 'early')::boolean, false)
         and exists (select 1 from replay_run_state s where s.run_id = r.id and s.night = r.night
                      and (s.sets -> 'pending' ->> 'night')::int = r.night and s.sets -> 'pending' ->> 'stage' = 'morning') then
        continue when not replay_live_early_ready(r.trip_id, v_d, (r.config ->> 'stagger_min')::int);
      end if;
    end if;
    v_kinds := case when r.config ? 'kinds' then array(select jsonb_array_elements_text(r.config -> 'kinds')) else v_all end;
    v_hz := case when v_kinds && array['fc3', 'lt3', 'hs3', 'blk', 'imp', 'fm1', 'mc1', 'mr1', 'mrmc'] then least(greatest(coalesce((r.config ->> 'fc_days')::int, 3), 3), 7) - 1 else 0 end;
    begin
      for i in r.night .. least(r.night + v_hz, r.nights - 1) loop
        insert into replay_days (trip_id, replay_date, trip_date) values (r.trip_id, r.start_date + i, r.trip_dates[i + 1])
        on conflict do nothing;
        select id into v_day from replay_days where trip_id = r.trip_id and replay_date = r.start_date + i;
        -- truth_vote (6 Nov 2026): the day judged by the camera vote (truth lead + 5).
        if not v_live and not exists (select 1 from replay_builds where replay_day_id = v_day and kind = 'truth' and lead = case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'truth_vote')::boolean, false) then 5 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) or coalesce((r.config ->> 'nopk_judge')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) or coalesce((r.config ->> 'blue_judge')::boolean, false) then 10240 else 0 end) then
          perform replay_build(v_day, 'truth', greatest(1, case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'truth_vote')::boolean, false) then 5 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) or coalesce((r.config ->> 'nopk_judge')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) or coalesce((r.config ->> 'blue_judge')::boolean, false) then 10240 else 0 end)); v_built := v_built + 1;
        end if;
        v_l := (case when i = r.night and r.config ? 'day1_lead' then (r.config ->> 'day1_lead')::int else i - r.night + 1 end)
             + case when coalesce((r.config ->> 'calsun')::boolean, false) then 10 else 0 end + case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end
             + case when coalesce((r.config ->> 'learn')::boolean, false) then 40 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end;
        if not coalesce((r.config ->> 'draft')::boolean, false) and not exists (select 1 from replay_builds where replay_day_id = v_day and kind = 'forecast' and lead = v_l and (v_fresh is null or created_at >= v_fresh)) then
          perform replay_build(v_day, 'forecast', v_l); v_built := v_built + 1;
        end if;
        -- Worksheet C4 (6 Nov 2026): the plain morning build is only read without morning_fresh.
        if i = r.night and not coalesce((r.config ->> 'draft')::boolean, false) and v_kinds && array['mr1', 'mrmc'] and not coalesce((r.config ->> 'morning_fresh')::boolean, false)
           and (not v_live or replay_live_morning_ready(r.trip_id, r.start_date + i, (r.config ->> 'stagger_min')::int))
           and not exists (select 1 from replay_builds where replay_day_id = v_day and kind = 'morning' and lead = 1 + case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end) then
          perform replay_build(v_day, 'morning', 1 + case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end); v_built := v_built + 1;
        end if;
        if i = r.night and not coalesce((r.config ->> 'draft')::boolean, false) and v_kinds && array['mr1', 'mrmc'] and coalesce((r.config ->> 'morning_fresh')::boolean, false)
           and (not v_live or replay_live_morning_ready(r.trip_id, r.start_date + i, (r.config ->> 'stagger_min')::int))
           and not exists (select 1 from replay_builds where replay_day_id = v_day and kind = 'morningf' and lead = 1 + case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end) then
          perform replay_build(v_day, 'morningf', 1 + case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end); v_built := v_built + 1;
        end if;
        -- Midday re-plan (run config midday, bench only, 4 Nov 2026): the noon look's build.
        if i = r.night and not v_live and not coalesce((r.config ->> 'draft')::boolean, false) and v_kinds && array['mr1', 'mrmc'] and coalesce((r.config ->> 'midday')::boolean, false)
           and not exists (select 1 from replay_builds where replay_day_id = v_day and kind = case when coalesce((r.config ->> 'morning_fresh')::boolean, false) then 'middayf' else 'midday' end
                             and lead = 1 + case when coalesce((r.config ->> 'wx')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end) then
          perform replay_build(v_day, case when coalesce((r.config ->> 'morning_fresh')::boolean, false) then 'middayf' else 'midday' end,
                               1 + case when coalesce((r.config ->> 'wx')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end); v_built := v_built + 1;
        end if;
        -- Early look (run config early, 5 Nov 2026): the first camera pictures after sunrise (live: once they are in).
        if i = r.night and not coalesce((r.config ->> 'draft')::boolean, false) and v_kinds && array['mr1', 'mrmc'] and coalesce((r.config ->> 'early')::boolean, false)
           and (not v_live or replay_live_early_ready(r.trip_id, r.start_date + i, (r.config ->> 'stagger_min')::int))
           and not exists (select 1 from replay_builds where replay_day_id = v_day and kind = case when coalesce((r.config ->> 'morning_fresh')::boolean, false) then 'earlyf' else 'early' end and lead = 1 + case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end) then
          perform replay_build(v_day, case when coalesce((r.config ->> 'morning_fresh')::boolean, false) then 'earlyf' else 'early' end, 1 + case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end); v_built := v_built + 1;
        end if;
        -- Look before you leave (run config predawn, bench only, 5 Nov 2026): sunrise - 2 h.
        if i = r.night and not v_live and not coalesce((r.config ->> 'draft')::boolean, false) and v_kinds && array['mr1', 'mrmc'] and coalesce((r.config ->> 'predawn')::boolean, false)
           and not exists (select 1 from replay_builds where replay_day_id = v_day and kind = case when coalesce((r.config ->> 'morning_fresh')::boolean, false) then 'predawnf' else 'predawn' end and lead = 1 + case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end) then
          perform replay_build(v_day, case when coalesce((r.config ->> 'morning_fresh')::boolean, false) then 'predawnf' else 'predawn' end, 1 + case when coalesce((r.config ->> 'wx')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 20 else 0 end + case when coalesce((r.config ->> 'fog')::boolean, false) then 80 else 0 end + case when coalesce((r.config ->> 'fade')::boolean, false) then 160 else 0 end + case when coalesce((r.config ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((r.config ->> 'vfit')::boolean, false) then 640 else 0 end + case when coalesce((r.config ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((r.config ->> 'cons')::boolean, false) then 2560 else 0 end + case when coalesce((r.config ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((r.config ->> 'blue')::boolean, false) then 10240 else 0 end + case when coalesce((r.config ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((r.config ->> 'runs')::boolean, false) then 81920 else 0 end + case when coalesce((r.config ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((r.config ->> 'svis')::boolean, false) then 327680 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 655360 else 0 end + case when coalesce((r.config ->> 'ideal_strong')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then 1310720 else 0 end + case when coalesce((r.config ->> 'ideal')::boolean, false) and not coalesce((r.config ->> 'draft')::boolean, false) then coalesce((r.config ->> 'ideal_set')::int, 0) * 2621440 else 0 end); v_built := v_built + 1;
        end if;
      end loop;
      if v_kinds && array['blk', 'imp', 'mc1', 'mrmc'] and r.night + coalesce((r.config ->> 'fc_days')::int, 3) <= r.nights - 1 then
        perform solver_fill_light_cache(r.trip_id, array(select (r.start_date + j)::date from generate_series(r.night + coalesce((r.config ->> 'fc_days')::int, 3), r.nights - 1) j), 30);
      end if;
    exception when others then
      update replay_runs set status = 'error', note = left(sqlerrm, 300), updated_at = now() where id = r.id;
      continue;
    end;
    update replay_run_state set status = 'planning', started_at = now(), updated_at = now() where run_id = r.id and night = r.night;
    perform net.http_post(
      url := replay_fn_url(r.config),
      body := jsonb_build_object('run_id', r.id, 'kind', s2.kind),
      headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 1000)
      from replay_run_state s2 where s2.run_id = r.id and s2.night = r.night
       and not coalesce((r.config ->> 'local')::boolean, false);  -- run config local (C6, 9 Nov 2026): tools/bench_local picks the step up
    v_started := v_started + 1;
  end loop;
  -- Live runs: score each planned night once its day's satellite truth is in.
  for r in select x.id, x.trip_id, x.state, x.config, d.night dn, d.kind dk, d.replay_date dd,
                    case when coalesce((x.config ->> 'wx')::boolean, false) then 20 else 0 end tl
             from replay_runs x join replay_run_days d on d.run_id = x.id
            where coalesce((x.config ->> 'live')::boolean, false) and not coalesce((x.config ->> 'draft')::boolean, false) and d.realized is null and d.replay_date < current_date
              and coalesce((x.state ->> ('rs' || d.night || d.kind))::timestamptz, '-infinity') < now() - interval '15 minutes'
              and not exists (select 1 from replay_live_points(x.trip_id, 'sat') sp
                               where exists (select 1 from replay_points rp where rp.point_key = sp.point_key)
                                 and (select count(*) from replay_sat_day sd where sd.point_key = sp.point_key and sd.day in (d.replay_date, d.replay_date + 1)) < 2) loop
    exit when clock_timestamp() - v_t0 > interval '90 seconds';
    select id into v_day from replay_days where trip_id = r.trip_id and replay_date = r.dd;
    begin
      if not exists (select 1 from replay_builds where replay_day_id = v_day and kind = 'truth' and lead = r.tl) then
        perform replay_build(v_day, 'truth', greatest(1, r.tl)); v_built := v_built + 1;
      end if;
    exception when others then
      continue;
    end;
    update replay_runs set state = state || jsonb_build_object('rs' || r.dn || r.dk, now()) where id = r.id;
    perform net.http_post(
      url := replay_fn_url(r.config),
      body := jsonb_build_object('run_id', r.id, 'kind', r.dk, 'night', r.dn, 'rescore', true),
      headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 1000);
  end loop;
  return jsonb_build_object('started', v_started, 'built', v_built, 'cleared', v_cleared);
end $function$;

CREATE OR REPLACE FUNCTION public.replay_live_queue()
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'public', 'extensions'
AS $function$
declare r record; v_tz text; v_d date; n int := 0; nx int := 0; k int; c int;
begin
  for r in select distinct x.trip_id, x.start_date, x.nights, x.night,
                  bool_or(coalesce((x.config ->> 'morning_fresh')::boolean, false)) over (partition by x.trip_id) fresh,
                  bool_or(coalesce((x.config ->> 'wx')::boolean, false)) over (partition by x.trip_id) wx
             from replay_runs x
            where coalesce((x.config ->> 'live')::boolean, false) and x.status in ('queued', 'running') loop
    select coalesce(t.timezone, 'UTC') into v_tz from trips t where t.id = r.trip_id;
    for k in r.night .. r.nights - 1 loop
      v_d := r.start_date + k;
      if now() >= ((v_d - 1) + time '19:30') at time zone v_tz then
        insert into replay_fetch (kind, point_key, model, start_date, end_date)
        select 'live', p.point_key, m.model, v_d, v_d + 14
          from replay_live_points(r.trip_id, 'fc') p
          cross join lateral (select distinct w.model from replay_wx_day w
                               where w.point_key = p.point_key and w.model not like '%@%' and w.day < date '2026-06-30') m
        -- A row left by a daytime refresh (bg) is downloaded again for the evening plan, and the plan waits for it.
        on conflict (kind, model, point_key, start_date) do update
          set status = 'queued', tries = 0, bg = false, end_date = excluded.end_date, note = null, updated_at = now()
          where replay_fetch.bg;
        get diagnostics c = row_count; n := n + c;
        if r.wx then
          update replay_fetchx f set status = 'queued', tries = 0, bg = false, note = null, updated_at = now()
           where f.kind = 'live' and f.bg and f.start_date = v_d and f.point_key in (select p.point_key from replay_live_points(r.trip_id, 'fc') p);
          get diagnostics c = row_count; nx := nx + c;
          insert into replay_fetchx (kind, point_key, models, start_date, end_date)
          select 'live', p.point_key,
                 array(select distinct w.model from replay_wx_day w
                        where w.point_key = p.point_key and w.model not like '%@%' and w.day < date '2026-06-30' order by 1),
                 v_d, v_d + 14
            from replay_live_points(r.trip_id, 'fc') p
           where not exists (select 1 from replay_fetchx f where f.kind = 'live' and f.point_key = p.point_key and f.start_date = v_d)
          on conflict do nothing;
          get diagnostics c = row_count; nx := nx + c;
        end if;
      end if;
      if r.fresh and now() >= v_d + time '07:00' then
        insert into replay_fetch (kind, point_key, model, start_date, end_date)
        select 'run', p.point_key, 'ecmwf_ifs', v_d, v_d + 1 from replay_live_points(r.trip_id, 'fc') p
        on conflict do nothing;
        get diagnostics c = row_count; n := n + c;
      end if;
    end loop;
    -- Fresh airport reports for the morning look (every 10 min, look - 35 to look + 10).
    if now() between replay_look_at(r.trip_id, r.start_date + r.night) - interval '35 minutes'
                 and replay_look_at(r.trip_id, r.start_date + r.night) + interval '10 minutes' then
      insert into skill_probe (req_id, station, kind)
      select net.http_get(url := format('https://aviationweather.gov/api/data/metar?ids=%s&format=json&hours=3', p.station),
                          timeout_milliseconds := 20000), p.station, 'obs'
        from replay_places p
       where p.trip_id = r.trip_id
         and not exists (select 1 from skill_probe s where s.station = p.station and s.kind = 'obs' and s.created_at > now() - interval '9 minutes');
      get diagnostics c = row_count; n := n + c;
    end if;
    for k in 0 .. r.nights - 1 loop
      v_d := r.start_date + k;
      if v_d < current_date - 2 then
        insert into replay_fetch (kind, point_key, model, start_date, end_date)
        select 'sat', p.point_key, 'satellite', v_d, v_d + 1 from replay_live_points(r.trip_id, 'sat') p
         where exists (select 1 from replay_points rp where rp.point_key = p.point_key)
        on conflict do nothing;
        get diagnostics c = row_count; n := n + c;
      end if;
    end loop;
  end loop;
  -- Failed live plans: again, step by step, up to 3 times a night.
  with f as (
    update replay_run_state s
       set status = 'idle', note = 'retry', updated_at = now(),
           sets = coalesce(s.sets, '{}'::jsonb) || jsonb_build_object('live_retries', coalesce((s.sets ->> 'live_retries')::int, 0) + 1)
      from replay_runs x
     where x.id = s.run_id and coalesce((x.config ->> 'live')::boolean, false) and x.status in ('running', 'error')
       and s.status = 'error' and coalesce((s.sets ->> 'live_retries')::int, 0) < 3
    returning s.run_id)
  update replay_runs set status = 'running', note = null, updated_at = now()
   where id in (select run_id from f) and status = 'error';
  if n > 0 and not exists (select 1 from cron.job where jobname = 'replay-fetch') then
    perform cron.schedule('replay-fetch', '0-6,8-59 * * * *', 'select public.replay_fetch_tick();');
  end if;
  if exists (select 1 from replay_runs x where coalesce((x.config ->> 'live')::boolean, false) and x.status in ('queued', 'running'))
     and not exists (select 1 from cron.job where jobname = 'replay-run') then
    perform cron.schedule('replay-run', '20 seconds', 'set statement_timeout = ''10min''; select public.replay_run_tick();');
  end if;
  if nx > 0 and not exists (select 1 from cron.job where jobname = 'replay-fetchx') then
    perform cron.schedule('replay-fetchx', '0-6,8-59 * * * *', 'select public.replay_fetchx_tick();');
  end if;
  return jsonb_build_object('queued', n, 'queued_wx', nx);
end $function$;

-- The switches a live forecast build carries (the same sum replay_run_tick uses for a non-draft run's forecast lead).
create or replace function public.replay_live_lead_base(c jsonb) returns integer language sql immutable set search_path to 'public' as $f$
  select case when coalesce((c ->> 'calsun')::boolean, false) then 10 else 0 end + case when coalesce((c ->> 'wx')::boolean, false) then 20 else 0 end
       + case when coalesce((c ->> 'learn')::boolean, false) then 40 else 0 end + case when coalesce((c ->> 'fog')::boolean, false) then 80 else 0 end
       + case when coalesce((c ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((c ->> 'vfit')::boolean, false) then 640 else 0 end
       + case when coalesce((c ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((c ->> 'cons')::boolean, false) then 2560 else 0 end
       + case when coalesce((c ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((c ->> 'blue')::boolean, false) then 10240 else 0 end
       + case when coalesce((c ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((c ->> 'runs')::boolean, false) then 81920 else 0 end
       + case when coalesce((c ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((c ->> 'svis')::boolean, false) then 327680 else 0 end
       + case when coalesce((c ->> 'ideal')::boolean, false) then 655360 else 0 end + case when coalesce((c ->> 'ideal_strong')::boolean, false) then 1310720 else 0 end
       + case when coalesce((c ->> 'ideal')::boolean, false) then coalesce((c ->> 'ideal_set')::int, 0) * 2621440 else 0 end
$f$;

-- Daytime forecast refresh (Phil, 28 Nov 2026: a daytime re-plan should not use last night's forecast for the later
-- days). For a trip with planner_t_trips.config.refresh on and a live T run on its dates: at 04:30, 07:30, 10:30, 13:30
-- and 16:30 trip time (04:30, 10:30, 16:30 when the trip needs more than 30 downloads) the newest forecast run is
-- downloaded again for tomorrow onward (background rows: no plan waits for them), then forecast builds are made for
-- tomorrow (lead 1) to tomorrow + fc_live_days - 1, which a rest-of-trip draft (fc_live) picks up as the newest.
-- The evening plan is untouched: at 19:30 replay_live_queue downloads again and replay_run_tick builds from that.
create or replace function public.replay_live_refresh_tick() returns jsonb language plpgsql set search_path to 'public', 'extensions' as $f$
declare t record; q record; f record; v_tz text; v_now timestamp; v_min int; v_h int; v_req int; v_slot timestamptz; v_day date;
  v_base int; v_maxk int; k int; v_d date; v_did bigint; v_all boolean; c int; n_started int := 0; n_built int := 0;
  v_t0 timestamptz := clock_timestamp();
begin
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
    -- A new refresh: tomorrow must be a trip day, the time between 04:30 and 19:30, and nothing of this trip in flight.
    v_min := extract(hour from v_now)::int * 60 + extract(minute from v_now)::int;
    if v_day between q.start_date and q.start_date + q.nights - 1 and v_min >= 270 and v_min < 1170
       and not exists (select 1 from replay_live_refresh x where x.trip_id = t.trip_id and x.status in ('fetching', 'building')) then
      select count(*) into v_req from replay_live_points(t.trip_id, 'fc') p
        cross join lateral (select distinct w.model from replay_wx_day w where w.point_key = p.point_key and w.model not like '%@%' and w.day < date '2026-06-30') m;
      v_h := case when v_req <= 30 then 180 else 360 end;
      v_slot := (v_now::date + make_interval(mins => 270 + ((v_min - 270) / v_h) * v_h)) at time zone v_tz;
      if not exists (select 1 from replay_live_refresh x where x.trip_id = t.trip_id and x.slot_at = v_slot) then
        insert into replay_fetch (kind, point_key, model, start_date, end_date, bg)
        select 'live', p.point_key, m.model, v_day, v_day + 14, true
          from replay_live_points(t.trip_id, 'fc') p
          cross join lateral (select distinct w.model from replay_wx_day w where w.point_key = p.point_key and w.model not like '%@%' and w.day < date '2026-06-30') m
        on conflict (kind, model, point_key, start_date) do update
          set status = 'queued', tries = 0, bg = true, end_date = excluded.end_date, note = null, updated_at = now()
          where replay_fetch.bg and replay_fetch.status in ('done', 'error');
        if coalesce((q.config ->> 'wx')::boolean, false) then
          update replay_fetchx x set status = 'queued', tries = 0, note = null, updated_at = now()
           where x.kind = 'live' and x.bg and x.status in ('done', 'error') and x.start_date = v_day
             and x.point_key in (select p.point_key from replay_live_points(t.trip_id, 'fc') p);
          insert into replay_fetchx (kind, point_key, models, start_date, end_date, bg)
          select 'live', p.point_key,
                 array(select distinct w.model from replay_wx_day w where w.point_key = p.point_key and w.model not like '%@%' and w.day < date '2026-06-30' order by 1),
                 v_day, v_day + 14, true
            from replay_live_points(t.trip_id, 'fc') p
           where not exists (select 1 from replay_fetchx x where x.kind = 'live' and x.point_key = p.point_key and x.start_date = v_day)
          on conflict do nothing;
          if not exists (select 1 from cron.job where jobname = 'replay-fetchx') then
            perform cron.schedule('replay-fetchx', '0-6,8-59 * * * *', 'select public.replay_fetchx_tick();');
          end if;
        end if;
        if not exists (select 1 from cron.job where jobname = 'replay-fetch') then
          perform cron.schedule('replay-fetch', '0-6,8-59 * * * *', 'select public.replay_fetch_tick();');
        end if;
        insert into replay_live_refresh (trip_id, slot_at, start_day, status) values (t.trip_id, v_slot, v_day, 'fetching');
        n_started := n_started + 1;
      end if;
    end if;
    -- Refreshes in flight.
    for f in select * from replay_live_refresh x where x.trip_id = t.trip_id and x.status in ('fetching', 'building') order by x.slot_at loop
      if f.status = 'fetching' then
        if exists (select 1 from replay_fetch x where x.kind = 'live' and x.start_date = f.start_day and x.status in ('queued', 'sent')
                      and x.point_key in (select p.point_key from replay_live_points(t.trip_id, 'fc') p))
           or exists (select 1 from replay_fetchx x where x.kind = 'live' and x.start_date = f.start_day and x.status in ('queued', 'sent')
                      and x.point_key in (select p.point_key from replay_live_points(t.trip_id, 'fc') p)) then
          if f.created_at < now() - interval '90 minutes' then
            update replay_live_refresh set status = 'error', note = 'downloads not done after 90 minutes', updated_at = now() where trip_id = f.trip_id and slot_at = f.slot_at;
          end if;
          continue;
        end if;
        -- The evening download took these rows over (19:30): the evening plan makes the builds itself.
        if not exists (select 1 from replay_fetch x where x.kind = 'live' and x.start_date = f.start_day and x.bg
                        and x.point_key in (select p.point_key from replay_live_points(t.trip_id, 'fc') p)) then
          update replay_live_refresh set status = 'done', note = 'taken over by the evening download', updated_at = now() where trip_id = f.trip_id and slot_at = f.slot_at;
          continue;
        end if;
        update replay_live_refresh set status = 'building', updated_at = now() where trip_id = f.trip_id and slot_at = f.slot_at;
      end if;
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
      if v_all then update replay_live_refresh set status = 'done', updated_at = now() where trip_id = f.trip_id and slot_at = f.slot_at and status = 'building'; end if;
    end loop;
  end loop;
  return jsonb_build_object('started', n_started, 'built', n_built);
end $f$;

revoke all on function public.replay_live_refresh_tick() from public, anon, authenticated;
revoke all on function public.replay_live_lead_base(jsonb) from public, anon, authenticated;

select cron.schedule('replay-live-refresh', '* * * * *', $c$set statement_timeout = '4min'; select public.replay_live_refresh_tick();$c$)
 where not exists (select 1 from cron.job where jobname = 'replay-live-refresh');
