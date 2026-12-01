// The stop page and the trip page show one number per stop per time (stopHint, services/stopHint), 1 Dec 2026.
// Real case from emulator run 3: Teton Live, Wed 2 Dec, Cunningham Cabin. Your row 8:40 AM (T left it out there: 27%),
// T's row 4:30 PM (47%). The stop page leads with your time (27%) and its "T goes 4:30 PM" line must carry T's 47%.
// npx esbuild tools/day_number/stop_hint_test.ts --bundle --platform=node --outfile=/tmp/sh.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/sh.js
import { stopHint } from '../../src/services/stopHint';
import { clock12 } from '../../src/services/planner';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = got === want; if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, got, 'want', want); };
const tz = 'America/Denver';
const iso = (h: number, m = 0) => new Date(Date.UTC(2026, 11, 2, 7 + h, m)).toISOString();   // Jackson local -> UTC (MST)
const v = (start: string, p: number) => ({ stop_id: 'cun', name: 'Cunningham Cabin', start, rated: true, p_good: p, peaks: p, n_good: 2, n_fc: 6 });
const mineV = v(iso(8, 40), 0.27), bestV = v(iso(16, 30), 0.47);
const planner = {
  run: { params: { tz } }, mine: { rank: 0, visits: [mineV] }, best: { rank: 1, visits: [bestV] },
  byStop: new Map([['cun', bestV]]), betterDay: new Map(), tiers: new Map([['cun', 'S']]), changed: new Set(),
} as any;
eq('T time as the page writes it', clock12(bestV.start, tz), '4:30 PM');
eq('your 8:40 AM row and the page headline', stopHint('cun', planner, 'Cunningham Cabin', '8:40 AM')?.p, 0.27);
eq("T's 4:30 PM row on the trip page", stopHint('cun', planner, 'Cunningham Cabin', '4:30 PM')?.p, 0.47);
eq("the page's T goes line (T's start)", stopHint('cun', planner, 'Cunningham Cabin', clock12(bestV.start, tz))?.p, 0.47);
// a time no visit is near (over 20 min): the place's plan visit speaks, as before
eq('no visit near 12:00 PM', stopHint('cun', planner, 'Cunningham Cabin', '12:00 PM')?.p, 0.47);
// another entry of the place (Accept made a new one): matched by name
eq('other entry, same name', stopHint('cun2', planner, 'Cunningham Cabin', '4:30 PM')?.p, 0.47);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
