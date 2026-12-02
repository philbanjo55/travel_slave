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
// Round 8 (NEW-1) checked a faded card only against times on screen; round 10 (R3-9) checks a faded row (Phil's own list)
// against Phil's own list at his own times, T's moved rows at the time Phil had them: Teton Point at Phil's 7:30 sits
// inside the faded Oxbow 7:10-8:10, so the faded Oxbow says so ("On your list it overlaps Teton Point Turnout").
eq("faded Oxbow names Teton Point at Phil's own 7:30 (round 10, R3-9)", overlapsByList(wed, kinds2, labelMinutes).get(1), ['Teton Point Turnout at 7:30 AM']);
// Round 8 cases as seen in run 9 (Teton Live, Wed 2 Dec and Thu 3 Dec):
// Wed: T moves Moulton to 8:15 AM-12:20 PM; Phil's Oxbow 7:10 and Cunningham 8:40 are faded. No mark names a faded row.
const wed9 = [
  { id: 'o', name: 'Oxbow Bend', time_label: '7:10 AM', duration_minutes: 60 },
  { id: 'm', name: 'T.A. Moulton Barn', time_label: '8:15 AM', duration_minutes: 245 },
  { id: 'c', name: 'Cunningham Cabin', time_label: '8:40 AM', duration_minutes: 40 },
  { id: 'c2', name: 'Cunningham Cabin', time_label: '4:30 PM', duration_minutes: 40 },
] as any[];
const k9 = [{ kind: 'skipped' }, { kind: 'moved', mineTime: '7:00 AM' }, { kind: 'skipped' }, { kind: 'same' }] as any[];
const w9 = overlapsByList(wed9, k9, labelMinutes);
eq("Wed: T's Moulton 8:15 (green) names no faded row", w9.get(1), undefined);
// round 10 (R3-9): on Phil's own list Moulton is at 7:00 AM-11:05 AM, so both faded rows clash with it
eq('Wed: faded Oxbow 7:10-8:10 names your Moulton (7:00 on your list)', w9.get(0), ['T.A. Moulton Barn at 7:00 AM']);
eq('Wed: faded Cunningham 8:40 names your Moulton (7:00 on your list)', w9.get(2), ['T.A. Moulton Barn at 7:00 AM']);
// Thu: Willow Flats 9:45-10:05 (on both lists) and Teton Point shown at T's 10:45-11:05: 40 min apart, no mark.
const thu9 = [
  { id: 'ox', name: 'Oxbow Bend', time_label: '8:30 AM', duration_minutes: 60 },
  { id: 'w', name: 'Willow Flats Overlook', time_label: '9:45 AM', duration_minutes: 20 },
  { id: 'sr', name: 'Snake River Overlook', time_label: '9:00 AM', duration_minutes: 30 },
  { id: 'tp', name: 'Teton Point Turnout', time_label: '10:45 AM', duration_minutes: 20 },
] as any[];
const kt9 = [{ kind: 'same' }, { kind: 'same' }, { kind: 'skipped' }, { kind: 'moved', mineTime: '9:50 AM' }] as any[];
const t9 = overlapsByList(thu9, kt9, labelMinutes);
eq('Thu: Willow 9:45-10:05 does not overlap Teton Point shown 10:45', t9.get(1), undefined);
eq('Thu: Oxbow 8:30 (plain) does not name the faded Snake River', t9.get(0), undefined);
eq('Thu: the faded Snake River 9:00-9:30 names the plain Oxbow 8:30-9:30 it overlaps', t9.get(2), ['Oxbow Bend']);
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
if (fail) process.exit(1);
