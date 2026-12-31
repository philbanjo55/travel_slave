-- #69 (31 Dec 2026, Phil: "U can change it"): an airport report whose cloud part is missing is no answer, not clear sky.
-- KJAC's 14, 15 and 16 UTC reports on 31 Dec 2026 had no sky group ("KJAC 311355Z 19010KT 6SM -SN BR M02/M04"), counted as
-- "peaks not hidden", and the dawn look moved the day from 7% to 62%. Now such a report (no cloud cover, ceiling or lowest
-- cloud, and no fog or visibility under 1 km) gives no row, and the backup airport (Driggs) may speak for that hour.
-- Real clear-sky reports carry cloud_pct 0 and still count. metar_history (the past the odds are learned from) is untouched.
-- Undo: docs/tests/replay_hidden_obs_before_20261231.sql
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
  WHERE ((o.hr >= '2026-09-01 00:00:00+00'::timestamp with time zone) AND (NOT (((o.cloud_pct IS NULL) AND (o.ceiling_ft IS NULL) AND (o.lowest_cloud_ft IS NULL)) AND NOT (COALESCE((o.visibility_m < (1000)::double precision), false) OR COALESCE(o.fog, false)))) AND (NOT (EXISTS ( SELECT 1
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
          WHERE ((k.station = p.station) AND (k.hr = o.hr) AND (NOT (((k.cloud_pct IS NULL) AND (k.ceiling_ft IS NULL) AND (k.lowest_cloud_ft IS NULL)) AND NOT (COALESCE((k.visibility_m < (1000)::double precision), false) OR COALESCE(k.fog, false)))))))) AND (NOT (EXISTS ( SELECT 1
           FROM metar_history m
          WHERE ((m.station = p.station) AND (m.hr = o.hr))))));
