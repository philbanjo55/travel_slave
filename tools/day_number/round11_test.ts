// Round 11 (emulator run 12, Tue 1 Dec 2026 ~5:45 PM Jackson, today's stops all over): the rules behind its four items.
// npx esbuild tools/day_number/round11_test.ts --bundle --platform=node --outfile=/tmp/r11.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/r11.js
import { dayIsOver, stopsOver, aheadDay } from '../../src/services/oldPlanner';
import { staySkyLine, stayBestWords } from '../../src/services/stopPagePure';
import { labelMinutes } from '../../src/services/planner';

let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), ok ? '' : `want ${JSON.stringify(want)}`); };

// 1. ONE "day over" rule: today is over once every shoot stop with a time has ended (not by the date alone)
const tue = [
  { time_label: '6:00 AM', duration_minutes: 0, shot_type: 'logistics' },
  { time_label: '6:30 AM', duration_minutes: 400, shot_type: 'landscape' },
  { time_label: '9:30 AM', duration_minutes: 30, shot_type: 'landscape' },
  { time_label: '10:45 AM', duration_minutes: 390, shot_type: 'landscape' },   // ends 5:15 PM
  { time_label: '6:00 PM', duration_minutes: 0, shot_type: 'logistics' },
  { time_label: '7:30 PM', duration_minutes: 90, shot_type: null },
];
const m = (h: number, mm = 0) => h * 60 + mm;
eq('Tue at 5:45 PM: over (stops), though the date is today', dayIsOver({ date: '2026-12-01', stops: tue }, '2026-12-01', m(17, 45)), true);
eq('Tue at 5:00 PM: Jenny Lake under way, not over', dayIsOver({ date: '2026-12-01', stops: tue }, '2026-12-01', m(17)), false);
eq('Tue at 5:15 PM exactly: over', dayIsOver({ date: '2026-12-01', stops: tue }, '2026-12-01', m(17, 15)), true);
eq('the trip page rule (labelMinutes) = the old Planner rule', [m(9), m(17, 14), m(17, 15), m(20)].map(n => stopsOver(tue, n, labelMinutes)),
   [m(9), m(17, 14), m(17, 15), m(20)].map(n => dayIsOver({ date: 'x', stops: tue }, 'x', n)));
eq('a day with no timed shoot stop is never over by the clock', stopsOver([{ time_label: '6:00 AM', shot_type: 'logistics' }], m(23)), false);
eq('yesterday is over whatever its stops', dayIsOver({ date: '2026-11-30', stops: [] }, '2026-12-01', m(1)), true);
eq('tomorrow is not over', dayIsOver({ date: '2026-12-02', stops: tue }, '2026-12-01', m(23, 59)), false);
const days = [{ date: '2026-12-01', stops: tue }, { date: '2026-12-02', stops: tue }, { date: '2026-11-30', stops: tue }];
eq('the day ahead after 5:15 PM Tue is Wed', aheadDay(days, '2026-12-01', m(17, 45))?.date, '2026-12-02');
eq('the day ahead at noon Tue is Tue', aheadDay(days, '2026-12-01', m(12))?.date, '2026-12-01');

// 4. the long stay's headline: a moment that is still a long shot leads with the time and says it is still not good
eq('8:00 AM stay, best at noon 17%', staySkyLine('5 of 6 say peaks hidden', '12:00 PM', 17), "Even at 12:00 PM, your stay's best moment: 5 of 6 say peaks hidden");
eq('split words at 30%', staySkyLine('Sources split on the peaks', '12:00 PM', 30), "Even at 12:00 PM, your stay's best moment: sources split on the peaks");
eq('a good moment keeps "best of your stay"', staySkyLine('5 of 6 say peaks out', '9:00 AM', 72), '5 of 6 say peaks out at 9:00 AM, best of your stay');
eq('40% is a Toss-up: best', staySkyLine('sources split on the peaks', '9:00 AM', 40), 'Sources split on the peaks at 9:00 AM, best of your stay');
eq('no chance known: not called best', staySkyLine('3 of 6 say peaks out', '9:00 AM', null), "Even at 9:00 AM, your stay's best moment: 3 of 6 say peaks out");
eq('the old words kept for the good case', stayBestWords(45), 'best of your stay');
// the headline never says "hidden ... best of your stay", nor "highest chance" beside a hidden count
for (const out of [0, 12, 39, 40, 77]) {
  const l = staySkyLine('5 of 6 say peaks hidden', '12:00 PM', out);
  eq(`out ${out}: no "highest chance"`, l.includes('highest chance'), false);
}

console.log(fail ? `FAIL ${fail}` : 'ALL PASS');
if (fail) process.exit(1);
