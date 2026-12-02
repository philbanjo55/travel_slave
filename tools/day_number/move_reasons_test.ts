// Details reasons speak the one CHANCE number (plannerDay moveReasons, plannerWords countText), 1 Dec 2026.
// Emulator run 3 read "Snake River Overlook → Wed instead: about the same chance (24 of 51 forecasts there, about 5 in 10
// here)" beside cards that say 47%: three ways of counting on one screen. Now: "(47% there, 48% here)".
// npx esbuild tools/day_number/move_reasons_test.ts --bundle --platform=node --outfile=/tmp/mr.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/mr.js
import { lowerWhyLine, moveReasons } from '../../src/services/plannerDay';
import { countText, reasonText } from '../../src/services/plannerWords';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = got === want; if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, '\n    ', got, ok ? '' : `\n     want ${want}`); };
const tz = 'America/Denver';
const fc = { params: { tz }, stats: { n_fc: 51, days: [{ light_only: false }] } } as any;
const light = { params: { tz }, stats: { days: [{ light_only: true }] } } as any;
// Days in the future (so "today" never catches them) and one that is over.
const D1 = '2027-01-05', D2 = '2027-01-06', D3 = '2027-01-07', PAST = '2026-11-28';
const vis = (stop_id: string, name: string, p: number, n_good = 24) => ({ stop_id, name, start: `${D2}T16:30:00Z`, p_good: p, n_good, n_fc: 51 });
const week = {
  at: 0,
  days: [
    { date: PAST, dayNumber: 2, run: fc, best: { visits: [] }, mine: { visits: [vis('elk', 'Elk Ranch Flats', 0.2)] } },
    { date: D1, dayNumber: 5, run: fc, best: { visits: [] }, mine: { visits: [vis('snake', 'Snake River Overlook', 0.48), vis('shane', 'Shane Cabins', 0.401),
      vis('jenny', 'Jenny Lake', 0.38), vis('cun', 'Cunningham Cabin', 0.27)] } },
    { date: D2, dayNumber: 6, run: fc, best: { visits: [vis('snake2', 'Snake River Overlook', 0.47), vis('shane2', 'Shane Cabins', 0.40)] },
      mine: { visits: [vis('tp', 'Teton Point Turnout', 0.38)] } },
    { date: D3, dayNumber: 7, run: light, best: { visits: [vis('jenny2', 'Jenny Lake', 1.0)] }, mine: { visits: [] } },
  ],
} as any;
week.byDate = new Map(week.days.map((d: any) => [d.date, d]));
const planner = { run: fc, tiers: new Map(), week, nailed: new Set(), best: { visits: [
  { stop_id: 'tp', name: 'Teton Point Turnout', p_good: 0.41, move_why: 'moved from your 8:55 AM to 12:00 PM: good in 14 of 51 forecasts then vs 14 of 51 at your time' },
  { stop_id: 'elk', name: 'Elk Ranch Flats', p_good: 0.33, move_why: 'moved here from your Sat, Nov 28: good in 14 of 51 forecasts today' },
  { stop_id: 'barn', name: 'Moulton barns', p_good: 0.3, move_why: 'kept with its pair' },
] } } as any;
const r = moveReasons([
  { kind: 'skipped', stop_id: 'snake', name: 'Snake River Overlook', was: '9:30 AM', now: null, wasP: 0.48 },
  { kind: 'skipped', stop_id: 'shane', name: 'Shane Cabins', was: '3:30 PM', now: null, wasP: 0.401 },
  { kind: 'moved', stop_id: 'tp', name: 'Teton Point Turnout', was: '8:55 AM', now: '12:00 PM', p_good: 0.41, wasP: 0.38 },
  { kind: 'added', stop_id: 'elk', name: 'Elk Ranch Flats', was: null, now: '9:30 AM', fromDay: 2, p_good: 0.33 },
  { kind: 'added', stop_id: 'tp', name: 'Teton Point Turnout', was: null, now: '8:45 AM', fromDay: 6, p_good: 0.41 },
  { kind: 'skipped', stop_id: 'jenny', name: 'Jenny Lake', was: '10:45 AM', now: null, wasP: 0.38 },
  { kind: 'skipped', stop_id: 'cun', name: 'Cunningham Cabin', was: '7:15 AM', now: null, wasP: 0.27 },
  { kind: 'moved', stop_id: 'barn', name: 'Moulton barns', was: '8:00 AM', now: '7:00 AM', p_good: 0.3 },
] as any, planner, D1);
// round 12: the chances plainly, never "it frees this day for others" (nothing on T's plan here holds the time)
eq('about the same', r[0], 'Snake River Overlook → Wed 9:30 AM instead: about the same (47% there, 48% here)');
eq('same', r[1], 'Shane Cabins → Wed 9:30 AM instead: same chance (40%)');
eq('moved: T counts dropped', r[2], 'Teton Point Turnout 8:55 AM → 12:00 PM: 41% chance, vs 38% at your time');
eq('added from a day that is over: not named', r[3], 'Elk Ranch Flats added at 9:30 AM: 33% chance');
eq('added from a day ahead', r[4], 'Teton Point Turnout from Wed at 8:45 AM: 41% here, vs 38% at your Wed 9:30 AM');
eq('other day typical light', r[5], 'Jenny Lake → Thu 9:30 AM instead: no forecast there yet (typical light), 38% here');
eq('left out', r[6], 'Cunningham Cabin: left out, 27% here; no other day ahead has it');
eq("T's own words without counts kept", r[7], 'Moulton barns: kept with its pair');
const all = r.join(' | ');
eq('no member counts anywhere', /\d+ of \d+ forecasts|in 10 forecasts/.test(all), false);
eq('countText', countText({ p_good: 0.474, n_good: 24, n_fc: 51 }, fc), '47% chance');
eq('countText typical', countText({ p_good: 0.4 }, light), '4 in 10 typical days');
eq('reasonText', reasonText({ p_good: 0.47 }, fc), '47% chance the peaks are out');
// NEW-6 (round 5): T's day below your own list says why in one line.
const big = { kind: 'skipped', stop_id: 'cun', name: 'Cunningham Cabin', was: '8:40 AM', now: null, wasP: 0.2 } as any;
const week2 = { ...week, days: [...week.days, { date: '2027-01-08', dayNumber: 8, run: fc, best: { visits: [vis('cun8', 'Cunningham Cabin', 0.47)] }, mine: { visits: [] } }] } as any;
week2.byDate = new Map(week2.days.map((d: any) => [d.date, d]));
eq('a stop taken to a better day', lowerWhyLine([big], { ...planner, week: week2 }, D1), "T moves Cunningham Cabin to Fri, where it's 47% vs 20% here");
eq('a stop moved to a worse time of the day (run 5, Thu)', lowerWhyLine([
  { kind: 'skipped', stop_id: 'snake', name: 'Snake River Overlook', was: '9:30 AM', now: null, wasP: 0.49 },
  { kind: 'moved', stop_id: 'tp', name: 'Teton Point Turnout', was: '8:55 AM', now: '12:00 PM', p_good: 0.40, wasP: 0.49 },
] as any, planner, D1), 'T moves Teton Point Turnout to 12:00 PM, a lower chance: 40% vs 49% at your time');
eq('else the general reason', lowerWhyLine([], planner, D1), 'T saves big subjects for better days');
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
