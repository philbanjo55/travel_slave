// Round 15 (seventh independent review, run 18, Wed 2 Dec 2026 ~9 AM Jackson): the rules behind its items, on its cases.
// npx esbuild tools/day_number/round15_test.ts --bundle --platform=node --outfile=/tmp/r15.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/r15.js
import { dayChanges, earlierDiff, tStaysTo } from '../../src/services/planner';
import { changeCount, darkPart, mineDarkPlaces, moveReasons, skipWhy } from '../../src/services/plannerDay';
import { mineLeftOut } from '../../src/services/plannerWeekPure';
import { gustKmhOf, rainChanceOf, endsAfterDark } from '../../src/services/stopPagePure';
import { auditLines } from '../../src/services/weekAudit';
import { pictureClock, readingLine, tileReading } from '../../src/services/cameraAge';
import { noTempText, tripMs } from '../../src/services/cardWeather';
import { tellHint } from '../../src/services/tellHint';
import { labelMinutes } from '../../src/services/planner';

let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), ok ? '' : `want ${JSON.stringify(want)}`); };
const tz = 'America/Denver';
const at = (d: string, hm: string) => new Date(`${d}T${hm}:00-07:00`).toISOString();
const W = '2026-12-02', T = '2026-12-03';
const v = (stop_id: string, name: string, d: string, s: string, e: string, p: number) => ({ stop_id, name, start: at(d, s), end: at(d, e), p_good: p });
const tierOf = (id: string) => (id === 'ski' ? null : 'A');

// Teton Live, Wed 2 Dec at 9:00 AM. Your Wed list and T's 8:56 AM camera re-plan (ba0f3058): Moulton 8:00-12:15, the ski
// return, Snake River 3:30 PM (from Thu), Cunningham 4:30 PM (your 4:30 entry); no visit of your 8:40 AM Cunningham.
const wed = [
  { id: 'ox', name: 'Oxbow Bend', time_label: '7:10 AM', duration_minutes: 75, shot_type: 'landscape' },
  { id: 'mo', name: 'T.A. Moulton Barn, John Moulton Barn + Pink House', time_label: '8:00 AM', duration_minutes: 245, shot_type: 'landscape' },
  { id: 'cunA', name: 'Cunningham Cabin', time_label: '8:40 AM', duration_minutes: 40, shot_type: 'landscape' },
  { id: 'nokW', name: 'North of Kelly', time_label: '2:00 PM', duration_minutes: 30, shot_type: 'landscape' },
  { id: 'shaneW', name: 'Shane Cabins + Gros Ventre River', time_label: '2:45 PM', duration_minutes: 60, shot_type: 'landscape' },
  { id: 'cunB', name: 'Cunningham Cabin', time_label: '4:30 PM', duration_minutes: 40, shot_type: 'landscape' },
];
const thuRows = [
  { id: 'snA', name: 'Snake River Overlook', time_label: '7:05 AM', duration_minutes: 100, shot_type: 'landscape' },
  { id: 'snB', name: 'Snake River Overlook', time_label: '9:45 AM', duration_minutes: 45, shot_type: 'landscape' },
  { id: 'wf', name: 'Willow Flats Overlook', time_label: '8:45 AM', duration_minutes: 30, shot_type: 'landscape' },
];
const days: any[] = [{ day_number: 6, date: W, stops: wed }, { day_number: 7, date: T, stops: thuRows }];
const bestW: any = { visits: [v('mo', 'T.A. Moulton Barn, John Moulton Barn + Pink House', W, '08:00', '12:15', 0.2),
  v('snB', 'Snake River Overlook', W, '15:30', '16:15', 0.36), v('cunB', 'Cunningham Cabin', W, '16:30', '17:15', 0.36)] };
const mineW: any = { visits: [v('mo', 'T.A. Moulton Barn, John Moulton Barn + Pink House', W, '08:00', '12:05', 0.2),
  v('cunA', 'Cunningham Cabin', W, '08:40', '09:20', 0.2), v('cunB', 'Cunningham Cabin', W, '16:30', '17:10', 0.36),
  v('nokW', 'North of Kelly', W, '14:00', '14:30', 0.30), v('shaneW', 'Shane Cabins + Gros Ventre River', W, '14:45', '15:45', 0.30)] };
