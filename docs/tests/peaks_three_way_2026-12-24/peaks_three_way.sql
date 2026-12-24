-- #62 (Phil, 24 Dec 2026: "the peaks hidden is too strict ... change that before the trip"; a range with only its
-- tips in cloud "seem fine to me but not perfect"): the Teton cameras answer three ways (out / tips_in_cloud / hidden).
--  * webcam_frames.peaks holds the answer; hills_visible stays the yes/no (true only for 'out'), so every other reader is as before.
--  * t_truth adds 'tips' (true = the vote says the peaks are not out, but the cameras that see them fully hidden, with the
--    airport, are not half of the votes) and 'cams_tips'. Every key it had keeps its meaning.
--  * replay_build: a look that says tips gets odds halfway between a clear look's and a hidden look's (m8 = 3).
-- Pictures read before this have no 'peaks', so past days answer exactly as before.
set local lock_timeout = '4s';
alter table public.webcam_frames add column if not exists peaks text
  check (peaks in ('out', 'tips_in_cloud', 'hidden', 'cannot_judge'));

do $mig$
declare s text; o text;
  procedure_missing text := 'patch anchor not found exactly once: ';
begin
  s := pg_get_functiondef('public.t_truth'::regproc);
  foreach o in array array[
    $a$select c.code, (not f.hills_visible)::int hidden,$a$,
    $a$n as (select count(*) n, coalesce(sum(hidden), 0) h, min(hidden) mn from cams)$a$,
    $a$'cams', n.n, 'cams_hidden', n.h, 'airport', (select hidden from apt))$a$] loop
    if (length(s) - length(replace(s, o, ''))) / length(o) <> 1 then raise exception '%', procedure_missing || o; end if;
  end loop;
  s := replace(s, $a$select c.code, (not f.hills_visible)::int hidden,$a$,
                  $a$select c.code, (not f.hills_visible)::int hidden, (not f.hills_visible and coalesce(f.peaks, '') = 'tips_in_cloud')::int tips,$a$);
  s := replace(s, $a$n as (select count(*) n, coalesce(sum(hidden), 0) h, min(hidden) mn from cams)$a$,
                  $a$n as (select count(*) n, coalesce(sum(hidden), 0) h, min(hidden) mn, coalesce(sum(tips), 0) tp from cams)$a$);
  s := replace(s, $a$'cams', n.n, 'cams_hidden', n.h, 'airport', (select hidden from apt))$a$,
                  $a$'cams', n.n, 'cams_hidden', n.h, 'airport', (select hidden from apt), 'cams_tips', n.tp,
    -- the range shows with its tips in cloud (#62): not out, yet not fully hidden by half of the votes
    'tips', coalesce((select hidden from phil) is null and (select a from maj) = 1 and n.tp > 0
                     and (n.h - n.tp + coalesce((select hidden from apt), 0)) * 2 < n.n + (select count(*) from apt), false))$a$);
  execute s;

  s := pg_get_functiondef('public.replay_build'::regproc);
  foreach o in array array[
    $a$    select jsonb_object_agg(model, ps) into v_mfit from ($a$,
    $a$    if v_m8 = 2 then$a$,
    $a$group by model, ab) b group by model) f;$a$] loop
    if (length(s) - length(replace(s, o, ''))) / length(o) <> 1 then raise exception '%', procedure_missing || o; end if;
  end loop;
  s := replace(s, $a$    select jsonb_object_agg(model, ps) into v_mfit from ($a$,
$a$    -- Tips in cloud (#62, 24 Dec 2026): the look says not out, but the range shows with only its tips in cloud: a state of
    -- its own (m8 3), its odds halfway between a clear look's and a hidden look's. The look's hour, else the hour before.
    if v_vfit and v_m8 = 1 then
      if v_tt is null then
        v_tt := t_truth(v.trip_id, date_trunc('hour', v_look), null::double precision, null::double precision);
        if (v_tt ->> 'a') is null then
          v_tt := t_truth(v.trip_id, date_trunc('hour', v_look) - interval '1 hour', null::double precision, null::double precision);
        end if;
      end if;
      if coalesce((v_tt ->> 'tips')::boolean, false) then v_m8 := 3; end if;
    end if;
    select jsonb_object_agg(model, ps) into v_mfit from ($a$);
  s := replace(s, $a$    if v_m8 = 2 then$a$,
$a$    if v_m8 = 3 then
      select jsonb_object_agg(m.key, case when m.value ? '0' and m.value ? '1' then m.value || jsonb_build_object('3', (
                select jsonb_object_agg(b.key, ((b.value::float8 + (m.value -> '1' ->> b.key)::float8) / 2)::real)
                  from jsonb_each_text(m.value -> '0') b where (m.value -> '1') ? b.key)) else m.value end)
         into v_mfit from jsonb_each(v_mfit) m;
    end if;
    if v_m8 = 2 then$a$);
  s := replace(s, $a$group by model, ab) b group by model) f;$a$,
$a$group by model, ab) b group by model) f;
      if v_m8 = 3 then
        select jsonb_object_agg(m.key, (
                 select jsonb_object_agg(z.key, case when z.value ? '0' and z.value ? '1' then z.value || jsonb_build_object('3', (
                          select jsonb_object_agg(b.key, ((b.value::float8 + (z.value -> '1' ->> b.key)::float8) / 2)::real)
                            from jsonb_each_text(z.value -> '0') b where (z.value -> '1') ? b.key)) else z.value end)
                   from jsonb_each(m.value) z))
          into v_mfit2 from jsonb_each(v_mfit2) m;
      end if;$a$);
  execute s;
end $mig$;
