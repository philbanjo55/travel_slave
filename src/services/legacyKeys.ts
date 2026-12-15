// Which AsyncStorage keys are the old trip cache, left behind by builds before the cache moved to files (database.ts
// pruneLegacyEntries removes them). Exact shapes, not bare prefixes: the old 'pf_trip_' prefix also matched the live
// 'pf_trip_tiers_<trip>' (the trip's ratings copy, services/tripSettings), so every good trip download deleted it and
// with no signal the Stops page read "No rated stops yet" and a past day lost its Review button (offline sweep, Dec 2026).
const UUID = '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}';
const LEGACY: RegExp[] = [
  new RegExp(`^pf_trip_${UUID}$`, 'i'),     // the trip blob
  new RegExp(`^pf_tripwx_${UUID}`, 'i'),     // its weather
  new RegExp(`^pf_photos_${UUID}$`, 'i'),   // its photos
  /^pf_weather_day_/,                       // weather.ts no longer writes these (read only as a fallback)
  /^pf_weather_stop_/,
];
export const isLegacyCacheKey = (k: string): boolean => LEGACY.some(r => r.test(k));
