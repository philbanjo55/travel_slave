// Sweep 2 #2 Stops page counts (services/stopsTally + placeLength): "to shoot" only while a visit is ahead, then
// "not marked" (Phil's rule 8, 3 Dec 2026).
// npx esbuild tools/sense_sweep2/stops_tally_test.ts --bundle --platform=node --outfile=/tmp/t.js && node /tmp/t.js
import { rankGroups, tallyText } from '../../src/services/stopsTally';
import { placeLength } from '../../src/services/placeLength';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const v = (date: string, t: string, m: number) => ({ date, time_label: t, minutes: m });
const sro = [v('2026-11-29', '7:45 AM', 30), v('2026-12-03', '7:05 AM', 85)];
const barns = [v('2026-12-02', '8:00 AM', 245)];
const glacier = [v('2026-11-28', '9:00 AM', 40)];
const over = (vs: any[], now: any) => !!now && placeLength(vs, now).ahead === 0;
const thu5pm = { date: '2026-12-03', min: 17 * 60 }, wed1pm = { date: '2026-12-02', min: 13 * 60 };
const places = (now: any) => [
  { tier: 'GOD', status: null, over: over(sro, now) },
  { tier: 'GOD', status: null, over: over(barns, now) },
  { tier: 'GOD', status: 'nailed' as const, over: over(glacier, now) },
];
eq('last evening: GOD tally', tallyText(rankGroups(places(thu5pm))[0]), '2 not marked · 1 nailed');
eq('Wed 1 PM: barns over, Snake River ahead', tallyText(rankGroups(places(wed1pm))[0]), '1 to shoot · 1 not marked · 1 nailed');
eq('now not known: to shoot', tallyText(rankGroups(places(null))[0]), '2 to shoot · 1 nailed');
eq('got stays to redo after the trip', tallyText(rankGroups([{ tier: 'S', status: 'got', over: true }])[0]), '1 to redo');
eq('rank order', rankGroups([{ tier: 'B', status: null, over: false }, { tier: 'GOD', status: null, over: false }]).map(g => g.tier), ['GOD', 'B']);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