const bestT: any = { visits: [v('snA', 'Snake River Overlook', T, '07:30', '09:15', 0.31), v('ox30', 'Cunningham Cabin', T, '09:30', '10:15', 0.31),
  v('shane28', 'Shane Cabins + Gros Ventre River', T, '11:45', '12:45', 0.30), v('nok30', 'North of Kelly', T, '13:45', '14:15', 0.27)] };
const mineT: any = { visits: [v('snA', 'Snake River Overlook', T, '07:05', '08:45', 0.27), v('snB', 'Snake River Overlook', T, '09:45', '10:30', 0.31),
  v('wf', 'Willow Flats Overlook', T, '08:45', '09:15', 0.31)] };
const fc = { params: { tz }, stats: { n_fc: 51, days: [{ light_only: false }] }, created_at: at(W, '08:56') } as any;
const week: any = { at: 0, days: [{ date: W, dayNumber: 6, run: fc, best: bestW, mine: mineW }, { date: T, dayNumber: 7, run: fc, best: bestT, mine: mineT }] };
week.byDate = new Map(week.days.map((d: any) => [d.date, d]));

// 1. N7-4 / R4-1: the 8:40 AM Cunningham, under way at 9:00 AM, is left out (faded, counted), Moulton (kept) is not
const ch = dayChanges(wed, days, mineW, bestW, tz, tierOf, 9 * 60, W);
const cA = ch.find(c => c.stop_id === 'cunA');
eq('N7-4: under way and left out = skipped, begun', [cA?.kind, cA?.begun], ['skipped', true]);
eq('N7-4: Moulton, under way and kept, is no change', ch.some(c => c.stop_id === 'mo'), false);
eq('N7-4: Oxbow, over at 9:00 AM, is no change', ch.some(c => c.stop_id === 'ox'), false);
eq('N7-4: the 4:30 PM Cunningham T keeps is no change', ch.some(c => c.stop_id === 'cunB'), false);
eq('N7-4: counted (fixed = Accept cannot change it)', changeCount(ch, week), { in: 1, out: 3, total: 4, moves: 0, fixed: 1 });
eq('N7-4: at 9:30 AM it is over: no change any more', dayChanges(wed, days, mineW, bestW, tz, tierOf, 9 * 60 + 30, W).some(c => c.stop_id === 'cunA'), false);
eq('N7-4: under way is not "earlier today"', earlierDiff(wed, bestW, tz, tierOf, 9 * 60).mineOnly.map(x => x.name), ['Oxbow Bend']);
eq('N7-4: over at 9:30 AM, it is "earlier today"', earlierDiff(wed, bestW, tz, tierOf, 9 * 60 + 30).mineOnly.map(x => x.name), ['Oxbow Bend', 'Cunningham Cabin']);

// 4. N7-5: one answer for the chip, the row, Details and the stop page
const pW: any = { run: fc, tiers: new Map(), week, nailed: new Set(), best: bestW, mine: mineW };
const pT: any = { run: fc, tiers: new Map(), week, nailed: new Set(), best: bestT, mine: mineT };
const sT = skipWhy(pT, 'snB', T, W, 'Snake River Overlook');
eq('N7-5: Thu 9:45 AM Snake River goes to Wed (your Wed list has none)', [sT.kind, (sT as any).to?.date], ['moved', W]);
const sW = skipWhy(pW, 'cunA', W, W, 'Cunningham Cabin');
eq('N7-5: Wed 8:40 AM Cunningham goes to Thu', [sW.kind, (sW as any).to?.date], ['moved', T]);
const pW2: any = { ...pW, week: { ...week, days: [week.days[0]], byDate: new Map([[W, week.days[0]]]) } };
const sK = skipWhy(pW2, 'cunA', W, W, 'Cunningham Cabin');
eq('N7-5: no other day: T keeps the 4:30 PM visit', [sK.kind, (sK as any).visit?.stop_id], ['kept', 'cunB']);
eq('N7-5: nailed first', skipWhy({ ...pW, nailed: new Set(['cunA']) }, 'cunA', W, W, 'Cunningham Cabin').kind, 'nailed');
const rT = moveReasons(dayChanges(thuRows, days, mineT, bestT, tz, tierOf, null, W), pT, T);
eq('N7-5: Thu Details say the same as the chip', rT.find(x => x.startsWith('Snake River Overlook') && x.includes('→ Wed')) != null, true);
eq('N7-5: no "T keeps the 7:30 AM visit" in Thu Details', rT.some(x => x.includes('T keeps the 7:30 AM visit')), false);

