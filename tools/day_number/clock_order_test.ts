// Clock order, overlaps and drives between rows (tripClock), 1 Dec 2026:
// npx esbuild tools/day_number/clock_order_test.ts --bundle --platform=node --outfile=/tmp/co.js && node /tmp/co.js
import { clockOrder, overlapsOf, overlapsByList, driveBetween } from '../../src/services/dayOrder';
const labelMinutes = (label?: string | null) => {
  const m = (label ?? '').match(/^(\d+):(\d+)\s*(AM|PM)$/i); if (!m) return null;
  let h = parseInt(m[1], 10) % 12; if (m[3].toUpperCase() === 'PM') h += 12; return h * 60 + parseInt(m[2], 10);
};
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
// Teton Live Sat 28 Nov as stored (position order, duplicate positions from training_sync + Accept entries)
const sat = [
  ['Depart', '6:30 AM', 0], ['Snake River A', '7:05 AM', 100], ['Snake River B', '7:15 AM', 30], ['Chapel', '10:15 AM', 95],
  ['Teton Point', '8:15 AM', 20], ['Blacktail', '9:00 AM', 35], ['Shane', '12:10 PM', 60], ['North of Kelly A', '1:13 PM', 30],
  ['Skinny Skis', '2:04 PM', 30], ["Emily's Pond", '3:00 PM', 170], ['North of Kelly B', '12:30 PM', 30], ['Sleep', '5:58 PM', 0],
  ['Dinner', '7:30 PM', 90], ['Glacier View', '4:45 PM', 30],
].map(([name, time_label, duration_minutes], i) => ({ id: `s${i}`, name, time_label, duration_minutes })) as any[];
const o = clockOrder(sat, labelMinutes);
eq('Sat in clock order', o.map(x => x.time_label), ['6:30 AM', '7:05 AM', '7:15 AM', '8:15 AM', '9:00 AM', '10:15 AM', '12:10 PM', '12:30 PM', '1:13 PM', '2:04 PM', '3:00 PM', '4:45 PM', '5:58 PM', '7:30 PM']);
const ov = overlapsOf(o, labelMinutes);
const named = (i: number) => (ov.get(i) ?? []);
eq('Snake River A (7:05-8:45) overlaps B and Teton Point', named(1), ['Snake River B', 'Teton Point']);
eq("Emily's Pond (3:00-5:50) overlaps Glacier View", named(10), ['Glacier View']);
eq('Shane 12:10-1:10 overlaps North of Kelly B 12:30', named(6), ['North of Kelly B']);
eq('Depart (no length) overlaps nothing', ov.get(0), undefined);
eq('Sleep / Dinner fine', [ov.get(12), ov.get(13)], [undefined, undefined]);
// Rows with no time keep their place after the row before them
const noTime = clockOrder([{ id: 'a', time_label: null }, { id: 'b', time_label: '9:00 AM' }, { id: 'c', time_label: '7:00 AM' }, { id: 'd', time_label: null }] as any[], labelMinutes);
eq('untimed first row stays first, untimed row follows its row', noTime.map(x => x.id), ['a', 'c', 'b', 'd']);
// Drive between rows
const mon = [{ id: 'tpr', time_label: '12:18 PM', duration_minutes: 165 }, { id: 'swan', time_label: '3:08 PM', duration_minutes: 125, drive_override_minutes: 18 }] as any[];
eq('stored leg used when it is the row above; 5 min between', driveBetween(mon[0], mon[1], mon[0], null, labelMinutes), { min: 18, gap: 5 });
eq('stored leg hidden when the stored row above is another', driveBetween(mon[0], mon[1], { id: 'x' }, null, labelMinutes), { min: null, gap: 5 });
eq('matrix wins', driveBetween(mon[0], mon[1], null, new Map([['tpr>swan', 22]]), labelMinutes), { min: 22, gap: 5 });
// Overlaps on the merged timeline (NEW-1, round 5): only within one list. Teton Live Wed 2 Dec as seen in run 5: T adds
// the Moulton barns 7:00-11:05; Phil's Oxbow Bend 7:10 and Cunningham Cabin 8:40 are faded (T moved them); Phil's own
// Snake River 9:30 is kept; T moves Phil's Teton Point 8:15 to 12:00.
const wed = [
  { id: 'm', name: 'T.A. Moulton Barn', time_label: '7:00 AM', duration_minutes: 245 },
  { id: 'o', name: 'Oxbow Bend', time_label: '7:10 AM', duration_minutes: 60 },
  { id: 'c', name: 'Cunningham Cabin', time_label: '8:40 AM', duration_minutes: 40 },
  { id: 's', name: 'Snake River Overlook', time_label: '9:30 AM', duration_minutes: 30 },
  { id: 't', name: 'Teton Point Turnout', time_label: '12:00 PM', duration_minutes: 20 },
] as any[];
const kinds = [{ kind: 'added' }, { kind: 'skipped' }, { kind: 'skipped' }, { kind: 'same' }, { kind: 'moved', mineTime: '8:15 AM' }] as any[];
const wo = overlapsByList(wed, kinds, labelMinutes);
eq("T's Moulton overlaps only T's own kept row (Snake River), never the faded ones", wo.get(0), ['Snake River Overlook']);
eq("Phil's faded Oxbow 7:10-8:10 overlaps his Teton Point at his own 8:15? no; nothing on his list", wo.get(1), undefined);
eq("Phil's Snake River overlaps T's Moulton (T's list) only", wo.get(3), ['T.A. Moulton Barn']);
eq("Teton Point at T's 12:00 overlaps nothing; at Phil's 8:15 it touches nothing either", wo.get(4), undefined);
const kinds2 = [{ kind: 'added' }, { kind: 'skipped' }, { kind: 'skipped' }, { kind: 'same' }, { kind: 'moved', mineTime: '7:30 AM' }] as any[];
eq("Phil's own rows overlap each other, faded or not (T1): Oxbow 7:10 and his Teton Point at 7:30", overlapsByList(wed, kinds2, labelMinutes).get(1), ['Teton Point Turnout']);
eq('no kinds = every row is yours', overlapsByList(wed, null, labelMinutes).get(1), ['T.A. Moulton Barn']);
// Two rows of the same place are one stay (emulator run 7, Sat 28 Nov as stored: Snake River Overlook 7:05 AM for 100 min
// and 7:15 AM for 30 min, after an Accept): never "Overlaps Snake River Overlook" on each other; a row of another place
// inside either still overlaps it.
const sat2 = [
  { id: 'a', name: 'Snake River Overlook', time_label: '7:05 AM', duration_minutes: 100 },
  { id: 'b', name: 'Snake River Overlook', time_label: '7:15 AM', duration_minutes: 30 },
  { id: 'c', name: 'Teton Point Turnout', time_label: '8:15 AM', duration_minutes: 20 },
  { id: 'd', name: 'Blacktail Ponds Overlook', time_label: '9:00 AM', duration_minutes: 35 },
] as any[];
const s2 = overlapsOf(sat2, labelMinutes);
eq('same place 7:05 / 7:15: not each other, Teton Point inside the long one', s2.get(0), ['Teton Point Turnout']);
eq('the 7:15 row overlaps nothing', s2.get(1), undefined);
eq('Teton Point 8:15 overlaps the long Snake River row', s2.get(2), ['Snake River Overlook']);
eq('Blacktail fine', s2.get(3), undefined);
eq('same place by name, any case', overlapsOf([{ name: 'Oxbow Bend', time_label: '7:00 AM', duration_minutes: 60 }, { name: 'oxbow bend ', time_label: '7:30 AM', duration_minutes: 30 }] as any[], labelMinutes).size, 0);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
