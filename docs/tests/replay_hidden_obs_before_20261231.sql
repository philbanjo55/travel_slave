create or replace view public.replay_hidden_obs as
 SELECT p.trip_id,
    m.hr,
    ((COALESCE((m.ceiling_ft < p.ceiling_ft), false) OR COALESCE((m.visibility_m < 1000), false) OR COALESCE(m.fog, false)))::integer AS hidden
   FROM (replay_places p
     JOIN metar_history m ON ((m.station = p.station)))
UNION ALL
 SELECT p.trip_id,
    o.hr,
    ((COALESCE((o.ceiling_ft < p.ceiling_ft), false) OR COALESCE((o.visibility_m < (1000)::double precision), false) OR COALESCE(o.fog, false)))::integer AS hidden
   FROM (replay_places p
     JOIN station_obs_hourly o ON ((o.station = p.station)))
  WHERE ((o.hr >= '2026-09-01 00:00:00+00'::timestamp with time zone) AND (NOT (EXISTS ( SELECT 1
           FROM metar_history m
          WHERE ((m.station = p.station) AND (m.hr = o.hr))))))
UNION ALL
 SELECT p.trip_id,
    o.hr,
    1 AS hidden
   FROM (replay_places p
     JOIN station_obs_hourly o ON ((o.station = p.backup_station)))
  WHERE ((p.backup_station IS NOT NULL) AND (o.hr >= '2026-11-14 00:00:00+00'::timestamp with time zone) AND (COALESCE((o.ceiling_ft < p.backup_ceiling_ft), false) OR COALESCE((o.visibility_m < (1000)::double precision), false) OR COALESCE(o.fog, false)) AND (NOT (EXISTS ( SELECT 1
           FROM station_obs_hourly k
          WHERE ((k.station = p.station) AND (k.hr = o.hr))))) AND (NOT (EXISTS ( SELECT 1
           FROM metar_history m
          WHERE ((m.station = p.station) AND (m.hr = o.hr))))));
