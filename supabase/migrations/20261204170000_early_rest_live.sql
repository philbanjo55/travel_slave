-- Phil, 4 Dec 2026 ("Yes put it in t"): the dawn and camera re-plans start a rest-of-trip draft right away (run config
-- early_rest, solver-replay 91d75cc7), as a Re-plan tap does, so the later days stop waiting for the next forecast
-- refresh (10:30 AM trip time). Every trip at once (parity). Version BP (winner), BO contender.
-- Undo: select planner_t_all('{"version": "BO"}'::jsonb, array['early_rest']);
update planner_versions set status = 'contender' where letter = 'BO';
insert into planner_versions (letter, name, kind, status, settings, code, built_on)
values ('BP', 'BO + the dawn and camera re-plans re-plan the later days at once (no wait for the next refresh)', (select kind from planner_versions where letter = 'BO'), 'winner',
        '{"copyfix":true,"fc_days":7,"light_tb":"all","tier_first":true,"tier_ladder":true,"fc_live_days":7,"protect_long_big":true,"early_rest":true}'::jsonb,
        'solver-replay 91d75cc7', 'BO');
select planner_t_all('{"early_rest": true, "version": "BP"}'::jsonb, array[]::text[]);
