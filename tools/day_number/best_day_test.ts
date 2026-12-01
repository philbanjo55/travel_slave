// The one best-day rule (services/bestDay, round 5, 1 Dec 2026): the day still ahead with the place's HIGHEST shown chance,
// T's visits and Phil's own rows both counted. Real cases from emulator run 5 on Teton Live (today Tue 1 Dec):
// Shane Cabins: Phil's own Wed row 40% (Toss-up) vs T's Thu visit 37% -> Wed. Snake River Overlook: T's Wed visit 47% vs
// Phil's own Thu row 49% -> Thu. A day that is over never counts; a visit of today that has ended does not either.
// npx esbuild tools/day_number/best_day_test.ts --bundle --platform=node --outfile=/tmp/bd.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/bd.js
import { bestDayAhead, placeOnDay } from '../../src/services/bestDay';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const iso = (date: string, h: number, m = 0) => new Date(Date.parse(`${date}T00:00:00Z`) + ((h + 7) * 60 + m) * 60000).toISOString();
const v = (id: string, name: string, date: string, h: number, p: number, dur = 60) => ({ stop_id: id, name, date, trip_date: date, start: iso(date, h), end: iso(date, h, dur), p_good: p, booked: false });
const run = { id: 'r', created_at: '', plan_date: '', params: { tz: 'America/Denver' }, stats: {} } as any;
const day = (date: string, n: number, best: any[], mine: any[]) => ({ date, dayNumber: n, run, best: { rank: 1, visits: best }, mine: { rank: 0, visits: mine } });
const days = [
  day('2026-11-30', 4, [v('sh0', 'Shane Cabins', '2026-11-30', 9, 0.9)], []),                                  // over: never
  day('2026-12-01', 5, [v('sr1', 'Snake River Overlook', '2026-12-01', 9, 0.6)], [v('sr1', 'Snake River Overlook', '2026-12-01', 9, 0.6)]),
  day('2026-12-02', 6, [v('sr2', 'Snake River Overlook', '2026-12-02', 9, 0.47)], [v('sh2', 'Shane Cabins', '2026-12-02', 14, 0.40, 60)]),
  day('2026-12-03', 7, [v('sh3', 'Shane Cabins', '2026-12-03', 8, 0.37)], [v('sr3', 'Snake River Overlook', '2026-12-03', 9, 0.49)]),
] as any[];
const week = { days, byDate: new Map(days.map(d => [d.date, d])), at: 0 } as any;
const today = '2026-12-01';
const morning = new Date(iso(today, 7)), noon = new Date(iso(today, 12));
eq('Shane: your own Wed 40% beats T\'s Thu 37%', bestDayAhead(week, 'sh3', today, morning)?.date, '2026-12-02');
eq('Shane: the shown chance', bestDayAhead(week, 'sh3', today, morning)?.visit.p_good, 0.40);
eq('Shane: a past day (Mon 90%) never counts', bestDayAhead(week, ['sh0', 'sh2', 'sh3'], today, morning)?.date, '2026-12-02');
eq('Snake River at 7 AM: today 60% still ahead', bestDayAhead(week, 'sr2', today, morning)?.date, '2026-12-01');
eq('Snake River at noon: today ended, your own Thu 49% beats T\'s Wed 47%', bestDayAhead(week, 'sr2', today, noon)?.date, '2026-12-03');
eq('a day\'s entries: highest first, T and yours', placeOnDay(week, 'sr1', '2026-12-03').map(p => p.visit.p_good), [0.49]);
eq('tie goes to the earlier day', bestDayAhead({ ...week, days: [day('2026-12-02', 6, [v('a', 'A', '2026-12-02', 9, 0.5)], []), day('2026-12-03', 7, [v('a', 'A', '2026-12-03', 9, 0.5)], [])],
  byDate: new Map([['2026-12-02', day('2026-12-02', 6, [v('a', 'A', '2026-12-02', 9, 0.5)], [])], ['2026-12-03', day('2026-12-03', 7, [v('a', 'A', '2026-12-03', 9, 0.5)], [])]]) } as any, 'a', today)?.date, '2026-12-02');
eq('no visit ahead', bestDayAhead(week, 'nowhere', today, morning), null);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
if (fail) process.exit(1);
