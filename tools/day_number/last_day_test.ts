// The trip's last day (services/lastDay): no "Planning the later days" on the Re-plan bar then.
// npx esbuild tools/day_number/last_day_test.ts --bundle --platform=node --outfile=/tmp/ld.js && node /tmp/ld.js
import { isLastDay } from '../../src/services/lastDay';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = got === want; if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, got); };
const week = ['2026-12-22', '2026-12-23', '2026-12-24'].map(date => ({ date }));
eq('last day', isLastDay(week, '2026-12-24'), true);
eq('last day, days out of order', isLastDay([...week].reverse(), '2026-12-24'), true);
eq('last day, an undated day beside it', isLastDay([...week, { date: null }], '2026-12-24'), true);
eq('the day before', isLastDay(week, '2026-12-23'), false);
eq('before the trip', isLastDay(week, '2026-12-20'), false);
eq('after the trip', isLastDay(week, '2026-12-25'), false);
eq('a one-day trip', isLastDay([{ date: '2026-12-24' }], '2026-12-24'), true);
eq('no days', isLastDay([], '2026-12-24'), false);
eq('not loaded', isLastDay(null, '2026-12-24'), false);
if (fail) { console.log(`${fail} failed`); process.exit(1); } else console.log('all passed');
