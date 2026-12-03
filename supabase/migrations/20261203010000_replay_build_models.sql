-- Which models a live forecast build was made of (weather grid page, 3 Dec 2026). replay_build orders its members
-- alphabetically among the models that had a forecast and did not repeat another that day, but does not store the
-- names; the set changes as downloads arrive, so it cannot be rebuilt later. This trigger records it in the same
-- transaction, right after the build row is written (the data replay_build just read). Display only: replay_build
-- and T's plans are unchanged; any error here is swallowed so a build never fails because of it.
create table if not exists public.replay_build_models (
  build_id uuid primary key references public.replay_builds(id) on delete cascade,
  models text[] not null,
  created_at timestamptz not null default now());

create or replace function public.replay_build_models_rec() returns trigger
language plpgsql security definer set search_path to 'public' as $$
declare v_trip uuid; v_date date; v_lead int; v_fc text[]; v_models text[];
begin
  begin
    if new.kind not in ('forecast', 'morning', 'morningf', 'midday', 'middayf', 'early', 'earlyf', 'now', 'nowf',
                        'predawn', 'predawnf', 'depart', 'departf') then return null; end if;
    select d.trip_id, d.replay_date into v_trip, v_date from replay_days d where d.id = new.replay_day_id;
    if v_date is null or v_date < current_date - 2 then return null; end if;   -- live days only, not the bench's past weeks
    v_lead := new.lead % 10;
    select array_agg(distinct 'fc:' || (round((s.lat * 4)::numeric) / 4) || ',' || (round((s.lng * 4)::numeric) / 4)) into v_fc
      from solver_stop_inputs i join scout_vantages vv on vv.id = i.star_vantage_id join scout_subjects s on s.id = vv.subject_id
     where i.trip_id = v_trip and i.tier is not null and s.lat is not null;
    select array_agg(model order by model) into v_models from (
      select w.model from replay_wx_day w
       where w.point_key = any(v_fc) and w.day between v_date - 1 and v_date + 1
         and (case when v_lead = 1 then w.model not like '%@%' else w.model like '%@' || v_lead end)
         and exists (select 1 from unnest(w.dr) x where x is not null)
         and not exists (select 1 from replay_model_dups x where x.point_key = w.point_key and x.model = w.model and x.day = v_date)
       group by w.model having count(distinct w.point_key) = cardinality(v_fc)) x;
    if coalesce(cardinality(v_models), 0) = new.members then
      insert into replay_build_models (build_id, models) values (new.id, v_models) on conflict (build_id) do nothing;
    end if;
  exception when others then null;
  end;
  return null;
end $$;
revoke all on function public.replay_build_models_rec() from public, anon, authenticated;

set lock_timeout = '5s';
create trigger replay_build_models_rec after insert on public.replay_builds
  for each row execute function public.replay_build_models_rec();
