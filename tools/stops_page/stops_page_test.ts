// Stops page lengths (services/placeLength): npx esbuild tools/stops_page/stops_page_test.ts --bundle --platform=node --outfile=/tmp/t.js && node /tmp/t.js
import { placeLength } from '../../src/services/placeLength';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
// Teton Live's real visits (read 1 Dec 2026); the walk-through was at 8 PM Mon 30 Nov Jackson time
const v = (date: string, t: string, m: number) => ({ date, time_label: t, minutes: m });
const sro = [v('2026-11-27', '2:44 PM', 45), v('2026-11-28', '7:05 AM', 100), v('2026-11-28', '7:15 AM', 30), v('2026-11-29', '7:45 AM', 30),
             v('2026-12-01', '9:30 AM', 30), v('2026-12-03', '9:45 AM', 45)];
const oxbow = [v('2026-11-27', '5:27 PM', 70), v('2026-11-30', '10:59 AM', 45), v('2026-12-03', '7:30 AM', 45)];
const cabin = [v('2026-11-27', '3:37 PM', 55), v('2026-12-01', '7:15 AM', 40), v('2026-12-02', '4:30 PM', 40)];
const mon8pm = { date: '2026-11-30', min: 20 * 60 };
eq('Snake River: Tue 30, Thu 45', placeLength(sro, mon8pm).text, '2 visits: 30-45 min');
eq('Oxbow: Thu 45 (not Fri 1h 10m)', placeLength(oxbow, mon8pm).text, '45 min');
eq('Cunningham: Tue + Wed 40 (not Fri 55)', placeLength(cabin, mon8pm).text, '40 min');
// Today's visit counts until it has ended: Mon 10:59 AM Oxbow (45 min) at 11:30 AM is still on
eq('today still on', placeLength(oxbow, { date: '2026-11-30', min: 11 * 60 + 30 }).ahead, 2);
eq('today ended', placeLength(oxbow, { date: '2026-11-30', min: 11 * 60 + 45 }).ahead, 1);
// Everything over: the last visit's length
eq('all over', placeLength(cabin, { date: '2026-12-05', min: 0 }).text, '40 min');
// Range over an hour
eq('long range', placeLength([v('2026-12-01', '7:00 AM', 40), v('2026-12-02', '7:00 AM', 90)], mon8pm).text, '2 visits: 40 min to 1h 30m');
eq('no lengths', placeLength([{ date: '2026-12-01', time_label: null, minutes: null }], mon8pm).text, null);
eq('no clock: every visit', placeLength(oxbow, null).text, '3 visits: 45 min to 1h 10m');
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
