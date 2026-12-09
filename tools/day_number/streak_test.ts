// Streak on the range (Phil, 17 Dec 2026, #49): when the warning shows and what it says (services/streakPure).
// npx esbuild tools/day_number/streak_test.ts --bundle --platform=node --outfile=/tmp/st.js && node /tmp/st.js
import { STREAK_LINE, streakLine, streakSeen, streakShown } from '../../src/services/streakPure';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const now = Date.parse('2026-12-16T17:40:00Z');
const on = { streak: true, cams: 7, of: 11, at: '2026-12-16T17:00:00Z' };
eq('fresh streak shows', streakShown(on, true, now), { cams: 7, of: 11, at: on.at, saved: false });
eq('no streak: nothing', streakShown({ ...on, streak: false }, true, now), null);
eq('no hour: nothing', streakShown({ ...on, at: null }, true, now), null);
eq('null answer: nothing', streakShown(null, false, now), null);
eq('saved, 1 h 40 old: shows as saved', streakShown(on, false, now)?.saved, true);
eq('saved, over 2 h old: nothing', streakShown(on, false, Date.parse('2026-12-16T19:01:00Z')), null);
eq('fresh but over 2 h old: nothing', streakShown(on, true, Date.parse('2026-12-16T19:01:00Z')), null);
eq('exactly 2 h: shows', !!streakShown(on, false, Date.parse('2026-12-16T19:00:00Z')), true);
const clock = (_iso: string) => '10:00 AM';
eq('fresh line', streakLine(streakShown(on, true, now)!, clock), STREAK_LINE);
eq('saved line says its time', streakLine(streakShown(on, false, now)!, clock), "Streak on the range (10 AM) · T's number may be high");
eq('seen line', streakSeen(streakShown(on, true, now)!, clock), '7 of 11 cameras show a band below the tops · 10:00 AM');
console.log(fail ? `${fail} FAIL` : 'all pass');
process.exit(fail ? 1 : 0);
