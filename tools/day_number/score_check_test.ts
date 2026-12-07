// Score check (7 Dec 2026): the marks, the hour lines, T's record and the day review's line (services/scoreCheckPure).
// npx esbuild tools/day_number/score_check_test.ts --bundle --platform=node --outfile=/tmp/sc.js && node /tmp/sc.js
// (or: npx -y tsx tools/day_number/score_check_test.ts)
import {
  bandResult, bandText, cellMark, cleanReply, farOther, hourMark, hoursOf, nearSplit, recordFoot, reviewLine, seenText, sheetFoot,
  sheetLines, shortDate, showRecord, CheckHour,
} from '../../src/services/scoreCheckPure';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };

// The server's reply as t_score_check gives it: Teton Live, Mon 7 Dec 2026, 8-11 AM MT (real numbers: the 7 Jackson
// Hole cameras under low cloud, the 3 Idaho-side cameras clear above it; the vote said hidden), plus a clear hour on
// Sun 6 Dec, a split hour and an hour of Phil's own report.
const H = (date: string, hour: number, said: number | null, out: boolean, near: [number, number], far: [number, number], phil: string | null = null) => ({
  hr: `${date}T${String(hour + 7).padStart(2, '0')}:00:00+00:00`, date, hour, said, kind: 'earlyf', out,
  cams: near[0] + far[0], cams_out: near[1] + far[1], near_n: near[0], near_out: near[1], far_n: far[0], far_out: far[1], phil,
});
const raw = {
  tz: 'America/Denver', far_name: 'Idaho side',
  hours: [
    H('2026-12-06', 9, 87, true, [7, 7], [3, 3]),
    H('2026-12-07', 8, 62, false, [7, 0], [3, 3]),
    H('2026-12-07', 9, 33, false, [7, 0], [3, 3]),
    H('2026-12-07', 10, 28, false, [7, 0], [3, 3]),
    H('2026-12-07', 11, 26, false, [7, 0], [3, 3]),
    H('2026-12-07', 12, 40, false, [7, 3], [3, 1]),          // valley split (3 of 7 out)
    H('2026-12-07', 13, null, true, [7, 6], [3, 3]),         // no number from before the hour
    H('2026-12-07', 14, 55, true, [7, 1], [3, 0], 'out'),    // Phil said out: his word wins
    { hr: 'x', date: '2026-12-07', hour: 'bad', out: true }, // broken row: dropped
  ],
  record: { since: '2026-12-04', n: 31, bands: [{ lo: 80, hi: 100, n: 9, out: 9 }, { lo: 40, hi: 79, n: 1, out: 0 }, { lo: 0, hi: 39, n: 21, out: 0 }] },
};
const r = cleanReply(raw)!;
eq('broken rows dropped', r.hours.length, 8);
eq('no reply', cleanReply(null), null);
eq('old reply without hours', cleanReply({ tz: 'x' }), null);
const h = (date: string, hour: number) => r.hours.find(x => x.date === date && x.hour === hour)!;

// marks
eq('clear hour', hourMark(h('2026-12-06', 9)), 'ok');
eq('valley under cloud, Idaho clear: hidden', hourMark(h('2026-12-07', 8)), 'x');
eq('valley under cloud: far side saw it the other way', farOther(h('2026-12-07', 8)), true);
eq('3 of 7 out = split', nearSplit(h('2026-12-07', 12)), true);
eq('split hour is amber', hourMark(h('2026-12-07', 12)), 'part');
eq('6 of 7 out is not split', nearSplit(h('2026-12-07', 13)), false);
eq("Phil's report wins over a split", hourMark(h('2026-12-07', 14)), 'ok');
eq('2 cameras, one each way = split', nearSplit({ ...h('2026-12-07', 8), near_n: 2, near_out: 1 }), true);
eq('one camera never splits', nearSplit({ ...h('2026-12-07', 8), near_n: 1, near_out: 0 }), false);
eq('no far cameras: nothing the other way', farOther({ ...h('2026-12-07', 8), far_n: 0, far_out: 0 }), false);

