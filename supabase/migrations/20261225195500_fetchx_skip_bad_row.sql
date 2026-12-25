-- Backlog #67 (Phil, 25 Dec 2026: "run the guard", then "Do it"). One download row with no models or no point row has
-- no address; replay_fetchx_tick built a null URL for it and failed on every tick, which stopped the whole extra-weather
-- queue and, behind it, every trip's forecast refresh (25 Dec, 3:40 AM to 11:48 AM ET). Such a row now fails by itself
-- and the tick goes on. Before-definition: docs/tests/replay_fetchx_tick_before_20261225.sql.
do $do$
declare d text; a text := E'    select * into p from replay_points where point_key = r.point_key;\n';
  b text := E'    -- #67 (25 Dec 2026): no models or no point row = no address; the row fails here instead of stopping the queue\n'
         || E'    if p.point_key is null or (r.kind <> ''era'' and coalesce(cardinality(r.models), 0) = 0) then\n'
         || E'      update replay_fetchx set status = ''failed'', note = ''no models or no point row'', updated_at = now() where id = r.id;\n'
         || E'      continue;\n'
         || E'    end if;\n';
begin
  d := pg_get_functiondef('public.replay_fetchx_tick()'::regprocedure);
  if position('#67 (25 Dec 2026)' in d) > 0 then return; end if;
  if (length(d) - length(replace(d, a, ''))) / length(a) <> 1 then raise exception 'replay_fetchx_tick: anchor not found once'; end if;
  execute replace(d, a, a || b);
end $do$;
