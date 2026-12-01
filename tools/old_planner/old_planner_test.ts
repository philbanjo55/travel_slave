// Old Planner day rules (services/oldPlanner): npx esbuild tools/old_planner/old_planner_test.ts --bundle --platform=node --outfile=/tmp/t.js && node /tmp/t.js
import { aheadDay, dayIsOver, dayLabel, dayTag, dayScores, moveWhyPlain, outOf10, tenPair } from '../../src/services/oldPlanner';
import { planKindPlain } from '../../src/services/plannerWords';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const st = (t: string, m: number, type = 'photo') => ({ time_label: t, duration_minutes: m, shot_type: type });
// Teton Live, Mon 30 Nov 2026 (the walk-through ran at 8:45 PM Jackson time)
const days = [
  { date: '2026-11-29', stops: [st('7:45 AM', 30)] },
  { date: '2026-11-30', stops: [st('6:25 AM', 30), st('3:30 PM', 60), st('4:45 PM', 30), st('7:30 PM', 90, 'logistics')] },
  { date: '2026-12-01', stops: [st('7:15 AM', 40)] },
];
const at845 = 20 * 60 + 45, at4pm = 16 * 60;
eq('Mon over at 8:45 PM (dinner is logistics)', dayIsOver(days[1], '2026-11-30', at845), true);
eq('Mon not over at 4 PM', dayIsOver(days[1], '2026-11-30', at4pm), false);
eq('Sun over', dayIsOver(days[0], '2026-11-30', at4pm), true);
eq('brief day at 8:45 PM is Tue', aheadDay(days, '2026-11-30', at845)?.date, '2026-12-01');
eq('brief day at 4 PM is Mon', aheadDay(days, '2026-11-30', at4pm)?.date, '2026-11-30');
eq('trip over', aheadDay(days, '2026-12-05', 0), null);
eq('a day with no timed shoot stop is not over today', dayIsOver({ date: '2026-11-30', stops: [st('7:30 PM', 90, 'logistics')] }, '2026-11-30', at845), false);
eq('label', dayLabel('2026-12-01'), 'Tue 1 Dec');
const run = (light: boolean) => ({ id: 'r', created_at: '', plan_date: '', params: {}, stats: { days: [{ light_only: light }] } }) as any;
eq('tag past', dayTag(true, run(false)), 'past'); eq('tag forecast', dayTag(false, run(false)), 'forecast');
eq('tag typical light', dayTag(false, run(true)), 'typical'); eq('tag no plan', dayTag(false, null), null);
const tierOf = (id: string) => ({ a: 'GOD', b: 'S', h: null } as any)[id] ?? null;
const plan = (vs: [string, number][], mean = 1) => ({ rank: 1, mean, visits: vs.map(([stop_id, p_good]) => ({ stop_id, p_good })) }) as any;
eq('scores', dayScores(plan([['a', 0.3], ['b', 0.1]]), plan([['a', 0.1]]), tierOf), { ten: 2, tenMine: 1, word: 'Long shot day' });
eq('your order worth nothing', dayScores(plan([['a', 0.3]]), plan([['a', 0.1]], 0), tierOf).tenMine, null);
eq('pair', tenPair(2.4, 1), '2/10 · your own list 1'); eq('pair same', tenPair(2.4, 2.2), '2/10'); eq('none', outOf10(null), '–');
// X4 (round 5): T's reasons on the Plans tab, seen in run 5 at 7:47 AM Tue 1 Dec
eq('a finished day is not named, the count goes', moveWhyPlain('moved here from your Fri, Nov 27: good in 0 of 6 forecasts today', '2026-12-01'), 'Moved here from another day');
eq('a day ahead is named by its weekday', moveWhyPlain('moved here from your Thu, Dec 3: good in 2 of 6 forecasts today', '2026-12-01'), 'Moved here from Thu');
eq('across New Year', moveWhyPlain('moved here from your Sat, Jan 2', '2026-12-30'), 'Moved here from Sat');
eq('nothing left', moveWhyPlain('good in 0 of 51 forecasts', '2026-12-01'), null);
eq('no version in the plan kind', planKindPlain({ stats: { step: 'morning', version: 'BM' } } as any), "T's morning re-plan");
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
