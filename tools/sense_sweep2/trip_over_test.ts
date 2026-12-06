// Sweep 2 #1 trip-over rule (services/oldPlanner tripIsOver):
// npx esbuild tools/sense_sweep2/trip_over_test.ts --bundle --platform=node --outfile=/tmp/t.js && node /tmp/t.js
import { tripIsOver } from '../../src/services/oldPlanner';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const st = (t: string, m: number, type = 'photo') => ({ time_label: t, duration_minutes: m, shot_type: type });
// Teton Live's last two days (Wed 2 / Thu 3 Dec 2026); Thu ends with the flight (logistics)
const days = [
  { date: '2026-12-02', stops: [st('8:00 AM', 245), st('4:00 PM', 30)] },
  { date: '2026-12-03', stops: [st('7:05 AM', 30), st('9:45 AM', 30), st('3:05 PM', 60, 'logistics')] },
  { date: null, stops: [] },
];
const m = (h: number, mi = 0) => h * 60 + mi;
eq('Thu 4:58 PM (last stop done, flight is logistics): over', tripIsOver(days, '2026-12-03', m(16, 58)), true);
eq('Thu 9:00 AM: not over', tripIsOver(days, '2026-12-03', m(9)), false);
eq('Thu 10:14 AM (last shoot ends 10:15): not over', tripIsOver(days, '2026-12-03', m(10, 14)), false);
eq('Thu 10:15 AM: over', tripIsOver(days, '2026-12-03', m(10, 15)), true);
eq('Wed evening: not over (Thu ahead)', tripIsOver(days, '2026-12-02', m(20)), false);
eq('Fri after the trip: over', tripIsOver(days, '2026-12-04', 0), true);
eq('before the trip: not over', tripIsOver(days, '2026-11-20', 0), false);
eq('no dated days: not over', tripIsOver([{ date: null, stops: [] }], '2026-12-04', 0), false);
eq('nothing loaded: not over', tripIsOver(null, '2026-12-04', 0), false);
eq('last day with only the flight: not over that day', tripIsOver([{ date: '2026-12-03', stops: [st('3:05 PM', 60, 'logistics')] }], '2026-12-03', m(20)), false);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