// a weather-grid cell (morning = 7-11 AM)
const morning = hoursOf(r, '2026-12-07', [7, 8, 9, 10, 11]);
eq('cell hours (7 AM not graded)', morning.map(x => x.hour), [8, 9, 10, 11]);
eq('cell all hidden', cellMark(morning), 'x');
eq('cell all out', cellMark(hoursOf(r, '2026-12-06', [8, 9, 10])), 'ok');
eq('cell hidden then out = amber', cellMark(hoursOf(r, '2026-12-07', [11, 13])), 'part');
eq('cell with a split hour = amber', cellMark(hoursOf(r, '2026-12-07', [11, 12])), 'part');
eq('cell with nothing graded', cellMark(hoursOf(r, '2026-12-08', [8, 9])), null);
eq('no reply, no hours', hoursOf(null, '2026-12-07', [8]), []);

// the sheet
eq('sheet lines', sheetLines(morning).map(l => [l.time, l.said, l.seen, l.mark]), [
  ['8 AM', 'T said 62%', '✕ hidden from the valley', 'x'],
  ['9 AM', 'T said 33%', '✕ hidden from the valley', 'x'],
  ['10 AM', 'T said 28%', '✕ hidden from the valley', 'x'],
  ['11 AM', 'T said 26%', '✕ hidden from the valley', 'x'],
]);
eq('sheet foot: the valley explained once', sheetFoot(morning, r.far_name), ["Valley = your side's 7 cameras. The Idaho side saw the peaks clear."]);
eq('split + no number + report', sheetLines(hoursOf(r, '2026-12-07', [12, 13, 14])).map(l => `${l.time}|${l.said}|${l.seen}`), [
  '12 PM|T said 40%|~ hidden, valley split', '1 PM|T had no number|✓ peaks out', '2 PM|T said 55%|✓ peaks out · your report',
]);
eq('foot for split + report', sheetFoot(hoursOf(r, '2026-12-07', [12, 13, 14]), 'Idaho side'),
  ["Split = your side's cameras disagreed.", 'Your own sky report counts over the cameras.']);
eq('hidden everywhere: plain words, no foot', [seenText({ ...h('2026-12-07', 8), far_out: 0 }), sheetFoot([{ ...h('2026-12-07', 8), far_out: 0 }], 'Idaho side')],
  ['peaks hidden', []]);
eq('sheet label', sheetLines([h('2026-12-07', 8)])[0].label, '8 AM: T said 62%, hidden from the valley');
eq('noon / midnight hour names', sheetLines([{ ...h('2026-12-07', 8), hour: 12 }, { ...h('2026-12-07', 8), hour: 0, hr: '0' }]).map(l => l.time), ['12 AM', '12 PM']);

// T's record
eq('band words', r.record.bands.map(b => `${bandText(b)} · ${bandResult(b)}`), [
  'Said 80% or more · out 9 of 9 hours', 'Said 40–79% · out 0 of 1 hour', 'Said under 40% · out 0 of 21 hours',
]);
eq('empty band', bandResult({ lo: 40, hi: 79, n: 0, out: 0 }), 'no hours yet');
eq('record foot', recordFoot(r), 'Daylight hours since Fri 4 Dec, graded by the cameras');
eq('record shown', showRecord(r), true);
eq('record hidden with no graded hour', showRecord({ ...r, record: { since: '2026-12-29', n: 0, bands: r.record.bands } }), false);
eq('record hidden with no reply', showRecord(null), false);
eq('short date', [shortDate('2026-12-29'), shortDate('nope')], ['Tue 29 Dec', '']);

// the day review's line (visit start in minutes after midnight, trip time)
eq('7:15 AM visit before the first graded hour uses 8 AM', reviewLine(r, '2026-12-07', 7 * 60 + 15),
  { mark: 'x', text: 'T said 62% · peaks hidden from the valley', label: 'T said 62% · peaks hidden from the valley' });
eq('clear day visit', reviewLine(r, '2026-12-06', 9 * 60)?.text, 'T said 87% · peaks out');
eq('clear day mark', reviewLine(r, '2026-12-06', 9 * 60 + 40)?.mark, 'ok');
eq('split hour', reviewLine(r, '2026-12-07', 12 * 60 + 30)?.text, 'T said 40% · hidden, valley split');
eq('no number: no line', reviewLine(r, '2026-12-07', 13 * 60), null);
eq('report', reviewLine(r, '2026-12-07', 14 * 60 + 5)?.text, 'T said 55% · peaks out · your report');
eq('no time: no line', reviewLine(r, '2026-12-07', null), null);
eq('a day with nothing graded', reviewLine(r, '2026-12-05', 9 * 60), null);

const _typed: CheckHour = r.hours[0];
void _typed;
console.log(fail ? `${fail} FAILED` : 'all passed');
if (fail) process.exit(1);
