// Sweep 2 #3 drive line overlap size (services/dayOrder driveBetween / driveWords; N8-2):
// npx esbuild tools/sense_sweep2/drive_overlap_test.ts --bundle --platform=node --outfile=/tmp/t.js && node /tmp/t.js
import { driveBetween, driveWords } from '../../src/services/dayOrder';
import { parseTimeLabel } from '../../src/utils/sunEngine';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const mins = (l?: string | null) => parseTimeLabel(l ?? '');
const r = (id: string, t: string, d: number | null) => ({ id, time_label: t, duration_minutes: d });
const say = (a: any, b: any, drive: number) => { const x = driveBetween(a, b, null, new Map([[`${a.id}>${b.id}`, drive]]), mins); return driveWords(x.min!, x.gap, x.overlap).text; };
// Teton Live screens of 3 Dec 2026 (sweep 2, A-3)
eq('Sun: Snake River 7:45-8:15 inside Jenny Lake 7:00 AM-1:30 PM', say(r('j', '7:00 AM', 390), r('s', '7:45 AM', 30), 18), '18 min drive, but the stops overlap by 30 min');
eq('Wed: Cunningham 8:40-9:20 inside Moulton 8:00 AM-12:05 PM', say(r('m', '8:00 AM', 245), r('c', '8:40 AM', 40), 22), '22 min drive, but the stops overlap by 40 min');
eq('Mon: Shane 3:30-4:30 after Swan Lake 3:08-5:13 PM', say(r('w', '3:08 PM', 125), r('h', '3:30 PM', 60), 50), '50 min drive, but the stops overlap by 1h');
eq('partial: B runs past A (A 8-9, B 8:30-10)', say(r('a', '8:00 AM', 60), r('b', '8:30 AM', 90), 10), '10 min drive, but the stops overlap by 30 min');
eq('no-length row starting inside A arrives late', say(r('a', '4:00 PM', 60), r('z', '4:45 PM', null), 20), '20 min drive, arrives 35 min late');
eq('drive longer than the gap', say(r('a', '4:00 PM', 20), r('z', '4:25 PM', null), 41), '41 min drive, arrives 36 min late');
eq('drive that fits', say(r('a', '8:00 AM', 30), r('b', '9:00 AM', 30), 20), '20 min');
eq('no overlap key when the gap is fine', driveBetween(r('a', '8:00 AM', 30), r('b', '9:00 AM', 30), null, null, mins), { min: null, gap: 30 });
eq('old callers (no overlap): -gap', driveWords(22, -220).text, '22 min drive, but the stops overlap by 3h 40m');
eq('history: minutes only', driveWords(18, null).text, '18 min');
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
