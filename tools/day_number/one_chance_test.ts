// The one CHANCE number (plannerWords oneChance), 1 Dec 2026:
// npx esbuild tools/day_number/one_chance_test.ts --bundle --platform=node --outfile=/tmp/oc.js && node /tmp/oc.js
import { oneChance, dayTen, tenText, tenVerdict, verdictOf, skyOver } from '../../src/services/plannerWords';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = typeof want === 'number' && typeof got === 'number' ? Math.abs(got - want) < 1e-9 : got === want; if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, got, 'want', want); };
// Teton Live, Tue 1 Dec 2026 (Jackson, UTC-7): sunrise ~7:35 AM, sunset ~4:46 PM.
const JAX = { lat: 43.75, lng: -110.6 };
const places: Record<string, any> = {
  cun: { ...JAX, duration_minutes: 60 }, tp: { ...JAX, duration_minutes: 30 }, snake: { ...JAX, duration_minutes: 45 },
  jenny: { ...JAX, duration_minutes: 390 }, swan: { ...JAX, duration_minutes: 125 }, dawn: { ...JAX, duration_minutes: 30 },
  dusk: { ...JAX, duration_minutes: 40 }, hotel: { ...JAX, duration_minutes: 0 },
};
const place = (id: string) => places[id] ?? null;
// T's day sky: every 15 min from 7:15 AM to 5:15 PM, peaks out 33% in the morning, 40% from 10 AM, 22% at the end.
const slots: { t: string; out: number }[] = [];
for (let m = 7 * 60 + 15; m <= 17 * 60 + 15; m += 15) {
  const t = new Date(Date.UTC(2026, 11, 1, 7 + Math.floor(m / 60), m % 60)).toISOString();
  slots.push({ t, out: m >= 17 * 60 ? 22 : m >= 10 * 60 ? 40 : 33 });
}
const sky = { slots };
const iso = (h: number, m = 0) => new Date(Date.UTC(2026, 11, 1, 7 + h, m)).toISOString();   // local time -> UTC
const mine = { rank: 0, visits: [
  { stop_id: 'hotel', name: 'Motel — Depart', start: iso(6, 35), booked: false, rated: false },
  { stop_id: 'cun', name: 'Cunningham Cabin', start: iso(7, 15), rated: true, p_good: 0, chance: 0.38, peaks: 0.33, n_good: 0, n_fc: 51 },
  { stop_id: 'tp', name: 'Teton Point Turnout', start: iso(8, 45), rated: true, p_good: 0, chance: 0.37, peaks: 0.34, n_good: 0, n_fc: 51 },
  { stop_id: 'snake', name: 'Snake River Overlook', start: iso(9, 30), rated: true, p_good: 0, chance: 0.36, peaks: 0.34, n_good: 0, n_fc: 51 },
  // Phil's own Jenny Lake row: T gave it no number (another entry of the once-only place)
  { stop_id: 'jenny', name: 'Jenny Lake', start: iso(10, 45), rated: true },
] } as any;
const best = { rank: 1, visits: [
  // a fine-under-cloud stop: T publishes no peaks
  { stop_id: 'swan', name: 'Swan Lake', start: iso(15, 0), end: iso(17, 5), p_good: 0, chance: 0.05 },
  // blue hour before sunrise, peaks out high: not a good shot
  { stop_id: 'dawn', name: 'Dawn stop', start: iso(6, 30), end: iso(7, 0), p_good: 0, chance: 0.08, peaks: 0.9 },
  // after sunset
  { stop_id: 'dusk', name: 'Dusk stop', start: iso(17, 30), end: iso(18, 10), p_good: 0.1, chance: 0.2, peaks: 0.8 },
  { stop_id: 'hotel', name: 'JAC — Depart', start: iso(15, 5), booked: true },
] } as any;
oneChance([mine, best], { sky, place });
const v = (p: any, id: string) => p.visits.find((x: any) => x.stop_id === id);
eq('peaks become the chance', v(mine, 'cun').p_good, 0.33);
eq('calibrated chance kept', v(mine, 'cun').p_calib, 0.38);
eq('raw share kept', v(mine, 'cun').p_raw, 0);
eq('T good count moved aside', v(mine, 'cun').n_good_shot, 0);
eq('count no longer says 0 of 51 beside 33%', v(mine, 'cun').n_good, undefined);
eq('unscored own row gets the sky over its stay', v(mine, 'jenny').p_good, 0.4);
eq('its source is the sky', v(mine, 'jenny').p_src, 'sky');
eq('fine-in-cloud stop gets the sky number', v(best, 'swan').p_good, 0.4);
eq('fine-in-cloud from the sky', v(best, 'swan').p_src, 'sky');
eq('blue hour before sunrise: lower of the two', v(best, 'dawn').p_good, 0.08);
eq('blue hour says before sunrise', v(best, 'dawn').dark, 'before sunrise');
eq('blue hour is no good bet', verdictOf(v(best, 'dawn').p_good) === 'good', false);
eq('after sunset: lower of the two', v(best, 'dusk').p_good, 0.2);
eq('after sunset says so', v(best, 'dusk').dark, 'after sunset');
eq('a stay into daylight is not dark', v(mine, 'cun').dark, undefined);
eq('hotel row untouched', v(mine, 'hotel').p_good, undefined);
eq('booking untouched', v(best, 'hotel').p_good, undefined);
// Idempotent: the phone's saved copy run again gives the same numbers
oneChance([mine, best], { sky, place });
eq('again: peaks', v(mine, 'cun').p_good, 0.33);
eq('again: sky', v(best, 'swan').p_good, 0.4);
eq('again: dark', v(best, 'dawn').p_good, 0.08);
// The day number is the average of the numbers the cards show
const tiers: Record<string, string> = { cun: 'A', tp: 'S', snake: 'GOD', jenny: 'S' };
const tierOf = (id: string) => tiers[id] ?? null;
const shown = mine.visits.filter((x: any) => tierOf(x.stop_id) && x.p_good != null).map((x: any) => Math.round(x.p_good * 100));
const avg = shown.reduce((a: number, b: number) => a + b, 0) / shown.length;
eq('day number = average of the cards', dayTen(mine, tierOf)!, avg / 10);
eq('Tue: cards 33/34/34/40 average 35%', Math.round(avg), 35);
// round 10: the average 3.525 rounds to the nearest (4) and the word is the band of the number shown
eq('Tue reads 4 (3.525 rounded)', tenText(dayTen(mine, tierOf)), '4');
eq('and its word is the number\'s band', tenVerdict(dayTen(mine, tierOf)), verdictOf(4 / 10));
eq('Toss-up', tenVerdict(dayTen(mine, tierOf)), 'even');
// Old plans with only the calibrated chance keep it (withChance behaviour)
const old = { visits: [{ stop_id: 'cun', start: iso(9), p_good: 0.17, chance: 0.5 }] } as any;
oneChance([old]);
eq('no peaks, no sky: calibrated chance', old.visits[0].p_good, 0.5);
// skyOver edges
eq('sky: stay between slots takes the nearest', skyOver(sky, Date.parse(iso(9, 20)), Date.parse(iso(9, 20))), 0.33);
eq('sky: nothing outside the day', skyOver(sky, Date.parse(iso(21)), Date.parse(iso(22))), null);
eq('sky: none', skyOver(null, 0, 0), null);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
