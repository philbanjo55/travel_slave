-- Moulton barns with a late start (open-list item 6): protect_long_big live on every trip (Phil, 1 Dec 2026: "Yes put it in T").
-- solver-replay (sha e9c4631b) carries the lab's tested code: protect_long_big + the tier_first leave-out penalty / want order.
-- Version BN = BM + protect_long_big (winner); BM contender. Undo: select planner_t_all('{"version": "BM"}'::jsonb, array['protect_long_big']).
select planner_t_all('{"protect_long_big": true, "version": "BN"}'::jsonb);

do $$
declare d text := pg_get_functiondef('planner_t_autoadd'::regproc);
begin
  if position('"version": "BM"}' in d) = 0 then raise exception 'planner_t_autoadd default not found'; end if;
  execute replace(d, '"version": "BM"}', '"protect_long_big": true, "version": "BN"}');
end $$;

update planner_versions set status = 'contender', updated_at = now() where letter = 'BM';
insert into planner_versions (letter, name, kind, settings, built_on, result_config, code, status, note, updated_at)
values ('BN', 'BM + a long GOD / S place with one day left that can hold it is protected like a once-only outing (Moulton barns with a late start)',
        'mrmc', '{"fc_days": 7, "light_tb": "all", "tier_first": true, "tier_ladder": true, "fc_live_days": 7, "protect_long_big": true}'::jsonb,
        'BM', 'pw1_sleep / pw1_plain', 'solver-replay e9c4631b', 'winner',
        '56 winter weeks vs pw0: leave after 9 AM barns planned 33 to 56 weeks, good 22 to 27, all-GOD weeks 22 to 27, GOD +0.09 a week. Normal start GOD 0, S -0.09, good shots +0.18, Jenny Lake unplanned in 8 of 56 weeks. 0 rule breaks.',
        now());
