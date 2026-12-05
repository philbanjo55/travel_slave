// Round 13 (fifth independent review, run 15, Tue 1 Dec 2026 ~10 PM Jackson): the rules behind its items, on its cases.
// npx esbuild tools/day_number/round13_test.ts --bundle --platform=node --outfile=/tmp/r13.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/r13.js
import { peaksWords, sourcesLine, UNSURE_WORDS } from '../../src/services/plannerWords';
import { acceptLine, moveReasons, weekDark } from '../../src/services/plannerDay';
import { checkScope, takenBy, tMoveWhy } from '../../src/services/stopPagePure';
import { camShow, minSince, minSinceSunBelow, nightAt } from '../../src/services/cameraAge';

let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), ok ? '' : `want ${JSON.stringify(want)}`); };
const tz = 'America/Denver';
const at = (d: string, hm: string) => new Date(`${d}T${hm}:00-07:00`).toISOString();
const hm = (h: number, m = 0) => h * 60 + m;
const D = '2026-12-02', T = '2026-12-03';

// 1. S6 / R3-3 / R4-1 / N5-8: T's Wed plan (week plan made Tue 9:24 PM, run a752cf37): Moulton 8:00 AM-12:15 PM, ski
// return 1:00-1:30 PM, Teton Point arrive 1:55 PM and wait to 3:45-4:15 PM, Snake River 4:30-5:15 PM.
const tWed = [
  { stop_id: 'moul', name: 'T.A. Moulton Barn, John Moulton Barn + Pink House', arrive: at(D, '06:53'), start: at(D, '08:00'), end: at(D, '12:15'), drive_min: 23, p_good: 0.36 },
  { stop_id: 'ski', name: 'Skinny Skis — Return', booked: true, arrive: at(D, '12:38'), start: at(D, '13:00'), end: at(D, '13:30'), drive_min: 23 },
  { stop_id: 'tp', name: 'Teton Point Turnout', arrive: at(D, '13:55'), start: at(D, '15:45'), end: at(D, '16:15'), drive_min: 25, p_good: 0.56 },
  { stop_id: 'snake', name: 'Snake River Overlook', arrive: at(D, '16:20'), start: at(D, '16:30'), end: at(D, '17:15'), drive_min: 5, p_good: 0.56 },
];
const m0 = Date.parse(`${D}T00:00:00-07:00`);
const route = tWed.map(v => ({ name: v.name, arrive: (Date.parse(v.arrive) - m0) / 60000, from: (Date.parse(v.start) - m0) / 60000, to: (Date.parse(v.end) - m0) / 60000, drive: v.drive_min }));
eq('your 2:00 PM: T only waits at Teton Point: no reason', takenBy(route, hm(14), hm(14, 30), '2:00 PM'), null);
eq('your 2:45 PM: T only waits: no reason', takenBy(route, hm(14, 45), hm(15, 45), '2:45 PM'), null);
eq('your 4:30 PM: Snake River takes it', takenBy(route, hm(16, 30), hm(17, 10), '4:30 PM'), 'your 4:30 PM goes to Snake River Overlook');
eq('your 8:40 AM: Moulton takes it', takenBy(route, hm(8, 40), hm(9, 20), '8:40 AM'), 'your 8:40 AM goes to T.A. Moulton Barn, John Moulton Barn + Pink House');
eq('your 7:10 AM (wait for Moulton mostly): no reason', takenBy(route, hm(7, 10), hm(8, 25), '7:10 AM'), null);
eq('stop page in-day lower move', tMoveWhy({ visits: route, winFrom: hm(16), winTo: hm(16, 45), youFrom: hm(14), youTo: hm(14, 30), youLabel: '2:00 PM', tP: 0.19, youP: 0.51 }),
  'T moved it to a lower chance (51% at your 2:00 PM)');
