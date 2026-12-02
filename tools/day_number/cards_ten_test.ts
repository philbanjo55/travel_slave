// The day number on a day that IS T's plan = the average of the numbers its cards show (stopHint cardsTen), 1 Dec 2026.
// Real case from emulator run 7 (Teton Live, Tue 1 Dec, 9:13 AM Jackson): Phil's rows Taggart & Bradley Lakes 6:30 AM for
// 400 min (under way, 76%), Snake River Overlook 9:30 AM (76%), Jenny Lake 10:45 AM (77%); T's camera re-plan held a 7:15 AM
// Cunningham Cabin (done, 33%) and no Taggart. The bar read "6 /10 Toss-up day"; the cards average 7.6: "8 /10 Good bet".
// npx esbuild tools/day_number/cards_ten_test.ts --bundle --platform=node --outfile=/tmp/ct.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/ct.js
import { cardsTen } from '../../src/services/stopHint';
import { dayTen, tenText, tenVerdict } from '../../src/services/plannerWords';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = typeof want === 'number' && typeof got === 'number' ? Math.abs(got - want) < 1e-9 : got === want; if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, got, 'want', want); };
const labelMinutes = (label?: string | null) => {
  const m = (label ?? '').match(/^(\d+):(\d+)\s*(AM|PM)$/i); if (!m) return null;
  let h = parseInt(m[1], 10) % 12; if (m[3].toUpperCase() === 'PM') h += 12; return h * 60 + parseInt(m[2], 10);
};
const tz = 'America/Denver';
const iso = (h: number, m = 0) => new Date(Date.UTC(2026, 11, 1, 7 + h, m)).toISOString();
const vis = (stop_id: string, name: string, start: string, p: number, extra: any = {}) => ({ stop_id, name, start, rated: true, p_good: p, peaks: p, ...extra });
const mine = { rank: 0, visits: [vis('tag', 'Taggart & Bradley Lakes', iso(6, 30), 0.76), vis('snk', 'Snake River Overlook', iso(9, 30), 0.76), vis('jen', 'Jenny Lake', iso(10, 45), 0.77)] };
const best = { rank: 1, visits: [vis('cun', 'Cunningham Cabin', iso(7, 15), 0.33, { done: true }), vis('snk2', 'Snake River Overlook', iso(9, 30), 0.76), vis('jen2', 'Jenny Lake', iso(10, 45), 0.77)] };
const tiers = new Map([['tag', 'B'], ['snk', 'GOD'], ['jen', 'S'], ['cun', 'S'], ['snk2', 'GOD'], ['jen2', 'S'], ['ox', 'A']]);
const planner = {
  run: { params: { tz }, stats: { days: [{ light_only: false }] } }, mine, best,
  byStop: new Map(mine.visits.map(v => [v.stop_id, v])), betterDay: new Map(), tiers, changed: new Set(), nailed: new Set(),
} as any;
const rows = [
  { id: 'hotel', name: 'Mountain Modern Motel — Depart', time_label: '6:00 AM', shot_type: 'logistics' },
  { id: 'tag', name: 'Taggart & Bradley Lakes', time_label: '6:30 AM', duration_minutes: 400, shot_type: 'lake' },
  { id: 'snk', name: 'Snake River Overlook', time_label: '9:30 AM', duration_minutes: 30, shot_type: 'mountain' },
  { id: 'jen', name: 'Jenny Lake', time_label: '10:45 AM', duration_minutes: 390, shot_type: 'lake' },
];
const tierOf = (id: string) => tiers.get(id) ?? null;
eq("T's plan alone (old number, done visit left out now; rounded to nearest, round 10)", tenText(dayTen(best, tierOf)), '8');
const t = cardsTen(rows, planner, { nowMin: 9 * 60 + 13, minutesOf: labelMinutes });
eq('cards average (76, 76, 77)', t, 10 * (0.76 + 0.76 + 0.77) / 3);
eq('shown 8 (7.6 rounds to 8, round 10)', tenText(t), '8'); eq('Good bet day', tenVerdict(t), 'good');
// later in the day: Taggart over (1:10 PM), Snake River over: only Jenny Lake's card has a number
eq('2 PM: only the card still ahead', cardsTen(rows, planner, { nowMin: 14 * 60, minutesOf: labelMinutes }), 7.7);
// a nailed place shows no number: left out
eq('nailed left out', cardsTen(rows, { ...planner, nailed: new Set(['jen']) }, { nowMin: 9 * 60 + 13, minutesOf: labelMinutes }), 7.6);
// a finished day, a typical-light day, no plan: no number from the cards
eq('past day', cardsTen(rows, planner, { past: true, minutesOf: labelMinutes }), null);
eq('typical light', cardsTen(rows, { ...planner, run: { params: { tz }, stats: { days: [{ light_only: true }] } } }, { minutesOf: labelMinutes }), null);
eq('no plan', cardsTen(rows, null, { minutesOf: labelMinutes }), null);
// a place twice counts once, at its better card
const twice = [...rows, { id: 'snk', name: 'Snake River Overlook', time_label: '9:30 AM', duration_minutes: 30, shot_type: 'mountain' }];
eq('twice once', cardsTen(twice, planner, { nowMin: 9 * 60 + 13, minutesOf: labelMinutes }), t);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
