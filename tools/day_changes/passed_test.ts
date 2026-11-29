// Passed stops are no change on today (dayChanges nowMin). Run: npx esbuild tools/day_changes/passed_test.ts --bundle --platform=node --alias:react-native=<stub.js> --alias:@react-native-async-storage/async-storage=<stub.js> --outfile=/tmp/t.js && node /tmp/t.js
// stub.js: const p = new Proxy(function(){}, { get: (_, k) => k === "__esModule" ? true : p, apply: () => p }); module.exports = p;
import { dayChanges } from '../../src/services/planner';
const tz = 'America/Denver';
const day = [
  { id: 'a', name: 'Jenny Lake', time_label: '7:00 AM' },          // passed, not in T's plan
  { id: 'b', name: 'Snake River Overlook', time_label: '7:45 AM' }, // passed, T has it done at 7:45
  { id: 'c', name: 'Blacktail', time_label: '1:40 PM' },            // ahead, T skips it
];
const best: any = { visits: [
  { stop_id: 'b', name: 'Snake River Overlook', start: '2026-11-29T14:45:00Z', done: true },
  { stop_id: 'd', name: 'Willow Flats', start: '2026-11-29T19:45:00Z' },
] };
const tier = (_: string) => 'A';
const all = dayChanges(day, [], undefined, best, tz, tier).map(c => c.kind + ':' + c.name);
const now = dayChanges(day, [], undefined, best, tz, tier, 9 * 60 + 50).map(c => c.kind + ':' + c.name);
console.log('no clock :', all.join(', '));
console.log('at 9:50 :', now.join(', '));
if (now.some(x => x.includes('Jenny')) || !now.some(x => x.includes('Blacktail')) || !now.some(x => x.includes('Willow'))) { console.log('FAIL'); process.exit(1); }
console.log('PASS');
