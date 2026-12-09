-- Overcast cap LIVE in T on every trip (16 Dec 2026, Phil: yes; backlog #30; planner version BT winner, BS contender).
-- Run config ofl_cap 0.05: a forecast member whose own cloud is >= 95% has its peaks-out chance capped at 5% (hidden
-- floored at 0.95), forecast builds and the hours before a dawn / camera / now look only (the look's own odds and the truth
-- are left alone). Builds carry it as lead + replay_ofl_lead(config) = 20480 + 5 x 2621440 (replay_run_tick already adds it,
-- 20261213170000). Tested on the lab lane: Tetons 76 weeks tie, 24-scenario gauntlet pass, Faroes 31 periods tie.
--
-- 1. The live lead base also carries it, so the daytime refresh builds (replay_live_refresh_tick), the rest-of-trip drafts'
--    forecast days (solver-replay SUN_LIVE + OFL_LIVE) and the app readers (t_day_sky, t_stop_curve, t_weather_grid) all
--    find the capped builds. Without ofl_cap in a config replay_ofl_lead() is 0: every base unchanged.
CREATE OR REPLACE FUNCTION public.replay_live_lead_base(c jsonb)
 RETURNS integer
 LANGUAGE sql
 IMMUTABLE
 SET search_path TO 'public'
AS $function$
  select case when coalesce((c ->> 'calsun')::boolean, false) then 10 else 0 end + case when coalesce((c ->> 'wx')::boolean, false) then 20 else 0 end
       + case when coalesce((c ->> 'learn')::boolean, false) then 40 else 0 end + case when coalesce((c ->> 'fog')::boolean, false) then 80 else 0 end
       + case when coalesce((c ->> 'sun')::boolean, false) then 320 else 0 end + case when coalesce((c ->> 'vfit')::boolean, false) then 640 else 0 end
       + case when coalesce((c ->> 'nopk')::boolean, false) then 1280 else 0 end + case when coalesce((c ->> 'cons')::boolean, false) then 2560 else 0 end
       + case when coalesce((c ->> 'sbfix')::boolean, false) then 5120 else 0 end + case when coalesce((c ->> 'blue')::boolean, false) then 10240 else 0 end
       + case when coalesce((c ->> 'layers')::boolean, false) then 40960 else 0 end + case when coalesce((c ->> 'runs')::boolean, false) then 81920 else 0 end
       + case when coalesce((c ->> 'slay')::boolean, false) then 163840 else 0 end + case when coalesce((c ->> 'svis')::boolean, false) then 327680 else 0 end
       + case when coalesce((c ->> 'ideal')::boolean, false) then 655360 else 0 end + case when coalesce((c ->> 'ideal_strong')::boolean, false) then 1310720 else 0 end
       + case when coalesce((c ->> 'ideal')::boolean, false) then coalesce((c ->> 'ideal_set')::int, 0) * 2621440 else 0 end
       + case (c ->> 'light_tb') when 'big' then 167772160 when 'all' then 335544320 else 0 end
       + case when coalesce((c ->> 'copyfix')::boolean, false) then 671088640 else 0 end
       + case when coalesce((c ->> 'look_margin')::boolean, false) then 83886080 else 0 end
       + replay_ofl_lead(c - 'draft')
$function$;

-- 2. Version registry: BT winner, BS contender.
update planner_versions set status = 'contender', updated_at = now() where letter = 'BS';
insert into planner_versions (letter, name, kind, settings, built_on, code, status, note)
values ('BT', 'BS + overcast cap (a weather source that says 95% cloud or more gives the peaks at most a 5% chance)', 'mrmc',
        '{"ofl_cap": 0.05}'::jsonb, 'BS', 'solver-replay (claude/ofl-cap-live) + 20261216180000', 'winner',
        'Phil OK 16 Dec 2026. Lab: Tetons 76 weeks tie, gauntlet 24 scenarios pass, Faroes 31 periods tie (3 checkers), grey-day chance honest. Undo: planner_t_all with version BS and ofl_cap removed')
on conflict (letter) do nothing;

-- 3. Every trip and every running live T run (planner_t_autoadd copies Teton Live's config, so new trips get it too).
select planner_t_all('{"ofl_cap": 0.05, "version": "BT"}'::jsonb, array[]::text[]);

-- Undo: select planner_t_all('{"version": "BS"}'::jsonb, array['ofl_cap']); BS back to winner (BT contender).

-- Applied 16 Dec 2026 ~18:30 UTC (solver-replay sha f85d0358 deployed first). Switch-over trap, done by hand the same minute:
-- a Re-plan now / camera re-plan of the day already running reads that day's forecast build at the NEW lead, and the
-- evening build was made at the old one ('replay builds missing', 2 requests failed). Made the capped forecast builds for
-- 16 Dec on every live trip (replay_build(day, 'forecast', 1019767701)) and for Faroes Live's 17-19 Dec; a lead change
-- mid-day needs the same (or wait for the next evening plan).
