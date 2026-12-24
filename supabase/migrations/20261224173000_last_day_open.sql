-- Backlog #60 (Phil, 24 Dec 2026: "Yes" to turning it on for every trip). T's own run of a trip stays open until its
-- last trip day is over (local midnight), so Re-plan works for the rest of that day. The trial's switch
-- (20261224165000, run config last_day_open) is gone: it holds for every trip.
do $do$
declare d text; o text := E'     and not (rr.config ? ''last_day_open'' and rr.night + 1 >= rr.nights and '; n text := E'     and not (rr.night + 1 >= rr.nights and ';
begin
  d := pg_get_functiondef('public.replay_run_tick()'::regprocedure);
  if (length(d) - length(replace(d, o, ''))) / length(o) <> 1 then raise exception 'replay_run_tick: anchor not found once'; end if;
  execute replace(d, o, n);
end $do$;
update replay_runs set config = config - 'last_day_open' where config ? 'last_day_open';
