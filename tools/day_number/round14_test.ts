// Round 14 (sixth independent review, run 17, Wed 2 Dec 2026 ~1-3 AM Jackson): the rules behind its items, on its cases.
// npx esbuild tools/day_number/round14_test.ts --bundle --platform=node --outfile=/tmp/r14.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/r14.js
import { tileReading } from '../../src/services/cameraAge';
import { replanSub, replanTitle } from '../../src/services/onePass';
import { dayChanges, fromDayOf, tStayFor } from '../../src/services/planner';
import { moveReasons } from '../../src/services/plannerDay';
import { overlapsByList } from '../../src/services/dayOrder';
import { stopWeatherAge } from '../../src/services/weather';
import { labelMinutes } from '../../src/services/planner';

let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), ok ? '' : `want ${JSON.stringify(want)}`); };
const tz = 'America/Denver';
const at = (d: string, hm: string) => new Date(`${d}T${hm}:00-07:00`).toISOString();
const W = '2026-12-02', T = '2026-12-03';

// 1. N6-7: Kelly's black live night picture with the 3:35 PM reading under it
eq('saved picture on show: its own reading', tileReading('Cloud on the hills', '3:35 PM', false), 'Cloud on the hills');
eq('live picture on show: the reading names its picture', tileReading('Cloud on the hills', '3:35 PM', true), 'Read on the 3:35 PM picture: cloud on the hills');
eq('live picture, reading with no time: nothing', tileReading('Cloud on the hills', null, true), null);

// 2. N6-4: the trip page's title and the buttons' line follow the server's mode
eq('today mode', [replanTitle('today'), replanSub('today')], ['Re-plan from now on', 'Today + rest of trip']);
eq('rest mode', [replanTitle('rest'), replanSub('rest')], ['Re-plan from tomorrow on', 'Tomorrow on']);
eq('not known: no "Tomorrow on" guess', [replanTitle(null), replanSub(null)], ['Re-plan from now on', 'From now on']);

// 3. N6-6: the stop pages name their weather
eq('stop weather age', stopWeatherAge(new Date(Date.now() - 8 * 3600_000).toISOString()), 'stop weather 8h old');

// 4. N6-2 / N6-3: Teton Live, Thu 3 Dec. T's Thu plan uses entries of Shane Cabins (28 Nov row), North of Kelly and Oxbow
// (30 Nov rows): your Thu list has Oxbow 7:30 AM (34%) and Snake River; Wed has Shane and North of Kelly.
const days: any[] = [
  { day_number: 2, date: '2026-11-28', stops: [{ id: 'shane28', name: 'Shane Cabins + Gros Ventre River', time_label: '7:00 AM', duration_minutes: 60 }] },
  { day_number: 4, date: '2026-11-30', stops: [{ id: 'nok30', name: 'North of Kelly', time_label: '8:00 AM', duration_minutes: 30 },
    { id: 'ox30', name: 'Oxbow Bend', time_label: '9:00 AM', duration_minutes: 60 }] },
  { day_number: 6, date: W, stops: [{ id: 'nokW', name: 'North of Kelly', time_label: '2:00 PM', duration_minutes: 30 },
    { id: 'shaneW', name: 'Shane Cabins + Gros Ventre River', time_label: '2:45 PM', duration_minutes: 60 },
    { id: 'cunA', name: 'Cunningham Cabin', time_label: '8:40 AM', duration_minutes: 40 }, { id: 'cunB', name: 'Cunningham Cabin', time_label: '4:30 PM', duration_minutes: 40 }] },
  { day_number: 7, date: T, stops: [{ id: 'oxT', name: 'Oxbow Bend', time_label: '7:30 AM', duration_minutes: 60 },
    { id: 'snT', name: 'Snake River Overlook', time_label: '7:05 AM', duration_minutes: 100 }] },
];
const thu = days[3];
const v = (stop_id: string, name: string, d: string, s: string, e: string, p: number) => ({ stop_id, name, start: at(d, s), end: at(d, e), p_good: p });
const bestT: any = { visits: [v('shane28', 'Shane Cabins + Gros Ventre River', T, '07:00', '08:00', 0.34), v('nok30', 'North of Kelly', T, '08:15', '08:45', 0.19),
  v('ox30', 'Oxbow Bend', T, '12:45', '13:45', 0.26), v('cunB', 'Cunningham Cabin', T, '11:30', '12:15', 0.26)] };