const fc = { params: { tz }, stats: { n_fc: 51, days: [{ light_only: false }] }, created_at: at('2026-12-01', '21:24') } as any;
const vis = (stop_id: string, name: string, d: string, t: string, p: number) => ({ stop_id, name, start: at(d, t), end: at(d, t), p_good: p });
const week: any = { at: 0, days: [
  { date: D, dayNumber: 6, run: fc, best: { visits: tWed }, mine: { visits: [vis('nok', 'North of Kelly', D, '14:00', 0.51), vis('shane', 'Shane Cabins + Gros Ventre River', D, '14:45', 0.52),
    vis('cun2', 'Cunningham Cabin', D, '16:30', 0.56)] } },
  { date: T, dayNumber: 7, run: fc, best: { visits: [vis('shane2', 'Shane Cabins + Gros Ventre River', T, '07:00', 0.34), vis('nok2', 'North of Kelly', T, '08:15', 0.19),
    vis('cun3', 'Cunningham Cabin', T, '11:30', 0.26)] }, mine: { visits: [] } },
] };
week.byDate = new Map(week.days.map((d: any) => [d.date, d]));
const planner: any = { run: fc, tiers: new Map(), week, nailed: new Set(), best: { visits: tWed } };
const r = moveReasons([
  { kind: 'skipped', stop_id: 'nok', name: 'North of Kelly', was: '2:00 PM', now: null, wasP: 0.51, dur: 30 },
  { kind: 'skipped', stop_id: 'shane', name: 'Shane Cabins + Gros Ventre River', was: '2:45 PM', now: null, wasP: 0.52, dur: 60 },
  { kind: 'skipped', stop_id: 'cun2', name: 'Cunningham Cabin', was: '4:30 PM', now: null, wasP: 0.56, dur: 40 },
] as any, planner, D);
console.log(r.join('\n'));
eq('North of Kelly: plainly lower, no invented cause', r[0], 'North of Kelly → Thu 8:15 AM instead: T moved it to a lower chance (19% there vs 51% here)');
eq('Shane: plainly lower', r[1], 'Shane Cabins + Gros Ventre River → Thu 7:00 AM instead: T moved it to a lower chance (34% there vs 52% here)');
eq('Cunningham: lower, and its time goes to Snake River', r[2], 'Cunningham Cabin → Thu 11:30 AM instead: T moved it to a lower chance (26% there vs 56% here); your 4:30 PM goes to Snake River Overlook');
eq('no reason argues against the move', r.some(x => /waits at|is free on T|is driving/.test(x)), false);

