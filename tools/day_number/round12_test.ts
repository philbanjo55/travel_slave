// Round 12 (fourth independent review, run 13, Tue 1 Dec 2026 evening): the rules behind its items, on the cases it quoted.
// npx esbuild tools/day_number/round12_test.ts --bundle --platform=node --outfile=/tmp/r12.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/r12.js
import { dayTen, peaksWords, tenPct, tenText, tenVerdict, verdictOf, UNSURE_WORDS, SPLIT_WORDS } from '../../src/services/plannerWords';
import { changeCount, moveReasons, placeChanges } from '../../src/services/plannerDay';
import { atYourTime, chanceCmp, endsAfterDark, numberRepeats, tMoveWhy } from '../../src/services/stopPagePure';
import { skyAt } from '../../src/services/planner';
import { bestAhead, shownChance } from '../../supabase/functions/t-notes/ask';

let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), ok ? '' : `want ${JSON.stringify(want)}`); };
const tz = 'America/Denver';
const at = (d: string, hm: string) => new Date(`${d}T${hm}:00-07:00`).toISOString();
const hm = (h: number, m = 0) => h * 60 + m;

// 1. T5 / R3-10: Thu's four Long shot stops 32, 39, 38, 35% (average 36%) read 3/10, a Long shot day (was 4, Toss-up)
const plan = (ps: number[]) => ({ visits: ps.map((p, i) => ({ stop_id: `s${i}`, p_good: p })) }) as any;
const all = () => 'A';
const thu = dayTen(plan([0.32, 0.39, 0.38, 0.35]), all);
eq('Thu number', tenText(thu), '3'); eq('Thu word', tenVerdict(thu), 'long'); eq('Thu average shown', tenPct(thu!), 36);
eq('every stop word is the day word', [0.32, 0.39, 0.38, 0.35].every(p => verdictOf(p) === tenVerdict(thu)), true);
eq('Wed 31 / 40 / 40 -> 37% -> 3 Long shot', tenText(dayTen(plan([0.31, 0.40, 0.40]), all)) + tenVerdict(dayTen(plan([0.31, 0.40, 0.40]), all)), '3long');
eq('39.7% reads 40%: 4 Toss-up', tenText(dayTen(plan([0.39, 0.40, 0.40]), all)) + tenVerdict(dayTen(plan([0.39, 0.40, 0.40]), all)), '4even');
// a day can never read a word none of its stops would read at the average
for (let k = 0; k <= 1000; k++) { const x = k / 100; if (tenVerdict(x) !== verdictOf(tenPct(x) / 100)) eq(`word at ${x}`, tenVerdict(x), verdictOf(tenPct(x) / 100)); }

// 4. NEW-3: "5 of 7 say peaks hidden" beside 39% (2 of 7 = 29%) is refused; the count sits within half a source's share
eq('Cunningham 2 of 7 / 39%', peaksWords(2, 7, 39), UNSURE_WORDS);
eq('2 of 7 / 33% stays a count', peaksWords(2, 7, 33), '5 of 7 say peaks hidden');
// round 13 (NEW-3, fifth review): Wed Moulton 2 of 7 beside 36%, Thu Shane 2 of 7 beside 34% (2 of 7 reads 29%)
eq('Moulton 2 of 7 / 36%', peaksWords(2, 7, 36), UNSURE_WORDS);
eq('Shane 2 of 7 / 34%', peaksWords(2, 7, 34), UNSURE_WORDS);
eq('4 of 6 hidden / 34% stays', peaksWords(2, 6, 34), '4 of 6 say peaks hidden');
eq('one phrase only (T16)', SPLIT_WORDS, UNSURE_WORDS);
// the words are read at the slot of the chance shown beside them, not at the stay's start
const sky = { made: '', of: 7, slots: [
  { t: at('2026-12-03', '10:15'), out: 29, n: 2, of: 7 }, { t: at('2026-12-03', '10:30'), out: 33, n: 2, of: 7 },
  { t: at('2026-12-03', '10:45'), out: 39, n: 3, of: 7 }, { t: at('2026-12-03', '11:00'), out: 36, n: 2, of: 7 },
] };
const sk = skyAt(sky as any, '10:15 AM', 60, tz, 39)!;
eq('slot of the 39% chance', sk.start.out, 39);
eq('its words fit 39% (3 of 7 = 43%, 4 off)', peaksWords(sk.start.n, sk.start.of, 39), '4 of 7 say peaks hidden');
eq('no chance given: the start slot', skyAt(sky as any, '10:15 AM', 60, tz)!.start.out, 29);

