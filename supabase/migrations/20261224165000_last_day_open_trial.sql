-- Backlog #60 (Phil, 24 Dec 2026: "Build the last-day fix"). Trial: only a run whose own config carries last_day_open.
-- T's own run of a trip was closed (status done) right after the last trip day's early look (about 8:56 AM in the
-- Tetons), and planner_t_replan_mode / planner_t_now need a running run: a Re-plan tap for the rest of that day did
-- nothing and said nothing. The run now stays open until its last trip day is over (local midnight). Nothing else
-- starts meanwhile: its state is already past the last night, so the tick has no step to send.
do $do$
declare d text; o text := E'   where rr.status = ''running''\n     and (select count(*) from replay_run_state s where s.run_id = rr.id and s.night > rr.night'; n text := E'   where rr.status = ''running''\n     and not (rr.config ? ''last_day_open'' and rr.night + 1 >= rr.nights and coalesce((rr.config ->> ''live'')::boolean, false)\n              and coalesce((rr.config ->> ''publish'')::boolean, false) and not coalesce((rr.config ->> ''draft'')::boolean, false)\n              and now() < ((rr.start_date + rr.nights)::timestamp at time zone (select coalesce(t.timezone, ''UTC'') from trips t where t.id = rr.trip_id)))\n     and (select count(*) from replay_run_state s where s.run_id = rr.id and s.night > rr.night';
begin
  d := pg_get_functiondef('public.replay_run_tick()'::regprocedure);
  if (length(d) - length(replace(d, o, ''))) / length(o) <> 1 then raise exception 'replay_run_tick: anchor not found once'; end if;
  execute replace(d, o, n);
end $do$;
