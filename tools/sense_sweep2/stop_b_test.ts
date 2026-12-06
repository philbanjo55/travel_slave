// Sweep 2, helper B (stop pages): npx esbuild tools/sense_sweep2/stop_b_test.ts --bundle --platform=node --outfile=/tmp/sb.js && node /tmp/sb.js
import { markWords, visitOver, weatherAgesLine, cloudHigh, staySkyLine, visitDayFrames, pictureDayClock, lateEndLine, trailTimeLine } from '../../src/services/stopPagePure';
import { peaksWords, peaksOutIn, sourcesLine } from '../../src/services/plannerWords';
import { placeLabels } from '../../src/components/planner/chartLabels';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, ok ? '' : `got ${JSON.stringify(got)} want ${JSON.stringify(want)}`); };

// #2 B-1 / B-15: a past visit Phil never marked
eq('unmarked: Not marked everywhere', markWords(null, null, '2026-12-01'), { pill: 'Not marked', line: 'Not marked', tile: 'Not marked' });
// #8 B-2: Glacier View, nailed Sat 28 Nov, seen on the Thu 3 Dec visit's page
eq('nailed on another day', markWords('nailed', '2026-11-28', '2026-12-03'), { pill: 'Nailed Sat', line: 'Nailed Sat 28 Nov', tile: 'Nailed' });
eq('nailed on this visit', markWords('nailed', '2026-11-28', '2026-11-28').pill, 'Nailed it');
eq('go back, other day', markWords('got', '2026-11-29', '2026-12-01'), { pill: 'Go back (Sun)', line: 'Go back for better (Sun 29 Nov)', tile: 'Go back' });
eq('mark with no day known', markWords('nailed', null, '2026-12-03').line, 'You marked it: Nailed it');

// over or not (trip clock 4:53 PM on Thu 3 Dec)
eq('past day over', visitOver('2026-12-01', 645, 1035, '2026-12-03', 1013), true);
eq('today, ended', visitOver('2026-12-03', 425, 510, '2026-12-03', 1013), true);
eq('today, ahead', visitOver('2026-12-03', 1050, 1080, '2026-12-03', 1013), false);
eq('tomorrow', visitOver('2026-12-04', 425, 510, '2026-12-03', 1013), false);

// #10 B-6: two ages, each with its source
const now = Date.parse('2026-12-03T23:53:00Z');
eq('two ages', weatherAgesLine('2026-12-03T15:56:00Z', '2026-12-03T23:06:00Z', now), "Peaks: forecast T used, 8 h old · numbers: 47 min old");
eq('numbers only', weatherAgesLine(null, '2026-12-03T23:06:00Z', now), 'Numbers: 47 min old');

// #12 B-10: Jenny Lake 100% cloud, low 57%: not "mostly high cloud"
eq('low 57: not high', cloudHigh(100, 57, 90), false);
eq('low 22, high 100: high cloud', cloudHigh(96, 22, 100), true);

