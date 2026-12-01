// Round 9 of the walk-through fixes (emulator run 10, 1 Dec 2026): the pure rules behind the app fixes.
// npx esbuild tools/day_number/round9_test.ts --bundle --platform=node --outfile=/tmp/r9.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/r9.js
import { tileWords } from '../../src/services/plannerWords';
import { weatherFromT } from '../../src/services/stopPagePure';
import { drivePrev, shownList, driveBetween, overlapsByList } from '../../src/services/dayOrder';
let fail = 0;
const eq = (name: string, got: any, want: any) => {
  const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++;
  console.log(ok ? 'PASS' : 'FAIL', name, ok ? '' : `\n     got  ${JSON.stringify(got)}\n     want ${JSON.stringify(want)}`);
};
const t = (x: any) => ({ past: false, planned: true, changes: 0, moves: 0, ...x });

// Week tile words: today, morning differed but the rest matches T (Teton Live Tue 1 Dec, 2:05 PM)
eq('rest of today matches', tileWords(t({ earlier: true })), { text: 'rest matches', label: 'matches T from now on' });
eq('never "same"', /\bsame\b/.test(tileWords(t({ earlier: true })).text + tileWords(t({ earlier: true })).label), false);
eq('matches T', tileWords(t({})), { text: 'matches T', label: 'matches T' });
eq('the earlier part does not hide a change', tileWords(t({ earlier: true, changes: 2 })).text, '2 changes');
eq('one change', tileWords(t({ changes: 1 })).text, '1 change');
eq('new times', tileWords(t({ moves: 3 })).text, 'new times');
eq('done', tileWords(t({ past: true, earlier: true })).text, 'done');
eq('not planned', tileWords(t({ planned: false })).text, 'not planned');
eq('no tile', tileWords(null), { text: '', label: '' });
// the label a test reads as "matches T" must end with it only when the whole day matches
eq('rest label does not end with "matches T"', tileWords(t({ earlier: true })).label.endsWith('matches T'), false);

// Weather card plain facts (S1): while T's plan loads, on a T trip, not on a trip T does not plan
eq('loading on a planner build: plain', weatherFromT(true, null), true);
eq('plan for the day: plain', weatherFromT(true, { run: { id: 'r' }, week: null }), true);
eq('no plan this day, plans in the week: plain', weatherFromT(true, { run: null, week: { byDate: { size: 5 } } }), true);
eq('no plan anywhere: own rating', weatherFromT(true, { run: null, week: { byDate: { size: 0 } } }), false);
eq('no plan, week not read: own rating', weatherFromT(true, { run: null, week: null }), false);
eq('main app without the planner: own rating', weatherFromT(false, null), false);

// Drive lines only between rows on the same shown list (Teton Live, Wed 2 Dec 2026 as run 10 showed it, clock order):
// hotel, Oxbow Bend 7:10 (faded: T moved it to Thu), North of Kelly 7:30-8:00 (moved), T.A. Moulton 8:15 AM-12:20 PM
// (moved), Cunningham Cabin 8:40 (faded: T keeps the 4:30 PM visit), Skinny Skis Return 1:00 PM, Snake River 2:30 PM (added)
const mins = (label?: string | null) => {
  const m = (label ?? '').match(/^(\d+):(\d+)\s*(AM|PM)$/i); if (!m) return null;
  let h = parseInt(m[1], 10) % 12; if (m[3].toUpperCase() === 'PM') h += 12; return h * 60 + parseInt(m[2], 10);
};
const wed = [
  { id: 'hotel', name: 'Mountain Modern Motel — Depart', time_label: '6:15 AM' },
  { id: 'oxbow', name: 'Oxbow Bend', time_label: '7:10 AM', duration_minutes: 75 },
  { id: 'kelly', name: 'North of Kelly', time_label: '7:30 AM', duration_minutes: 30 },
  { id: 'moulton', name: 'T.A. Moulton Barn', time_label: '8:15 AM', duration_minutes: 245 },
  { id: 'cun', name: 'Cunningham Cabin', time_label: '8:40 AM', duration_minutes: 40 },
  { id: 'skis', name: 'Skinny Skis — Return', time_label: '1:00 PM', duration_minutes: 20 },
  { id: 'snake', name: 'Snake River Overlook', time_label: '2:30 PM', duration_minutes: 30 },
];
const kinds: any[] = [{ kind: 'same' }, { kind: 'skipped' }, { kind: 'moved' }, { kind: 'moved' }, { kind: 'skipped' }, { kind: 'same' }, { kind: 'added' }];
eq('shown list leaves the faded rows out', shownList(7, kinds), [0, 2, 3, 5, 6]);
eq('drive lines: from the shown row above; faded rows have none', drivePrev(7, kinds), [-1, -1, 0, 2, -1, 3, 5]);
eq('no kinds: every row from the row above', drivePrev(3, null), [-1, 0, 1]);
eq('all rows faded: no drive line', drivePrev(2, [{ kind: 'skipped' }, { kind: 'skipped' }]), [-1, -1]);
// the drive into Skinny Skis measures from the Moulton barns (ends 12:20 PM, 40 min gap), never from the faded Cunningham
const matrix = new Map([['moulton>skis', 22], ['cun>skis', 39], ['moulton>cun', 22]]);
const p5 = drivePrev(7, kinds)[5];
eq('Skinny Skis measured from Moulton', [wed[p5].id, driveBetween(wed[p5], wed[5], null, matrix, mins)], ['moulton', { min: 22, gap: 40 }]);
// before: row above in plain order = the faded Cunningham, "overlap" 3h 40m from Moulton to it
eq('old pairing named the faded row', driveBetween(wed[3], wed[4], null, matrix, mins).gap, -220);
// no drive line pairs with a faded row on either end
const pairs = drivePrev(7, kinds).map((p, i) => [p, i]).filter(([p]) => p >= 0);
eq('no drive line touches a faded row', pairs.some(([p, i]) => kinds[p].kind === 'skipped' || kinds[i].kind === 'skipped'), false);
// the overlap marks use the same shown list: Moulton 8:15-12:20 names no faded row
const ov = overlapsByList(wed, kinds, mins);
eq('Moulton overlaps no faded row', (ov.get(3) ?? []).filter(n => n === 'Oxbow Bend' || n === 'Cunningham Cabin'), []);

console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