// 3. N6-1: Thu's Cunningham from Wed is compared with the Wed visit T leaves out (8:40 AM, 20%), not your best (36%)
eq('N6-1: Wed visit left out', [mineLeftOut(week, 'cunA', W)?.visit.stop_id, mineLeftOut(week, 'cunA', W)?.count], ['cunA', 2]);
const thuCh = dayChanges(thuRows, days, mineT, bestT, tz, tierOf, null, W);
const rC = moveReasons(thuCh.filter(c => c.name === 'Cunningham Cabin'), pT, T);
eq('N6-1: Thu line names your Wed 8:40 AM, 20%', rC[0], 'Cunningham Cabin from Wed at 9:30 AM: 31% here, vs 20% at your Wed 8:40 AM');
const rWc = moveReasons(ch.filter(c => c.stop_id === 'cunA'), pW, W);
eq('N6-1: Wed line, same visit and number', rWc[0].startsWith('Cunningham Cabin → Thu 9:30 AM instead: better there (31% vs 20% at your 8:40 AM)'), true);

// 2. N7-2: one rain chance: the middle of the centres (81), not UK Met Office's 33
const row = { precip_probability_pct: 33, wind_gusts_kmh: 10, raw: { consensus: { by_variable: { precipitation_probability: { median: 81 }, wind_gusts_10m: { median: 14 }, cloud_cover: { median: 99 } } } } };
eq('N7-2: rain chance = median', rainChanceOf(row), 81);
eq('N7-2: gust = median', gustKmhOf(row), 14);
eq('N7-2: no centres: the row', rainChanceOf({ precip_probability_pct: 33 }), 33);

// 5. N7-9: Willow Flats (your Thu list) is never on Wed's bar; on Thu its faded row says why, no second line
const aud = [{ place: 'Willow Flats Overlook', tier: 'A', why: 'lower' as const, your_days: [T] },
  { place: 'Jenny Lake', tier: 'S', why: 'room' as const, your_days: [] },
  { place: 'Moulton', tier: 'GOD', why: 'room' as const, your_days: [T] }];
const aW = auditLines(aud, W, wed.map(x => x.name), days, bestW.visits.map((x: any) => x.name));
eq('N7-9: Wed: no Willow Flats, no Thu GOD', [aW.lower.length, aW.big.map(x => x.place)], [0, ['Jenny Lake']]);
const aT = auditLines(aud, T, [...thuRows.map(x => x.name), 'Moulton'], days, bestT.visits.map((x: any) => x.name));
eq('N7-9: Thu: Willow Flats left to its row and chip; a GOD of your Thu list T leaves out keeps its warning', [aT.lower.length, aT.big.map(x => x.place)], [0, ['Jenny Lake', 'Moulton']]);
eq('N7-9: old callers (no held list) unchanged', auditLines(aud, W, wed.map(x => x.name), days).lower.map(x => x.place), ['Willow Flats Overlook']);