// #9 B-3: 0 of 6 out beside 24% (8:45 AM) and beside 6% (8:55 AM)
eq('0 of 6 at 24%', peaksWords(0, 6, 24), 'all 6 lean hidden');
eq('0 of 6 at 6%', peaksWords(0, 6, 6), 'all 6 say peaks hidden');
eq('6 of 6 at 55%', peaksWords(6, 6, 55), 'all 6 lean out');
eq('6 of 6 at 80%', peaksWords(6, 6, 80), 'all 6 say peaks out');
eq('mixed far off: still unsure', peaksWords(2, 7, 40), 'sources unsure about the peaks');
eq('2 of 7 at 29%', peaksWords(2, 7, 29), '5 of 7 say peaks hidden');
eq('best-window words, 0 of 6 at 27%', peaksOutIn(0, 6, 27), 'all 6 lean hidden');
// #9 B-4: "Even at ..." carries its number
eq('even-at line has the number', staySkyLine('all 6 lean hidden', '7:45 AM', 27), "Even at 7:45 AM, your stay's best: 27% · all 6 lean hidden");
eq('good stay line', staySkyLine('4 of 6 say peaks out', '9:00 AM', 66), '4 of 6 say peaks out at 9:00 AM, best of your stay');
// #12 B-14: short sources line
eq('sources line short', sourcesLine(6).length < 90, true);
// #11 B-7: BEST at the chart's left edge (7:30 AM, first slot) and YOU 7:30 beside it must not share a row
{
  const w = 320;
  const labs = placeLabels([
    { key: 'best', text: 'BEST OF DAY', x: 2, right: true },
    { key: 'you', text: 'YOU 7:30', x: 6, right: false },
  ], w, []);
  const [a, b] = labs;
  const touch = a.left < b.left + b.text.length * 6.2 + 4 && b.left < a.left + a.text.length * 6.2 + 4 && a.top === b.top;
  eq('BEST and YOU do not overlap', touch, false);
  eq('BEST kept inside the chart', a.left >= 0, true);
  // a label near the right edge is pulled in, never past it
  const r = placeLabels([{ key: 't', text: 'T 4:30 PM', x: w - 3, right: false }], w, [])[0];
  eq('right label inside', r.left + r.text.length * 6.2 + 4 <= w, true);
}
// #14 B-13: Oxbow Bend Tue 1 Dec 10:45-11:45 AM MST, page opened Thu 3 Dec 4:53 PM MST
{
  const tz = 'America/Denver';
  const f = (code: string, iso: string) => ({ camera: { code }, frame: { taken_at: iso, captured_at: iso, url: 'u' } });
  const mid = Date.parse('2026-12-01T18:15:00Z');
  const lists = [
    [f('KELLY', '2026-12-01T18:37:00Z'), f('MOOSE', '2026-11-30T23:40:00Z')],   // Moose's newest before the time: the day before
    [f('KELLY', '2026-12-01T21:37:00Z'), f('MOOSE', '2026-12-01T21:40:00Z')],
  ];
  const got = visitDayFrames(lists, '2026-12-01', tz, mid);
  eq('visit day: Kelly nearest the visit', got.map(c => [c.camera.code, c.frame!.taken_at]), [['KELLY', '2026-12-01T18:37:00Z'], ['MOOSE', '2026-12-01T21:40:00Z']]);
  eq('no picture from that day', visitDayFrames([[f('KELLY', '2026-12-03T22:00:00Z')]], '2026-12-01', tz, mid), []);
  const now = Date.parse('2026-12-03T23:53:00Z');
  eq('picture today', pictureDayClock('2026-12-03T23:35:00Z', tz, now), 'Today 4:35 PM');
  eq('picture on the visit day', pictureDayClock('2026-12-01T18:37:00Z', tz, now), 'Tue 1 Dec 11:37 AM');
  eq('picture yesterday', pictureDayClock('2026-12-02T18:37:00Z', tz, now), 'Yesterday 11:37 AM');
}
// #7 B-16: Jenny Lake Tue 1 Dec 10:45 AM - 5:15 PM MST (43.75, -110.72); sunset ~4:47 PM
{
  const tz = 'America/Denver';
  const clk = (ms: number) => new Intl.DateTimeFormat('en-US', { timeZone: tz, hour: 'numeric', minute: '2-digit', hour12: true }).format(new Date(ms)).replace(/[\u00a0\u202f]/g, ' ');
  const a = Date.parse('2026-12-01T17:45:00Z'), b = Date.parse('2026-12-02T00:15:00Z');
  const ahead = lateEndLine(a, b, 43.75, -110.72, false, clk);
  eq('ends after sunset, with the time', /^Ends after sunset \(4:4\d PM\)$/.test(ahead ?? ''), true);
  eq('past tense when over', (lateEndLine(a, b, 43.75, -110.72, true, clk) ?? '').startsWith('Ended after sunset'), true);
  eq('in daylight: nothing', lateEndLine(a, Date.parse('2026-12-01T21:00:00Z'), 43.75, -110.72, false, clk), null);
  eq('no pin: nothing', lateEndLine(a, b, null, null, false, clk), null);
  eq('trail line names both', trailTimeLine('Ski', '~4 h', '6h 30m'), 'Ski ~4 h of a 6h 30m stop');
  eq('trail line, no stay', trailTimeLine('Hike', '~2 h', null), 'Hike ~2 h');
}
console.log(fail ? `${fail} FAILED` : 'all pass');
if (fail) process.exit(1);