// 2. S6 / R3-3 / R4-1: true reasons only. Wed (T's plan, made Tue 4:34 PM): Moulton 6:53 (arrive) 8:00-12:15, ski return
// 1:00-1:30 PM, Teton Point arrive 1:55 PM wait to 3:45-4:15 PM, Snake River 4:30-5:15 PM.
const D = '2026-12-02';
const tWed = [
  { stop_id: 'moul', name: 'T.A. Moulton Barn', arrive: at(D, '06:53'), start: at(D, '08:00'), end: at(D, '12:15'), drive_min: 23, p_good: 0.31 },
  { stop_id: 'ski', name: 'Skinny Skis — Return', booked: true, arrive: at(D, '12:38'), start: at(D, '13:00'), end: at(D, '13:30'), drive_min: 23 },
  { stop_id: 'tp', name: 'Teton Point Turnout', arrive: at(D, '13:55'), start: at(D, '15:45'), end: at(D, '16:15'), drive_min: 25, p_good: 0.40 },
  { stop_id: 'snake', name: 'Snake River Overlook', arrive: at(D, '16:20'), start: at(D, '16:30'), end: at(D, '17:15'), drive_min: 5, p_good: 0.40 },
];
const route = tWed.map(v => ({ name: v.name, arrive: (Date.parse(v.arrive) - Date.parse(`${D}T00:00:00-07:00`)) / 60000,
  from: (Date.parse(v.start) - Date.parse(`${D}T00:00:00-07:00`)) / 60000, to: (Date.parse(v.end) - Date.parse(`${D}T00:00:00-07:00`)) / 60000, drive: v.drive_min }));
eq('your 2:00 PM: T waits at Teton Point', atYourTime(route, hm(14), hm(14, 45), '2:00 PM'), 'at your 2:00 PM T waits at Teton Point Turnout for 3:45 PM');
eq('your 4:30 PM: T is at Snake River', atYourTime(route, hm(16, 30), hm(17, 10), '4:30 PM'), 'at your 4:30 PM T is at Snake River Overlook');
eq('your 7:10 AM: T waits at Moulton', atYourTime(route, hm(7, 10), hm(8, 25), '7:10 AM'), 'at your 7:10 AM T waits at T.A. Moulton Barn for 8:00 AM');
eq('your 12:20 PM: T is driving', atYourTime(route, hm(12, 20), hm(12, 30), '12:20 PM'), 'at your 12:20 PM T is driving to Skinny Skis — Return');
eq('nothing at 6:00 PM', atYourTime(route, hm(18), hm(18, 30), '6:00 PM'), null);
eq('lower said plainly', chanceCmp(0.35, 0.38), 'T moved it to a lower chance (35% there vs 38% here)');
eq('about the same', chanceCmp(0.39, 0.40), 'about the same (39% there, 40% here)');
eq('better', chanceCmp(0.49, 0.38), 'better there (49% vs 38% here)');
eq('stop page in-day move to a lower chance', tMoveWhy({ visits: route, winFrom: hm(16), winTo: hm(16, 45), youFrom: hm(14), youTo: hm(14, 45), youLabel: '2:00 PM', tP: 0.30, youP: 0.38 }),
  'T moved it to a lower chance (38% at your 2:00 PM)');

// Wed's Details: every change once (North of Kelly and Oxbow were missing), true reasons
const T = '2026-12-03';
const fc = { params: { tz }, stats: { n_fc: 51, days: [{ light_only: false }] }, created_at: at('2026-12-01', '16:34') } as any;
const vis = (stop_id: string, name: string, d: string, t: string, p: number) => ({ stop_id, name, start: at(d, t), end: at(d, t), p_good: p });
const week: any = { at: 0, days: [
  { date: D, dayNumber: 6, run: fc, best: { visits: tWed }, mine: { visits: [vis('ox', 'Oxbow Bend', D, '07:10', 0.23), vis('nok', 'North of Kelly', D, '14:00', 0.38),
    vis('shane', 'Shane Cabins + Gros Ventre River', D, '14:45', 0.38), vis('cun1', 'Cunningham Cabin', D, '08:40', 0.23), vis('cun2', 'Cunningham Cabin', D, '16:30', 0.40)] } },
  { date: T, dayNumber: 7, run: fc, best: { visits: [vis('shane2', 'Shane Cabins + Gros Ventre River', T, '08:15', 0.32), vis('cun3', 'Cunningham Cabin', T, '10:15', 0.39),
    vis('nok2', 'North of Kelly', T, '13:45', 0.35)] }, mine: { visits: [] } },
] };
week.byDate = new Map(week.days.map((d: any) => [d.date, d]));
const planner: any = { run: fc, tiers: new Map(), week, nailed: new Set(), best: { visits: tWed } };
const changes: any[] = [
  { kind: 'added', stop_id: 'tp', name: 'Teton Point Turnout', was: null, now: '3:45 PM', fromDay: 7, p_good: 0.40 },
  { kind: 'added', stop_id: 'snake', name: 'Snake River Overlook', was: null, now: '4:30 PM', fromDay: null, p_good: 0.40 },
  { kind: 'skipped', stop_id: 'ox', name: 'Oxbow Bend', was: '7:10 AM', now: null, wasP: 0.23, dur: 75 },
  { kind: 'skipped', stop_id: 'cun1', name: 'Cunningham Cabin', was: '8:40 AM', now: null, wasP: 0.23, dur: 40 },
  { kind: 'skipped', stop_id: 'nok', name: 'North of Kelly', was: '2:00 PM', now: null, wasP: 0.38, dur: 45 },
  { kind: 'skipped', stop_id: 'shane', name: 'Shane Cabins + Gros Ventre River', was: '2:45 PM', now: null, wasP: 0.38, dur: 60 },
  { kind: 'skipped', stop_id: 'cun2', name: 'Cunningham Cabin', was: '4:30 PM', now: null, wasP: 0.40, dur: 40 },
];
const r = moveReasons(changes, planner, D);
console.log(r.join('\n'));
eq('one line per change, places once', r.length, 6);
eq('North of Kelly listed, lower said, your 2:00 PM', r.find(x => x.startsWith('North of Kelly')),
  'North of Kelly → Thu 1:45 PM instead: T moved it to a lower chance (35% there vs 38% here)');
