// Look-around fixes (5 Dec 2026, docs/tests/look_around_2026-12-05.md): wherever a word or a count stood where T's chance
// was loaded, the number shows. Pure parts only: best day from forecast days (#7), the Stops page's "No forecast yet",
// the Better chip on a real gain with its number (#2), the faded row's numbers (#1), the stop page reading the row's own
// time off the day curve (#4 / #5), Morning / Afternoon with the % (#9).
// npx esbuild tools/day_number/look_around_test.ts --bundle --platform=node --outfile=/tmp/la.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/la.js
import { bestDayAhead, bestDayRead } from '../../src/services/bestDay';
import { goneNumbers } from '../../src/services/plannerDay';
import { rowChance } from '../../src/services/stopPagePure';
import { stopHint } from '../../src/services/stopHint';
import { skyParts } from '../../src/services/daySky';
import { betterDays } from '../../src/services/bestDay';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const tz = 'America/Denver';
const iso = (date: string, h: number, m = 0) => new Date(Date.parse(`${date}T00:00:00Z`) + ((h + 7) * 60 + m) * 60000).toISOString();
const v = (id: string, name: string, date: string, h: number, p: number) => ({ stop_id: id, name, date, trip_date: date, start: iso(date, h), end: iso(date, h, 60), p_good: p, booked: false });
const fc = { id: 'f', created_at: '', plan_date: '', params: { tz }, stats: { days: [{ light_only: false }] } } as any;
const typ = { id: 't', created_at: '', plan_date: '', params: { tz }, stats: { days: [{ light_only: true }] } } as any;
const day = (date: string, n: number, run: any, best: any[]) => ({ date, dayNumber: n, run, best: { rank: 1, visits: best }, mine: { rank: 0, visits: [] } });
const mk = (days: any[]) => ({ days, byDate: new Map(days.map(d => [d.date, d])), at: 0 }) as any;
const today = '2026-12-05', morning = new Date(iso(today, 6));

// #7: a typical-light day (93% on typical light) never beats a forecast day (61%)
const w1 = mk([
  day('2026-12-05', 1, fc, [v('sr', 'Snake River Overlook', '2026-12-05', 9, 0.23)]),
  day('2026-12-06', 2, fc, [v('sr', 'Snake River Overlook', '2026-12-06', 9, 0.61)]),
  day('2026-12-08', 4, typ, [v('sr', 'Snake River Overlook', '2026-12-08', 9, 0.93)]),
]);
eq('#7 best day is the forecast day, not the typical-light 93%', bestDayAhead(w1, 'sr', today, morning)?.date, '2026-12-06');
// the real Grand Teton trip now: every day ahead on typical light -> no best day, "No forecast yet"
const w2 = mk([day('2026-12-29', 1, typ, [v('sr', 'Snake River Overlook', '2026-12-29', 9, 0.9)]), day('2026-12-30', 2, typ, [v('sr', 'Snake River Overlook', '2026-12-30', 9, 0.95)])]);
eq('#7 all typical: no best day', bestDayRead(w2, 'sr', today, morning), { top: null, typicalOnly: true });
eq('#7 place nowhere ahead: no best day, not "No forecast yet"', bestDayRead(w1, 'nowhere', today, morning), { top: null, typicalOnly: false });

// #2: Better chip on a real gain (>= 10 points and >= 40%), whatever the words; the number on the chip
const byStop = new Map([['sr', w1.days[0].best.visits[0]]]);
const bd = betterDays(w1, byStop as any, today, fc, morning);
eq('#2 23% -> Wed 61%: a chip (Sun)', bd.get('sr') && { date: bd.get('sr')!.date, p: bd.get('sr')!.p_good }, { date: '2026-12-06', p: 0.61 });
const w3 = mk([day('2026-12-05', 1, fc, [v('a', 'A', '2026-12-05', 9, 0.41)]), day('2026-12-06', 2, fc, [v('a', 'A', '2026-12-06', 9, 0.68)])]);
eq('#2 41% -> 68% (both Toss-up): now a chip', betterDays(w3, new Map([['a', w3.days[0].best.visits[0]]]) as any, today, fc, morning).has('a'), true);
const w4 = mk([day('2026-12-05', 1, fc, [v('a', 'A', '2026-12-05', 9, 0.39)]), day('2026-12-06', 2, fc, [v('a', 'A', '2026-12-06', 9, 0.40)])]);
eq('#2 39% -> 40% (word line crossed, 1 point): no chip', betterDays(w4, new Map([['a', w4.days[0].best.visits[0]]]) as any, today, fc, morning).has('a'), false);
const w5 = mk([day('2026-12-05', 1, fc, [v('a', 'A', '2026-12-05', 9, 0.10)]), day('2026-12-06', 2, fc, [v('a', 'A', '2026-12-06', 9, 0.35)])]);
eq('#2 10% -> 35% (other day still a long shot): no chip', betterDays(w5, new Map([['a', w5.days[0].best.visits[0]]]) as any, today, fc, morning).has('a'), false);
eq('#2 only typical days ahead: no chip', betterDays(mk([day('2026-12-05', 1, fc, [v('sr', 'Snake River Overlook', '2026-12-05', 9, 0.2)]), w2.days[0]]),
  new Map([['sr', v('sr', 'Snake River Overlook', '2026-12-05', 9, 0.2)]]) as any, today, fc, morning).has('sr'), false);