// 6. N7-6: a stuck camera's reading names its picture's time (with the day when not today), or nothing
eq('N7-6: stuck, with time', readingLine('Peaks hidden', 'Tue 12:37 PM', false, true), 'Read on the Tue 12:37 PM picture: peaks hidden');
eq('N7-6: stuck, no time: nothing', readingLine('Peaks hidden', null, false, true), null);
eq('N7-6: not stuck, saved picture: as before', readingLine('Peaks hidden', '9:37 AM', false), 'Peaks hidden');
eq('N7-6: overview tile, stuck', tileReading('Peaks hidden', '12:37 PM', false, true), 'Read on the 12:37 PM picture: peaks hidden');
eq('N7-6: picture a day old says its day', pictureClock('2026-12-01T19:37:00Z', tz, Date.parse('2026-12-02T16:45:00Z')), 'Tue 12:37 PM');
eq('N7-6: picture of today: time only', pictureClock('2026-12-02T15:37:00Z', tz, Date.parse('2026-12-02T16:45:00Z')), '8:37 AM');

// 7. N7-1: one end per visit (yours), T's longer stay said
eq('N7-1: Moulton, T stays to 12:15 PM', tStaysTo({ id: 'mo', name: 'T.A. Moulton Barn, John Moulton Barn + Pink House', time_label: '8:00 AM', duration_minutes: 245 }, bestW, tz), '12:15 PM');
eq('N7-1: same length: nothing', tStaysTo({ id: 'cunB', name: 'Cunningham Cabin', time_label: '4:30 PM', duration_minutes: 45 }, bestW, tz), null);
eq('N7-1: T 5 min longer (4:30 PM 40 vs 45): said', tStaysTo({ id: 'cunB', name: 'Cunningham Cabin', time_label: '4:30 PM', duration_minutes: 40 }, bestW, tz), '5:15 PM');

// 9. R3-4: after sunset, both times, and "on your list too"
const pos = { lat: 43.791, lng: -110.555 };
const dk = endsAfterDark([{ name: 'Cunningham Cabin', start: Date.parse(at(W, '16:30')), end: Date.parse(at(W, '17:15')), ...pos }]);
const mineDk = mineDarkPlaces(wed.map(r => ({ ...r, ...pos })), l => tripMs(W, labelMinutes(l), tz));
const part = dk.length ? darkPart(dk[0], tz, mineDk.has('cunningham cabin')).replace(/[  ]/g, ' ') : '';
eq('R3-4: words', /^Cunningham Cabin to 5:15 PM \(sunset 4:4\d PM, dark 5:1\d PM\), on your list too$/.test(part), true);
console.log('     ', part);
const dm = dk.length ? Math.round((dk[0].dark! - dk[0].sunset) / 60000) : null;
eq('R3-4: dark is civil dusk (30-34 min after sunset in early December at 43.8 N)', dm != null && dm >= 30 && dm <= 34, true);

// 10. N7-8: no temperature near T's 11:45 AM: said
const rows = [{ stop_id: 'a', forecast_valid_for: '2026-12-03 14:00:00+00', temperature_c: -5 }];
eq('N7-8: said', noTempText(null, rows, '11:45 AM'), 'no temperature for 11:45 AM');
eq('N7-8: a day with no stop weather: nothing', noTempText(null, [], '11:45 AM'), null);
eq('N7-8: a reading: nothing', noTempText(rows[0], rows, '7:05 AM'), null);

// 11. R3-8: Tell T names a stop ahead for "skip", a stop already begun for "nailed"
eq('R3-8: today', tellHint(['Snake River Overlook', 'Cunningham Cabin'], 'today', ['Oxbow Bend', 'T.A. Moulton Barn']),
  'dinner at 7 · skip Snake River Overlook today · running an hour late · peaks are out · nailed T.A. Moulton Barn · why is Snake River Overlook first?');
eq('R3-8: nothing begun yet: no "nailed"', /nailed/.test(tellHint(['Oxbow Bend'], 'today', [])), false);
eq('R3-8: nothing ahead: no "skip"', /skip|why is/.test(tellHint([], 'today', ['Oxbow Bend'])), false);
eq('R3-8: a day ahead: as before', tellHint(['Oxbow Bend'], 'Thu', null).includes('skip Oxbow Bend on Thu'), true);

console.log(fail ? `${fail} FAILED` : 'ALL PASS');
