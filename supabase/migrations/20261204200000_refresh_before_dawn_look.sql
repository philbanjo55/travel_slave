-- 4 Dec 2026 (Phil: "Ok ok for both"): the daytime forecast refresh slots are anchored on the dawn look:
-- the first 20 min before it (45 min for a ~70-download Faroes refresh), then every 3 h (Faroes 6 h) until 19:30.
-- Why: on the real trip the 07:30 slot came just after the 07:25 look, so the later-days re-plan chained after the
-- dawn look (early_rest) read a 3-hour-old download. Today's own dawn plan already reads the fresh morning ECMWF run.
-- Slots: real trip 30 Dec 07:05 10:05 13:05 16:05 19:05 (was 04:30 07:30 10:30 13:30 16:30); Faroes Live Dec 08:11 14:11;
-- real Faroes May 03:18 09:18 15:18. Dry run rolled back: 76 ms a tick. No change to how T decides.
-- Undo: the definition in 20261129160000_refresh_replans_week.sql (04:30 grid; later edits kept, e.g. the 5-min Re-plan wait).

CREATE OR REPLACE FUNCTION public.replay_live_refresh_tick()
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'public', 'extensions'
AS $function$
declare t record; q record; f record; v_tz text; v_now timestamp; v_min int; v_h int; v_req int; v_slot timestamptz; v_day date; v_anchor int;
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
    -- 4 Dec 2026 (Phil: "Ok"): the slots are anchored on today's dawn look, the first one 20 min before it (45 min when a
    -- refresh takes ~70+ downloads, the Faroes), so the later-days re-plan chained right after the dawn look (early_rest)
    -- reads a fresh download; before, the 07:30 slot came just after the real trip's 07:25 look. Slots go on every 3 h
    -- (6 h for the Faroes) until 19:30; no slot before the first one (the 19:30 evening download covers the night).
    -- Fallback without a look time: the old 04:30 grid.
    if v_day between q.start_date and q.start_date + q.nights - 1 and v_min < 1170
       and not exists (select 1 from replay_live_refresh x where x.trip_id = t.trip_id and x.status in ('fetching', 'building')) then
      select count(*) into v_req from replay_live_points(t.trip_id, 'fc') p
        cross join lateral (select distinct w.model from replay_wx_day w where w.point_key = p.point_key and w.model not like '%@%' and w.day < date '2026-06-30') m;
      v_h := case when v_req <= 30 then 180 else 360 end;
      begin
        v_anchor := (extract(epoch from (replay_look_at(t.trip_id, v_now::date) at time zone v_tz) - v_now::date::timestamp) / 60)::int
                    - case when v_req <= 30 then 20 else 45 end;
      exception when others then v_anchor := null;
      end;
      if v_anchor is null or v_anchor < 120 or v_anchor > 720 then v_anchor := 270; end if;
      v_slot := (v_now::date + make_interval(mins => v_anchor + ((greatest(v_min, v_anchor) - v_anchor) / v_h) * v_h)) at time zone v_tz;
      if v_min >= v_anchor and not exists (select 1 from replay_live_refresh x where x.trip_id = t.trip_id and x.slot_at = v_slot)
         -- a Re-plan's own refresh in this slot's time already did the job
         and not exists (select 1 from replay_live_refresh x where x.trip_id = t.trip_id and x.status = 'done' and x.start_day = v_day and x.created_at >= v_slot) then
        -- 29 Nov 2026: the week is re-planned on each scheduled refresh too (before, only overnight or on a tap).
        perform replay_live_refresh_start(t.trip_id, v_slot, v_day, coalesce((q.config ->> 'wx')::boolean, false), false, 'week');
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
end $function$

;
