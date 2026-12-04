// The sources' count beside the CHANCE number (plannerWords peaksWords / peaksOutIn, round 5, 1 Dec 2026), and one
// reading of a long stay (stopPagePure judgeStay, S9). Run 5 showed "All 6 say peaks hidden" above "40% CHANCE ·
// Toss-up" (Shane Cabins, Wed 2:45 PM) and "peaks out in 2 of 6 forecasts" beside 47-49%: the count (sources with
// better-than-even odds) and the chance (their average) pointed different ways.
// npx esbuild tools/day_number/sky_words_test.ts --bundle --platform=node --outfile=/tmp/sw.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/sw.js
import { countDisagrees, peaksOutIn, peaksWords } from '../../src/services/plannerWords';
import { judgeStay } from '../../src/services/stopPagePure';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
eq('all 6 hidden beside 40% (Toss-up): lean (sweep 2 B-3)', peaksWords(0, 6, 40), 'all 6 lean hidden');
eq('both hidden beside 20%: lean', peaksWords(0, 2, 20), 'both lean hidden');
eq('2 of 6 out beside 47%: split', peaksOutIn(2, 6, 47), 'sources unsure about the peaks');
eq('5 of 6 hidden beside 23% (17% read, 6 off): unsure (round 13)', peaksWords(1, 6, 23), 'sources unsure about the peaks');
eq('5 of 6 hidden beside 19%: the count', peaksWords(1, 6, 19), '5 of 6 say peaks hidden');
eq('all 6 hidden beside 9%: the count', peaksWords(0, 6, 9), 'all 6 say peaks hidden');
eq('5 of 6 out beside 75%: the count', peaksWords(5, 6, 75), '5 of 6 say peaks out');
eq('4 of 6 out beside 33%: split', peaksWords(4, 6, 33), 'sources unsure about the peaks');
eq('3 of 6: split', peaksWords(3, 6, 50), 'sources unsure about the peaks');
eq('no chance given: the count', peaksWords(1, 6), '5 of 6 say peaks hidden');
eq('best window agrees', peaksOutIn(1, 6, 20), 'peaks out in 1 of 6 forecasts');
eq('tooltip unit', peaksOutIn(5, 7, 80, ''), 'peaks out in 5 of 7');
eq('disagree at the 40 line', [countDisagrees(2, 6, 37), countDisagrees(2, 6, 40)], [false, true]);
// judgeStay: Moulton barns Wed 8:00 AM-12:05 PM (245 min); the sky's best inside the stay is at 8:00 itself
const slot = (h: number, m: number, pct: number) => ({ t: `${h}:${m}`, pct });
const at = (s: { t: string }) => { const [h, m] = s.t.split(':').map(Number); return h * 60 + m; };
const wed = [slot(7, 45, 20), slot(8, 0, 30), slot(9, 0, 28), slot(11, 0, 25), slot(16, 0, 45)];
const r = judgeStay(wed, at, s => s.pct, 8 * 60, 245);
eq('long stay: judged over the stay, best at its start', [r.long, r.best?.min], [true, 480]);
eq('later best outside the stay ignored', judgeStay(wed, at, s => s.pct, 8 * 60, 245).best?.slot.pct, 30);
eq('short stay: read at its start', [judgeStay(wed, at, s => s.pct, 9 * 60 + 10, 30).long, judgeStay(wed, at, s => s.pct, 9 * 60 + 10, 30).best?.min], [false, 540]);
eq('Jenny Lake 10:45 AM-5:15 PM: best 4 PM inside the stay', judgeStay(wed, at, s => s.pct, 10 * 60 + 45, 390).best?.min, 960);
eq('no time: nothing', judgeStay(wed, at, s => s.pct, null, 60).long, false);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
if (fail) process.exit(1);