const mineT: any = { visits: [v('oxT', 'Oxbow Bend', T, '07:30', '08:30', 0.34), v('snT', 'Snake River Overlook', T, '07:05', '08:45', 0.40)] };
const ch = dayChanges(thu.stops, days, mineT, bestT, tz, () => 'S', null, W);
const by = (n: string) => ch.find(c => c.name.startsWith(n));
eq('Thu Oxbow: moved, with your 34% at 7:30 AM', [by('Oxbow')?.kind, by('Oxbow')?.was, by('Oxbow')?.wasP], ['moved', '7:30 AM', 0.34]);
eq('Thu Shane: from Wed (the day ahead with it on your list), not added', [by('Shane')?.kind, by('Shane')?.fromDay, by('Shane')?.fromStop], ['added', 6, 'shaneW']);
eq('Thu North of Kelly: from Wed', by('North')?.fromDay, 6);
eq('Thu Cunningham (own row on Wed): from Wed', by('Cunningham')?.fromDay, 6);
eq('no today given: the stop row own day (old callers)', fromDayOf({ stop_id: 'shane28', name: 'Shane Cabins + Gros Ventre River' }, thu.stops, days).day?.day_number, 2);
eq('a place on no day ahead: its own (past) day, so it reads as added', fromDayOf({ stop_id: 'x', name: 'Elk Ranch Flats' }, thu.stops,
  [...days, { day_number: 1, date: '2026-11-27', stops: [{ id: 'x', name: 'Elk Ranch Flats' }] }], W).day?.date, '2026-11-27');

// 5. N6-1: one rule for Cunningham's move (two visits on Wed: 8:40 AM 20%, 4:30 PM 56%): compared with the better one, named
const fc = { params: { tz }, stats: { n_fc: 51, days: [{ light_only: false }] }, created_at: at('2026-12-01', '21:24') } as any;
const wedMine: any = { visits: [v('cunA', 'Cunningham Cabin', W, '08:40', '09:20', 0.20), v('cunB', 'Cunningham Cabin', W, '16:30', '17:10', 0.56),
  v('nokW', 'North of Kelly', W, '14:00', '14:30', 0.51), v('shaneW', 'Shane Cabins + Gros Ventre River', W, '14:45', '15:45', 0.52)] };
const week: any = { at: 0, days: [
  { date: W, dayNumber: 6, run: fc, best: { visits: [] }, mine: wedMine },
  { date: T, dayNumber: 7, run: fc, best: bestT, mine: mineT } ] };
week.byDate = new Map(week.days.map((d: any) => [d.date, d]));
const wedP: any = { run: fc, tiers: new Map(), week, nailed: new Set(), best: { visits: [] } };
const rW = moveReasons([
  { kind: 'skipped', stop_id: 'cunA', name: 'Cunningham Cabin', was: '8:40 AM', now: null, wasP: 0.20, dur: 40 },
  { kind: 'skipped', stop_id: 'cunB', name: 'Cunningham Cabin', was: '4:30 PM', now: null, wasP: 0.56, dur: 40 },
] as any, wedP, W);
eq('Wed: the better visit, named', rW[0], 'Cunningham Cabin (both visits) → Thu 11:30 AM instead: T moved it to a lower chance (26% there vs 56% at your 4:30 PM)');
const thuP: any = { run: fc, tiers: new Map(), week, nailed: new Set(), best: bestT };
const rT = moveReasons([by('Cunningham')!], thuP, T);
eq('Thu: the same visit and number', rT[0], 'Cunningham Cabin from Wed at 11:30 AM: 26% here, vs 56% at your Wed 4:30 PM');
const rS = moveReasons([by('Shane')!], thuP, T);
eq('Thu Shane: from Wed, with your Wed time', rS[0], 'Shane Cabins + Gros Ventre River from Wed at 7:00 AM: 34% here, vs 52% at your Wed 2:45 PM');

// 6. N6-8: the faded Snake River 7:05 AM names Oxbow with your time, since the page draws Oxbow at T's 12:45 PM
const rows = [{ name: 'Snake River Overlook', time_label: '7:05 AM', duration_minutes: 100 }, { name: 'Oxbow Bend', time_label: '12:45 PM', duration_minutes: 60 }];
const ov = overlapsByList(rows, [{ kind: 'skipped' }, { kind: 'moved', mineTime: '7:30 AM' }], labelMinutes);
eq('faded row names the moved row at your time', ov.get(0), ['Oxbow Bend at 7:30 AM']);
eq('the moved row (at T\'s time) names nothing', ov.get(1), undefined);

// 7. T's lengths: Moulton 8:00 AM-12:15 PM on T's plan (your 245 min), ski return 1:00-1:30 PM (your 20)
const bestW: any = { visits: [v('moul', 'T.A. Moulton Barn, John Moulton Barn + Pink House', W, '08:00', '12:15', 0.36), { stop_id: 'ski', name: 'Skinny Skis — Return', booked: true, start: at(W, '13:00'), end: at(W, '13:30') }] };
eq('Moulton at T\'s length', tStayFor({ id: 'moul', name: 'x', time_label: '8:00 AM' }, bestW, tz), 255);
eq('ski return at T\'s length', tStayFor({ id: 'ski', name: 'Skinny Skis — Return', time_label: '1:00 PM' }, bestW, tz), 30);
eq('no T visit at that time: none', tStayFor({ id: 'moul', name: 'x', time_label: '2:00 PM' }, bestW, tz), null);

console.log(fail ? `${fail} FAILED` : 'ALL PASS');