eq('Shane: lower said', r.find(x => x.startsWith('Shane')),
  'Shane Cabins + Gros Ventre River → Thu 8:15 AM instead: T moved it to a lower chance (32% there vs 38% here)');
eq('Cunningham both visits, the better visit\'s time', r.find(x => x.startsWith('Cunningham')),
  'Cunningham Cabin (both visits) → Thu 10:15 AM instead: about the same (39% there, 40% at your 4:30 PM); your 4:30 PM goes to Snake River Overlook');
eq('Oxbow listed', r.find(x => x.startsWith('Oxbow')), 'Oxbow Bend: left out, 23% here; no other day ahead has it');
eq('never "frees this day"', r.some(x => x.includes('frees this day')), false);
// 10. R4-7: one count for the tile and the card: places in or out
eq('Wed count', changeCount(changes, week), { in: 2, out: 4, total: 6, moves: 0, fixed: 0 });
eq('chips = count', placeChanges(changes, week).filter(c => c.kind !== 'moved').length, 6);

// 3. R3-4 / T17: T's Snake River 4:30-5:15 PM ends after the 4:47 PM sunset; Teton Point (to 4:15 PM) does not
const dk = endsAfterDark([
  { name: 'Teton Point Turnout', start: Date.parse(at(D, '15:45')), end: Date.parse(at(D, '16:15')), lat: 43.80, lng: -110.69 },
  { name: 'Snake River Overlook', start: Date.parse(at(D, '16:30')), end: Date.parse(at(D, '17:15')), lat: 43.754, lng: -110.624 },
]);
eq('one row after dark', dk.map(x => x.name), ['Snake River Overlook']);
const ssMin = new Date(dk[0].sunset).toLocaleTimeString('en-US', { timeZone: tz, hour: 'numeric', minute: '2-digit' });
eq('sunset about 4:47 PM', /^4:4[6-8] PM$/.test(ssMin.replace(/[  ]/g, ' ')), true);

// 8. R4-3: three different shots named alike are told apart
eq('numbered repeats', numberRepeats(['barn from the north-east (your photo)', 'main barn', 'barn from the north-east (your photo)', 'barn from the north-east (your photo)']),
  ['barn from the north-east (your photo)', 'main barn', 'barn from the north-east (your photo) (2)', 'barn from the north-east (your photo) (3)']);

// 7. R4-2: Tell T's best day uses the app's rule (highest shown chance still ahead, ties to the earlier day), never a
// passed moment of today. Tue 9 PM Jackson: Tue's visits are over.
const now = Date.parse(at('2026-12-01', '21:00'));
const ox = [
  { date: '2026-12-01', rank: 0, stop_id: 'ox0', name: 'Oxbow Bend', start: at('2026-12-01', '15:30'), end: at('2026-12-01', '16:30'), p: 0.45 },
  { date: D, rank: 0, stop_id: 'ox', name: 'Oxbow Bend', start: at(D, '07:10'), end: at(D, '08:25'), p: 0.23 },
  { date: T, rank: 0, stop_id: 'ox2', name: 'Oxbow Bend', start: at(T, '07:30'), end: at(T, '08:30'), p: 0.26 },
];
eq('best ahead = Thu (Tue is over)', bestAhead(ox, '2026-12-01', now)?.date, T);
eq('shown chance: peaks first', shownChance({ peaks: 0.26, chance: 0.5, p_good: 0.1 }, null), 0.26);
eq('shown chance: sky over the stay', shownChance({ start: at(T, '10:15'), end: at(T, '11:00'), chance: 0.5 }, sky as any), 0.39);
eq('shown chance: calibrated last', shownChance({ chance: 0.5, p_good: 0.1 }, null), 0.5);

console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
