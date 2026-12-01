// Round 9 of the walk-through fixes (emulator run 10, 1 Dec 2026): the pure rules behind the app fixes.
// npx esbuild tools/day_number/round9_test.ts --bundle --platform=node --outfile=/tmp/r9.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/r9.js
import { tileWords } from '../../src/services/plannerWords';
import { weatherFromT } from '../../src/services/stopPagePure';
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

console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
