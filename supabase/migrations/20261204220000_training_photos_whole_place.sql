-- Phil, 4 Dec 2026: "I'm missing pictures they are on the 3d but not on the actual stop."
-- (1) training_stop_photos borrowed only the photos of each practice stop's exact twin. When the real trip's photos sit on
--     another visit of the same place (Cunningham Cabin, Oxbow Bend, Teton Point: the twin is the visit with none), the
--     practice stop page showed no photos while the 3D view (which opens the shot's own photo) did. Now every practice
--     place borrows the photos of the whole real place (same photo group, else same name, set-aside visits included),
--     attached once per place on the practice trip (to its first visit on a day) so the app's photo group shows each once.
-- (2) Two photos still sat on stops merged away and set aside (Menor's Ferry -> Chapel of the Transfiguration & Menor's
--     Ferry, 27 Oct; Colter Bay -> Swan Lake, 27 Oct): the shot points at them, the stop page never listed them. They are
--     moved (stop_id only, no copy) to the stop they were merged into, after its own photos.

create or replace function public.training_stop_photos(p_trip uuid)
 returns jsonb
 language sql
 stable security definer
 set search_path to 'public'
as $function$
  with t as (select id, training_of from trips where id = p_trip and training_of is not null),
  -- practice stops on a day, with the real stop each was copied from
  c as (
    select cs.id, cs.photo_group, lower(cs.name) nm, m.old_id, d.day_number, cs.position
      from t join training_copy_map m on m.trip_id = t.id and m.kind = 'stop'
      join stops cs on cs.id = m.new_id and cs.trip_id = t.id and cs.day_id is not null
      join days d on d.id = cs.day_id
  ),
  -- one practice stop per place: the first visit on a day (the app shares photos within a photo group)
  pick as (
    select distinct on (coalesce(c.photo_group, c.nm)) c.id, c.old_id
      from c order by coalesce(c.photo_group, c.nm), c.day_number, c.position, c.id
  ),
  -- the real place: every real stop with the twin's photo group, else its name (set-aside visits included)
  place as (
    select pick.id copy_id, r.id real_id
      from pick join stops o on o.id = pick.old_id
      join stops r on r.trip_id = o.trip_id
       and (case when o.photo_group is not null then r.photo_group = o.photo_group else lower(r.name) = lower(o.name) end)
  )
  select coalesce(jsonb_agg(jsonb_build_object(
           'copy_stop_id', x.copy_id, 'id', x.pid, 'stop_id', x.stop_id, 'storage_url', x.storage_url,
           'position', x.position, 'photo_type', x.photo_type, 'caption', x.caption)
           order by x.copy_id, x.position nulls last, x.created_at), '[]'::jsonb)
    from (select distinct on (place.copy_id, p.id) place.copy_id, p.id pid, p.stop_id, p.storage_url, p.position,
                 p.photo_type, p.caption, p.created_at
            from place join stop_photos p on p.stop_id = place.real_id
           where p.storage_url is not null) x;
$function$;

-- (2) move the two photos left on merged-away stops to the stop they were merged into (no copy, no delete)
update stop_photos p
   set stop_id = '177d6283-e0d0-453d-8501-c859d274cf0c',
       position = coalesce((select max(q.position) + 1 from stop_photos q where q.stop_id = '177d6283-e0d0-453d-8501-c859d274cf0c'), 0)
 where p.stop_id = '9f0314bf-bede-4915-8974-b392472b2363';
update stop_photos p
   set stop_id = 'fe08c4e1-4a37-42ba-852f-1c3eac921d92',   -- Swan Lake–Heron Pond Loop on the real trip
       position = coalesce((select max(q.position) + 1 from stop_photos q where q.stop_id = 'fe08c4e1-4a37-42ba-852f-1c3eac921d92'), 0)
 where p.stop_id = 'f3240a23-baea-419e-af8c-957b1c713d2f';