// 2. R3-4: the Accept bar names T's rows past sunset on every day it applies
const pos = (id: string) => (id === 'snake' ? { lat: 43.754, lng: -110.624 } : id === 'tp' ? { lat: 43.718, lng: -110.66 } : { lat: 43.66, lng: -110.66 });
const tiers = new Map<string, string | null>([['moul', 'GOD'], ['tp', 'S'], ['snake', 'GOD']]);
const wd = weekDark(week, '2026-12-01', Date.parse(at('2026-12-01', '22:00')), tiers, pos, tz);
// round 15 (R3-4): "after sunset", with T's own dark (civil dusk) named
eq('accept bar: Wed Snake River after sunset', /^T's plan ends after sunset: Wed Snake River Overlook to 5:15 PM \(sunset 4:4[5-8] PM, dark 5:1[4-9] PM\)$/.test(String(wd).replace(/[  ]/g, ' ')), true);
eq('after Snake River has ended today, nothing to warn', weekDark(week, D, Date.parse(at(D, '17:30')), tiers, pos, tz), null);

// 3. NEW-3: Wed Moulton 2 of 7 out beside 36%, Thu Shane 2 of 7 beside 34%: 2 of 7 reads 29%: unsure
eq('Moulton 5 of 7 hidden / 36%', peaksWords(2, 7, 36), UNSURE_WORDS);
eq('Shane 5 of 7 hidden / 34%', peaksWords(2, 7, 34), UNSURE_WORDS);
eq('2 of 7 / 30% keeps its count', peaksWords(2, 7, 30), '5 of 7 say peaks hidden');
eq('all 6 hidden beside a Skip stays', peaksWords(0, 6, 5), 'all 6 say peaks hidden');
eq('all 6 out beside a Good bet stays', peaksWords(6, 6, 77), 'all 6 say peaks out');

// 4. N5-7: why the count is out of 6 one day and 7 another, once, in plain words
eq('sources line (sweep 2 B-14: short)', sourcesLine(6).startsWith('6 weather sources this day'), true);

// 5. N5-1: the plan check says which plan it covers
const shown = { id: 'a752', made: '2026-12-02T04:24:52Z', visits: tWed.map(v => ({ stop_id: v.stop_id, start: v.start })) };
eq('same run', checkScope('a752', '2026-12-02T04:30:00Z', null, shown), 'this');
eq('the 8:45 PM plan, same stops and times', checkScope('fb80', '2026-12-02T04:13:31Z', { id: 'fb80', made: '2026-12-02T03:45:09Z', visits: shown.visits }, shown), 'same');
eq('an older, different plan', checkScope('fb80', '2026-12-02T04:13:31Z', { id: 'fb80', made: '2026-12-02T03:45:09Z', visits: shown.visits.slice(1) }, shown), 'older');
eq('no record, checked before the plan was made', checkScope(null, '2026-12-02T04:13:31Z', null, shown), 'older');
eq('no record, checked after', checkScope(null, '2026-12-02T04:40:00Z', null, shown), 'this');

// 6. N5-2: GT-JHMR-RENDEZVOUS, last daylight picture 3:30 PM (sun 9.4 deg; the 4:30 PM one had 0.8 deg, under the 3 deg
// daylight line): "night there" at 10:00 PM and at 10:17 PM alike, never "stopped at 3:30 PM"
// Sweep 2 (C-12): the daylight line is now sun > 0 deg, so the 4:30 PM picture (0.8 deg) is the last daylight one.
const R = { lat: 43.6012, lng: -110.8545 }, saved = '2026-12-01T23:32:36Z';
for (const t of ['2026-12-02T05:00:00Z', '2026-12-02T05:17:00Z', '2026-12-02T05:03:00Z', '2026-12-02T08:00:00Z']) {
  const now = Date.parse(t);
  const k = camShow({ loaded: true, failed: false, liveMin: 400, night: !!nightAt(R.lat, R.lng, now), stuck: false, savedMin: minSince(saved, now),
    lowSunMin: minSinceSunBelow(R.lat, R.lng, now), savedClock: '4:32 PM' });
  eq(`rendezvous at ${t.slice(11, 16)} UTC: night`, [k.badge, k.line.startsWith('Night there: last daylight picture')], ['night', true]);
}
const low = minSinceSunBelow(R.lat, R.lng, Date.parse('2026-12-02T05:00:00Z'))!;
const lowAt = new Date(Date.parse('2026-12-02T05:00:00Z') - low * 60000).toLocaleTimeString('en-US', { timeZone: tz, hour: 'numeric', minute: '2-digit' });
console.log('sun below 0 deg at Rendezvous on 1 Dec:', lowAt);
eq('sun below 0 deg about 4:40-4:59 PM', /^4:(4\d|5\d) PM$/.test(lowAt.replace(/[  ]/g, ' ')), true);
// a camera that really stopped near noon still says so
const moran = camShow({ loaded: true, failed: false, liveMin: null, night: true, stuck: false, savedMin: 600, lowSunMin: low, savedClock: '12:05 PM' });
eq('moran stopped', moran.chip, 'stopped at 12:05 PM · 10 h old');

// 9. N5-3: Accept's own total first, then what it is made of (robot trip: 14 changed, 4 moved or added, 4 new times)
const pv = { stops_changed: 14, set_aside: [], days: [{ stops: [
  { moved_from: '2026-12-03' }, { moved_from: '2026-12-03' }, { kind: 'new' }, { kind: 'new' },
  { retimed: true }, { retimed: true }, { retimed: true }, { retimed: true }, {}, {}, {} ] }] };
eq('robot preview line', acceptLine(pv), '14 stops change: 4 moved or added · 4 new times · 6 only reordered or new drive time');
eq('with set asides', acceptLine({ ...pv, set_aside: [{ name: 'x' }, { name: 'y' }] }), '14 stops change: 4 moved or added · 4 new times · 2 to Wanted, not today · 4 only reordered or new drive time');   // Wanted, not today (5 Dec 2026): never 'set aside'
eq('older answer without a total', acceptLine({ days: pv.days, set_aside: [] }), '8 stops change: 4 moved or added · 4 new times');

console.log(fail ? `${fail} FAILED` : 'ALL PASS');
