// Round 8 of the walk-through fixes (second independent review, 1 Dec 2026): the pure rules behind each fix.
// npx esbuild tools/day_number/round8_test.ts --bundle --platform=node --outfile=/tmp/r8.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/r8.js
import { earlierDiff, earlierDiffers, earlierWords } from '../../src/services/planner';
import { moveReasons, keptToday } from '../../src/services/plannerDay';
import { busyToday, gearBackWords, auditLines } from '../../src/services/weekAudit';
import { bestWindowOf, daylit, stayBestAt, judgeStay } from '../../src/services/stopPagePure';
import { skyOver } from '../../src/services/plannerWords';
import { tellHint } from '../../src/services/tellHint';
import { shotLabel } from '../../src/components/sun/sunStyle';
let fail = 0;
const eq = (name: string, got: any, want: any) => {
  const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++;
  console.log(ok ? 'PASS' : 'FAIL', name, ok ? '' : `\n     got  ${JSON.stringify(got)}\n     want ${JSON.stringify(want)}`);
};
const tz = 'America/Denver';
const labelMinutes = (label?: string | null) => {
  const m = (label ?? '').match(/^(\d+):(\d+)\s*(AM|PM)$/i); if (!m) return null;
  let h = parseInt(m[1], 10) % 12; if (m[3].toUpperCase() === 'PM') h += 12; return h * 60 + parseInt(m[2], 10);
};
const tier = (id: string) => ({ tag: 'B', snake: 'GOD', jenny: 'S', cun: 'A' } as any)[id] ?? 'A';

// NEWER-1: Teton Live, Tue 1 Dec 2026 at 11:45 AM. T's plan (morning re-plan, cameras): Cunningham 7:15 AM (done),
// Snake River 9:30, Jenny Lake 10:45 (other entries of those places). Your list: Taggart & Bradley 6:30 AM-1:10 PM,
// Snake River 9:30, Jenny Lake 10:45.
const tue = [
  { id: 'hotel', name: 'Mountain Modern Motel — Depart', time_label: '6:00 AM', shot_type: 'logistics' },
  { id: 'tag', name: 'Taggart & Bradley Lakes', time_label: '6:30 AM', duration_minutes: 400, shot_type: 'landscape' },
  { id: 'snake', name: 'Snake River Overlook', time_label: '9:30 AM', duration_minutes: 30, shot_type: 'landscape' },
  { id: 'jenny', name: 'Jenny Lake', time_label: '10:45 AM', duration_minutes: 390, shot_type: 'landscape' },
];
const bestTue: any = { visits: [
  { stop_id: 'cunT', name: 'Cunningham Cabin', start: '2026-12-01T14:15:00Z', end: '2026-12-01T15:15:00Z', done: true, p_good: 0 },
  { stop_id: 'snakeT', name: 'Snake River Overlook', start: '2026-12-01T16:30:00Z', end: '2026-12-01T17:15:00Z', p_good: 0.76 },
  { stop_id: 'jennyT', name: 'Jenny Lake', start: '2026-12-01T17:45:00Z', end: '2026-12-02T00:15:00Z', p_good: 0.77 },
] };
const e = earlierDiff(tue, bestTue, tz, tier, 11 * 60 + 45);
eq('Tue: T had Cunningham earlier', e.tOnly, [{ name: 'Cunningham Cabin', at: '7:15 AM' }]);
// round 15 (N7-4): Taggart (6:30 AM-1:10 PM) is still under way at 11:45 AM, so it is no longer "earlier today": the trip
// page fades it as a row T leaves out (planner dayChanges, begun), tested in round15_test.ts
eq('Tue: your list had Taggart earlier (under way: not earlier any more)', e.mineOnly, []);
eq('Tue: so the day does NOT match T', earlierDiffers(e), true);
eq('Tue: the words', earlierWords(e), "Earlier today T's plan had Cunningham Cabin (7:15 AM).");
eq('Tue at 1:30 PM: Taggart over, your list had it earlier', earlierDiff(tue, bestTue, tz, tier, 13 * 60 + 30).mineOnly, [{ name: 'Taggart & Bradley Lakes', at: '6:30 AM' }]);
const early: any = { visits: bestTue.visits.map((v: any) => ({ ...v, done: undefined })) };   // the evening plan: nothing done yet
eq('before the day starts nothing differs earlier', earlierDiffers(earlierDiff(tue, early, tz, tier, 5 * 60)), false);
eq('not today (no clock): nothing', earlierDiffers(earlierDiff(tue, bestTue, tz, tier, null)), false);
const same = [{ id: 'cun', name: 'Cunningham Cabin', time_label: '7:15 AM', duration_minutes: 60, shot_type: 'landscape' }, ...tue.slice(2)];
eq('your list = T all day: matches', earlierDiffers(earlierDiff(same, bestTue, tz, tier, 11 * 60 + 45)), false);