const planner = { run: fc, mine: { rank: 0, visits: [] }, best: w1.days[0].best, byStop, betterDay: bd, tiers: new Map([['sr', 'GOD']]), changed: new Set(), week: w1 } as any;
eq('#2 chip text keeps "Better <Day>" and shows the %', stopHint('sr', planner, 'Snake River Overlook', '9:00 AM')?.chip, 'Better Sun · 61%');

// #1: the faded row's numbers, in their own Text: "23% here · Sun 61%"
// (the line names the day plannerWeekPure movedTo picks; the number is that day's)
const w1f = mk(w1.days.slice(0, 2));
const p1 = { run: fc, mine: { rank: 0, visits: [] }, best: { rank: 1, visits: [] }, tiers: new Map([['sr', 'GOD']]), week: w1f } as any;
eq('#1 here + T\'s day', goneNumbers(p1, 'sr', today, today, 0.23, 'Snake River Overlook'), '23% here · Sun 61%');
eq('#1 no own chance: T\'s day only', goneNumbers(p1, 'sr', today, today, null, 'Snake River Overlook'), 'Sun 61%');
eq('#1 never a bare "NN%" (e2e PF_PCT)', /^\d+%$/.test(goneNumbers(p1, 'sr', today, today, null, 'Snake River Overlook') ?? ''), false);
eq('#1 nailed: nothing', goneNumbers({ ...p1, nailed: new Set(['sr']) }, 'sr', today, today, 0.23, 'Snake River Overlook'), null);
eq('#1 shown day typical: nothing', goneNumbers({ ...p1, run: typ }, 'sr', today, today, 0.23, 'Snake River Overlook'), null);
const w6 = mk([day('2026-12-05', 1, fc, []), day('2026-12-08', 4, typ, [v('sr', 'Snake River Overlook', '2026-12-08', 9, 0.93)])]);
eq('#1 T moves it to a typical-light day: no number there', goneNumbers({ ...p1, week: w6 }, 'sr', today, today, 0.23, 'Snake River Overlook'), '23% here');

// #4 / #5: the stop page reads the row's own time off the day's curve
const slots = [6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17].map(h => ({ t: iso(today, h), pct: h * 4 }));
const at = (s: { t: string }) => { const d = new Date(s.t); return ((d.getUTCHours() - 7 + 24) % 24) * 60 + d.getUTCMinutes(); };
const lit = (s: { t: string }) => { const m = at(s); return m >= 7.5 * 60 && m <= 16.75 * 60; };
eq('#4 short stay at 10:00 AM: the 10 AM slot', rowChance(slots, at, s => s.pct, 600, 30, lit), { p: 0.4, dark: null });
eq('#5 long stay 9 AM - 1 PM: its best daylight moment', rowChance(slots, at, s => s.pct, 540, 240, lit), { p: 0.52, dark: null });
eq('#4 6:00 AM short stay: dark', rowChance(slots, at, s => s.pct, 360, 30, lit), { p: 0.24, dark: 'before sunrise' });
eq('#4 no curve: nothing', rowChance(null, at, (s: any) => s.pct, 600, 30, lit), null);

// #9: Morning / Afternoon keep "say peaks" and add the %
const sl = (h: number, out: number, n: number) => ({ t: iso(today, h), out, n, of: 6 });
const parts = skyParts({ slots: [sl(9, 20, 1), sl(10, 22, 1), sl(13, 66, 4), sl(14, 66, 4)] } as any, tz, { lit: (t: string) => true });
eq('#9 morning words + %', parts[0], 'Morning: 5 of 6 say peaks hidden · 21%');
eq('#9 afternoon words + %', parts[1], 'Afternoon: 4 of 6 say peaks out · 66%');

console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
