// The day number maths (plannerWords dayTen): npx esbuild tools/day_number/day_ten_test.ts --bundle --platform=node --outfile=/tmp/t.js && node /tmp/t.js
import { dayTen, tenText, tenVerdict } from '../../src/services/plannerWords';
const tiers: Record<string, string | null> = { g1: 'GOD', g2: 'GOD', s1: 'S', s2: 'S', s3: 'S', a1: 'A', a2: 'A', a3: 'A', b1: 'B', hotel: null };
const tierOf = (id: string) => tiers[id] ?? null;
const plan = (vs: [string, number | null][]) => ({ visits: vs.map(([stop_id, p_good]) => ({ stop_id, p_good })) }) as any;
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = typeof want === 'number' ? Math.abs(got - want) < 1e-9 : got === want; if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, got, 'want', want); };
// Today's real plans (28 Nov, Teton Live)
const sat = plan([['a1', 0.17], ['s1', 0.33], ['g1', 0.5], ['a2', 0.17], ['s2', 0.17], ['a3', 0.5], ['s3', 0.5]]);
const sun = plan([['a1', 0.71], ['s1', 0.14], ['b1', 0.27]]);
const mon = plan([['s2', 0.14], ['g2', 0.14], ['g1', 0.14], ['s3', 0.14]]);
eq('Sat value', dayTen(sat, tierOf), 10 * 2.34 / 7); eq('Sat shown', tenText(dayTen(sat, tierOf)), '3'); eq('Sat word', tenVerdict(dayTen(sat, tierOf)), 'long');
// Sun averages 3.73: round 10 rounds to the nearest (4) and the word is the number's band (Toss-up)
eq('Sun shown', tenText(dayTen(sun, tierOf)), '4'); eq('Sun word', tenVerdict(dayTen(sun, tierOf)), 'even');
eq('Mon shown', tenText(dayTen(mon, tierOf)), '1'); eq('Mon word', tenVerdict(dayTen(mon, tierOf)), 'long');
// Tiers do not enter: the same chances on A / B stops score the same as on GOD stops
eq('tier-blind', dayTen(plan([['a1', 0.9], ['b1', 0.8]]), tierOf), dayTen(plan([['g1', 0.9], ['g2', 0.8]]), tierOf));
eq('great A and B day shown (8.5 rounds to 9, round 10)', tenText(dayTen(plan([['a1', 0.9], ['b1', 0.8]]), tierOf)), '9');
// Unrated stops (hotel, gear) and stops with no chance are left out
eq('unrated left out', dayTen(plan([['hotel', 1], ['g1', 0.6]]), tierOf), 6);
eq('no chance left out', dayTen(plan([['g1', null], ['s1', 0.4]]), tierOf), 4);
// A stop visited twice counts once, at its better visit
eq('twice counts once', dayTen(plan([['g1', 0.2], ['g1', 0.8], ['s1', 0.4]]), tierOf), 6);
// A visit that is over (T's done) counts no more: emulator run 7, Tue 1 Dec, T's plan held its 7:15 AM Cunningham Cabin
// (done, 33%) beside Snake River 76% and Jenny Lake 77%: the day read 6 /10 Toss-up over cards of 76-77%
const tue = { visits: [{ stop_id: 's1', p_good: 0.33, done: true }, { stop_id: 'g1', p_good: 0.76 }, { stop_id: 's2', p_good: 0.77 }] } as any;
eq('done visit left out', dayTen(tue, tierOf), 7.65); eq('Tue shown (7.65 rounds to 8, round 10)', tenText(dayTen(tue, tierOf)), '8'); eq('Tue word', tenVerdict(dayTen(tue, tierOf)), 'good');
eq('only done visits: no number', dayTen({ visits: [{ stop_id: 's1', p_good: 0.33, done: true }] } as any, tierOf), null);
// Nothing rated on the plan: no number
eq('empty plan', dayTen(plan([]), tierOf), null); eq('empty text', tenText(null), '–'); eq('no plan', dayTen(undefined, tierOf), null);
eq('only unrated', dayTen(plan([['hotel', 1]]), tierOf), null);
// Ends and rounding
eq('all certain', tenText(dayTen(plan([['g1', 1], ['s1', 1]]), tierOf)), '10'); eq('all zero', tenText(dayTen(plan([['g1', 0], ['s1', 0]]), tierOf)), '0');
eq('6.5 shows 7, a Good bet day (round 10)', tenVerdict(6.5), 'good'); eq('6.5 shows 7', tenText(6.5), '7'); eq('6.4 shows 6, Toss-up', tenVerdict(6.4), 'even');
eq('7.0 shows 7, Good bet', tenText(7), '7'); eq('7.0 word', tenVerdict(7), 'good');
eq('3.5 shows 4, Toss-up (round 10)', tenVerdict(3.5), 'even'); eq('3.5 shows 4', tenText(3.5), '4'); eq('4.0 shows 4, Toss-up', tenText(4) + tenVerdict(4), '4even');
eq('0.4 shows 0, Skip', tenVerdict(0.4), 'skip'); eq('0.5 shows 1, Long shot (round 10)', tenVerdict(0.5), 'long'); eq('0.5 shows 1', tenText(0.5), '1'); eq('0.4 shows 0', tenText(0.4), '0');
eq('1.0 shows 1, Long shot', tenText(1) + tenVerdict(1), '1long');
console.log(fail ? `${fail} FAILED` : 'ALL PASS');

// Round 10: one rule, rounded to the nearest whole, and the word is the band of the number shown.
eq('3.9 shows 4, Toss-up', tenText(3.9) + tenVerdict(3.9), '4even'); eq('7.65 shows 8, Good bet', tenText(7.65) + tenVerdict(7.65), '8good');
eq('7.7 shows 8 (Tue, one 77% stop)', tenText(7.7), '8'); eq('3.4 shows 3', tenText(3.4) + tenVerdict(3.4), '3long');
for (let x = 0; x <= 10; x += 0.01) { const n = Number(tenText(x)); const band = n >= 7 ? 'good' : n >= 4 ? 'even' : n >= 1 ? 'long' : 'skip'; if (tenVerdict(x) !== band) eq(`word follows number at ${x.toFixed(2)}`, tenVerdict(x), band); }