// NEWER-3 / NEWER-7: Wed (Cunningham 8:40 left out, T keeps 4:30 PM) and Thu (two Snake River visits left out).
const D2 = '2027-01-06', D3 = '2027-01-07';
const fc = { params: { tz }, stats: { days: [{ light_only: false }] } } as any;
const wk: any = { at: 0, days: [
  { date: D2, dayNumber: 6, run: fc, best: { visits: [{ stop_id: 'snakeW', name: 'Snake River Overlook', start: `${D2}T16:30:00Z`, p_good: 0.5 }] }, mine: { visits: [] } },
  { date: D3, dayNumber: 7, run: fc, best: { visits: [] }, mine: { visits: [{ stop_id: 's1', name: 'Snake River Overlook', start: `${D3}T15:00:00Z`, p_good: 0.35 }] } },
] };
wk.byDate = new Map(wk.days.map((d: any) => [d.date, d]));
const wed: any = { run: fc, tiers: new Map(), week: wk, nailed: new Set(), best: { visits: [
  { stop_id: 'cun430', name: 'Cunningham Cabin', start: `${D2}T23:30:00Z`, p_good: 0.5 },
] } };
eq('keptToday finds the 4:30 PM visit', keptToday(wed, 'cun840', 'Cunningham Cabin')?.stop_id, 'cun430');
const rW = moveReasons([{ kind: 'skipped', stop_id: 'cun840', name: 'Cunningham Cabin', was: '8:40 AM', now: null, wasP: 0.23 }], wed, D2);
eq('Wed: not "left out ... no better day"', rW, ['Cunningham Cabin 8:40 AM: T keeps the 4:30 PM visit instead (50% there vs 23% here)']);
const thu: any = { run: fc, tiers: new Map(), week: wk, nailed: new Set(), best: { visits: [] } };
const rT = moveReasons([
  { kind: 'skipped', stop_id: 's1', name: 'Snake River Overlook', was: '8:00 AM', now: null, wasP: 0.35 },
  { kind: 'skipped', stop_id: 's2', name: 'Snake River Overlook', was: '4:00 PM', now: null, wasP: 0.40 },
], thu, D3);
eq('Thu: one line for both visits', rT, ['Snake River Overlook (both visits) → Wed 9:30 AM instead: better there (50% vs 40% at your 4:00 PM)']);

// NEWER-4: places under way or still ahead today are never "left out" of T's week, on any day's bar.
const days = [{ date: '2026-12-01', stops: tue }, { date: '2026-12-02', stops: [
  { id: 'ret', name: 'Skinny Skis — Return', time_label: '1:00 PM', shot_type: 'logistics' },
] }];
const busy = busyToday(days, bestTue.visits, '2026-12-01', 11 * 60 + 45, Date.parse('2026-12-01T18:45:00Z'), labelMinutes);
eq('busy today: Taggart (under way) and Jenny (under way), not Snake River (over)', [...new Set(busy)].sort(), ['Jenny Lake', 'Taggart & Bradley Lakes']);
const missing: any = [{ place: 'Jenny Lake', tier: 'S', why: 'room', your_days: ['2026-12-01'] }, { place: 'Taggart & Bradley Lakes', tier: 'B', why: 'lower', your_days: ['2026-12-01'] }];
const au = auditLines(missing, '2026-12-02', busy, days);
eq('Wed bar: nothing left out', [au.big.length, au.lower.length, au.unknown.length], [0, 0, 0]);
// NEWER-5: the gear return time is the itinerary's Return row.
eq('gear back from the itinerary row', gearBackWords('2026-12-02 12:40', days), 'Wed 1:00 PM');
eq('gear back from the setting when there is no row', gearBackWords('2026-12-02 12:40', []), 'Wed 12:40 PM');

// NEWER-2: the day's best window and a stay's best moment are in daylight (Wed 2 Dec at the Moulton barns, sunset ~4:47 PM).
const lit = daylit(43.6655, -110.6627)!;
const slots = ['14:15', '18:00', '21:00', '23:30', '23:45', '00:00', '00:15'].map((hm, i) => {
  const day = hm < '06:00' ? '2026-12-03' : '2026-12-02';
  return { t: `${day}T${hm}:00Z`, pct: [30, 40, 45, 40, 50, 55, 60][i], good: 1, of: 6 };
});
const w = bestWindowOf(slots, lit);
eq('best window never after sunset (old rule picked 5:15 PM)', w && slots[w[0]].t, '2026-12-02T21:00:00Z');
eq('without the daylight rule: the dark slot', (() => { const x = bestWindowOf(slots, null); return x && slots[x[0]].t; })(), '2026-12-03T00:15:00Z');
const sky = slots.map(s => ({ t: s.t, out: s.pct }));
eq('a stay to 5:15 PM: best moment in daylight', stayBestAt(sky, Date.parse('2026-12-02T17:45:00Z'), Date.parse('2026-12-03T00:15:00Z'), lit), '2026-12-02T21:00:00Z');
eq('the card number over the stay: daylight only', skyOver({ slots: sky }, Date.parse('2026-12-02T17:45:00Z'), Date.parse('2026-12-03T00:15:00Z'), lit), 0.45);
const js = judgeStay(slots, s => Date.parse(s.t), s => s.pct, Date.parse('2026-12-02T17:45:00Z'), 390 * 60000, s => lit(s.t));
eq('judgeStay (long stay) keeps to daylight too', js.best?.slot.t, '2026-12-02T21:00:00Z');

// T20: Tell T's examples.
eq('today examples', tellHint(['Taggart', 'Jenny Lake'], 'today').includes('running an hour late'), true);
eq('a day ahead: no "running late" / "peaks are out" / "nailed"', /running|peaks are out|nailed/.test(tellHint(['Oxbow Bend', 'Willow Flats'], 'Thu')), false);
eq('a day ahead names the day', tellHint(['Oxbow Bend'], 'Thu').includes('skip Oxbow Bend on Thu'), true);
// S21: the automatic shot's name.
eq('main reads from the stop', shotLabel('main'), 'from the stop');
eq('other names kept', shotLabel('barn wide press'), 'barn wide press');

console.log(fail ? `${fail} FAILED` : 'ALL PASS');
if (fail) process.exit(1);
