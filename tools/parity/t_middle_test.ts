// Stop weather = the middle of T's own sources (parity Q-01 / Q-13): npx esbuild tools/parity/t_middle_test.ts --bundle --platform=node --outfile=/tmp/t.js && node /tmp/t.js
import { middleOfModels, tempCOf, windKmhOf, windDegOf, rainChanceOf, gustKmhOf, tSourcesAt, medianOf } from '../../src/services/stopPagePure';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = typeof want === 'number' && typeof got === 'number' ? Math.abs(got - want) < 1e-9 : got === want; if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, got, 'want', want); };
// A real stored reading (Mountain Modern Motel, 3 Dec 00:00 UTC, pulled 2 Dec 20:32 UTC): primary model HRRR, 15 models.
const M = (t: number, c: number, lo: number, pp: number | null, g: number | null, w: number, d: number, f: number, rh: number, vis: number | null, hpa: number) =>
  ({ temperature_c: t, cloud_cover_pct: c, cloud_cover_low_pct: lo, precip_probability_pct: pp, wind_gusts_kmh: g, wind_speed_kmh: w,
     wind_direction_deg: d, apparent_temperature_c: f, relative_humidity_pct: rh, visibility_m: vis, surface_pressure_hpa: hpa, precip_mm: 0 });
const models: Record<string, any> = {
  ecmwf_ifs025: M(3.3, 30, 25, 2, 5, 1.3, 56, 1, 81, null, 801.8),
  gfs_seamless: M(2.8, 51, 51, 1, 8.3, 5.9, 44, 0, 89, 13300, 802.7),
  icon_seamless: M(1.7, 86, 77, 0, 1.4, 0.4, 270, -0.3, 100, null, 802.7),
  gem_seamless: M(1.7, 78, 6, 0, 5.8, 5.8, 29, -1.1, 96, null, 803.2),
  ukmo_seamless: M(-6.1, 0, 0, 0, 4.7, 2.5, 5, -9.5, 88, 19260, 797.2),
  meteofrance_seamless: M(5.5, 9, 9, null, 3.6, 0.8, 117, 4, 90, null, 803.4),
  jma_seamless: M(1.1, 44, 40, null, null, 1.6, 27, -1.1, 98, null, 804.6),
  ncep_hrrr_conus: M(2.8, 51, 51, 1, 8.3, 5.9, 44, 0, 89, 13300, 802.7),
  // not T's: left out of the middle
  gem_global: M(4.2, 76, 70, 0, 2.2, 2.2, 350, 3, 80, null, 800), metno_seamless: M(9, 100, 100, 90, 60, 40, 180, 5, 100, 100, 790),
  ecmwf_aifs025_single: M(9, 100, 100, 90, 60, 40, 180, 5, 100, 100, 790), cma_grapes_global: M(9, 100, 100, 90, 60, 40, 180, 5, 100, 100, 790),
};
const row: any = { temperature_c: 2.8, wind_speed_kmh: 5.9, wind_direction_deg: 44, cloud_cover_pct: 51, precip_probability_pct: 1, wind_gusts_kmh: 8.3,
  raw: { models, provenance: { source_lat: 43.47933 }, consensus: { by_variable: { cloud_cover: { median: 70, centres_reporting: 10 }, precipitation_probability: { median: 5 } } } } };
const m = middleOfModels(row)!;
eq('T sources used', m.fromT, true); eq('8 Teton sources', m.centres, 8);
// medians over T's 8 (HRRR = GFS here): temps sorted -6.1 1.1 1.7 1.7 2.8 2.8 3.3 5.5 -> (1.7 + 2.8) / 2
eq('temperature', tempCOf(row), 2.25);
eq('cloud', m.cloud, (44 + 51) / 2);           // 0 9 30 44 51 51 78 86
eq('low cloud', m.low, (25 + 40) / 2);          // 0 6 9 25 40 51 51 77
eq('rain chance (JMA / Meteo-France have none)', rainChanceOf(row), 0.5); // 0 0 0 1 1 2
eq('gust (JMA has none)', gustKmhOf(row), 5);   // 1.4 3.6 4.7 5 5.8 8.3 8.3
eq('wind', windKmhOf(row), (1.6 + 2.5) / 2);    // 0.4 0.8 1.3 1.6 2.5 5.8 5.9 5.9
eq('feels', m.feelsC, (-0.3 + 0) / 2);
eq('humidity', m.humidity, (89 + 90) / 2);
eq('visibility (3 sources)', m.visibilityM, 13300);
const d = windDegOf(row)!; eq('wind from the north-east quarter', d > 20 && d < 60, true);
// one model only reading the north-east: the old one-model field gave HRRR's 44 deg; the middle is not the primary model's
eq('not the primary model', tempCOf(row) !== row.temperature_c, true);
// The Faroes list (north of 55 N): MET Norway counts, HRRR does not
eq('Faroes list has metno', tSourcesAt(62.0).includes('metno_seamless'), true);
eq('Faroes list has no HRRR', tSourcesAt(62.0).includes('ncep_hrrr_conus'), false);
eq('Teton list has HRRR', tSourcesAt(43.5).includes('ncep_hrrr_conus'), true);
// An old row without per-model readings: the centres' middle, temperature from the row
const old: any = { temperature_c: -3, wind_speed_kmh: 10, wind_direction_deg: 200, raw: { consensus: { by_variable: { cloud_cover: { median: 70, centres_reporting: 10 }, precipitation_probability: { median: 5 } } } } };
const mo = middleOfModels(old)!;
eq('old row: centres', mo.fromT, false); eq('old row: cloud', mo.cloud, 70); eq('old row: 10 centres', mo.centres, 10);
eq('old row: temperature from the row', tempCOf(old), -3); eq('old row: wind from the row', windKmhOf(old), 10); eq('old row: dir from the row', windDegOf(old), 200);
// Only one T source in the row: not a middle, fall back
const one: any = { temperature_c: 1, raw: { models: { ecmwf_ifs025: models.ecmwf_ifs025 }, provenance: { source_lat: 43.5 } } };
eq('one source: no T middle', middleOfModels(one), null); eq('one source: row temperature', tempCOf(one), 1);
eq('median even', medianOf([4, 1, 3, 2]), 2.5); eq('median nulls', medianOf([null, 5, undefined]), 5); eq('median empty', medianOf([]), null);
console.log(fail ? `${fail} FAILED` : 'ALL PASS'); if (fail) process.exit(1);
