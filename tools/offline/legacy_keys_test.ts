// The legacy-cache prune (services/legacyKeys, database.ts pruneLegacyEntries) must never match a live AsyncStorage key.
// Before (2 Dec - Dec 2026) its 'pf_trip_' prefix matched the trip's ratings copy pf_trip_tiers_<trip>, so with no signal
// the Stops page was empty and a past day's Review button was gone.
// from the repo root: npx esbuild tools/offline/legacy_keys_test.ts --bundle --platform=node --outfile=/tmp/lk.js && node /tmp/lk.js
import { isLegacyCacheKey } from '../../src/services/legacyKeys';
import * as fs from 'fs';
import * as path from 'path';

let pass = 0, fail = 0;
const ok = (c: boolean, m: string) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };
const id = '7e57bed0-0000-4000-8000-000000000003';
for (const k of [`pf_trip_${id}`, `pf_tripwx_${id}_${id}`, `pf_photos_${id}`, `pf_weather_day_${id}`, `pf_weather_stop_${id}`])
  ok(isLegacyCacheKey(k), `old cache key pruned: ${k}`);
for (const k of [`pf_trip_tiers_${id}`, 'pf_trips', `pf_cam_trip_${id}`, 'pf_cache_status', 'pf_day_reviews', 'pf_shot_saves'])
  ok(!isLegacyCacheKey(k), `live key kept: ${k}`);
// every pf_ key or key prefix written anywhere in the app, with a trip id after a prefix
const live = new Set<string>();
const walk = (d: string) => { for (const f of fs.readdirSync(d)) { const p = path.join(d, f);
  if (fs.statSync(p).isDirectory()) walk(p);
  else if (/\.tsx?$/.test(f) && !/legacyKeys|sun3d.*Html/.test(f)) for (const m of fs.readFileSync(p, 'utf8').matchAll(/['`"](pf_[a-z0-9_]+)/gi)) live.add(m[1]); } };
walk(path.join(process.cwd(), 'src'));   // run from the repo root
const legacyReads = new Set(['pf_weather_day_', 'pf_weather_stop_', 'pf_trip_', 'pf_tripwx_', 'pf_photos_']);
for (const k of live) if (!legacyReads.has(k)) ok(!isLegacyCacheKey(k.endsWith('_') ? k + id : k), `live key in src kept: ${k}`);
ok(live.has('pf_trip_tiers_'), 'scan found pf_trip_tiers_');
console.log(`legacy keys: ${pass} pass, ${fail} fail`);
if (fail) process.exit(1);
