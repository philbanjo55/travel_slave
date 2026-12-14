// Bug hunt round 2 (7 Dec 2026; three checkers, Phil: fix all 7): the pure rules behind the fixes, on the live cases.
//   R2 end-of-day review: a mark shows only on the day that earned it; Missed / a lower mark never touches another day's
//      mark; marks carry the visit's time.   R3 the stop page's re-plan survives leaving the page.
//   R4 today's "best" only from now on.   R7 "3 of 5 uploaded".
// npx esbuild tools/day_number/bug_hunt2_test.ts --bundle --platform=node --outfile=/tmp/bh2.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js "--external:expo-*" && node /tmp/bh2.js
import {
  cardStatus, dayStatuses, elsewhereHint, mergePatch, ownMark, reviewMarkDates, reviewSendsMark, reviewStops, reviewSummary, MarkStatus,
} from '../../src/services/dayReviewPure';
import { aheadOk, bestPct, judgeStay } from '../../src/services/stopPagePure';
import { pastVisitAt } from '../../src/services/cardWeather';
import { makeReplanSoon } from '../../src/services/replanSoonCore';
import { uploadResultText } from '../../src/utils/uploadResult';
import { addWaiting, makeFlusher, noteId } from '../../src/services/tNotesQueueCore';

let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const TZ = 'America/Denver';

// ---- R2: Teton Live, Snake River Overlook marked Go back on Sun 6 Dec (shot_at 12:40 UTC = 5:40 AM MST... the latest
// visit on or before Sun is Sun's), also on the list Tue 8 Dec. Glacier View nailed on Tue's visit (shot_at Tue 9 AM MST).
const days = [
  { date: '2026-12-06', stops: [
    { id: 'sro-sun', name: 'Snake River Overlook', time_label: '7:30 AM', duration_minutes: 30, shot_type: 'mountain' },
    { id: 'gla-sun', name: 'Glacier View Turnout', time_label: '9:00 AM', duration_minutes: 30, shot_type: 'mountain' },
  ] },
  { date: '2026-12-08', stops: [
    { id: 'sro-tue', name: 'Snake River Overlook', time_label: '8:00 AM', duration_minutes: 30, shot_type: 'mountain' },
    { id: 'gla-tue', name: 'Glacier View Turnout', time_label: '9:00 AM', duration_minutes: 30, shot_type: 'mountain' },
    { id: 'kel-tue', name: 'North of Kelly', time_label: '10:00 AM', duration_minutes: 30, shot_type: 'mountain' },
  ] },
];
const settings = new Map<string, any>([
  ['sro-sun', { tier: 'GOD', shot_status: 'got', shot_at: '2026-12-06T12:40:00Z' }],
  ['sro-tue', { tier: 'GOD', shot_status: 'got', shot_at: '2026-12-06T12:40:00Z' }],
  ['gla-sun', { tier: 'S', shot_status: 'nailed', shot_at: '2026-12-08T16:00:00Z' }],
  ['gla-tue', { tier: 'S', shot_status: 'nailed', shot_at: '2026-12-08T16:00:00Z' }],
  ['kel-tue', { tier: 'A', shot_status: null, shot_at: null }],
]);
const on = reviewMarkDates(settings, days, TZ);
eq('R2 mark dates: Snake River earned Sun on every visit', [on.get('sro-sun'), on.get('sro-tue')], ['2026-12-06', '2026-12-06']);
eq('R2 mark dates: Glacier View earned Tue', [on.get('gla-sun'), on.get('gla-tue')], ['2026-12-08', '2026-12-08']);

const tue = reviewStops(days[1], settings, on);
const sun = reviewStops(days[0], settings, on);
const card = (cs: any[], name: string) => cs.find(c => c.name === name);
eq("R2 Tue card: Sunday's Go back is not Tuesday's mark", card(tue, 'Snake River Overlook').mark, null);
eq('R2 Tue card: it is the hint instead', elsewhereHint(card(tue, 'Snake River Overlook').elsewhere), 'Go back · Sun');
eq('R2 Tue card shows no mark (status)', cardStatus(card(tue, 'Snake River Overlook'), {}, null), null);
eq("R2 Tue card: Glacier View's Tue nail is Tue's", card(tue, 'Glacier View Turnout').mark, 'nailed');
eq('R2 Sun card: Glacier View nailed Tue = hint on Sun', [card(sun, 'Glacier View Turnout').mark, elsewhereHint(card(sun, 'Glacier View Turnout').elsewhere)], [null, 'Nailed · Tue']);
eq('R2 Sun card: Snake River Go back is Sun own', card(sun, 'Snake River Overlook').mark, 'got');
// Sunday's review recorded "Go back" for Glacier View before Tue's nail: Sunday keeps showing its own record
eq("R2 Sun card keeps its own record when the place's mark is from another day",
  cardStatus(card(sun, 'Glacier View Turnout'), { 'gla-sun': { status: 'got' } }, null), 'got');
eq('R2 Tue counts: 1 marked (Glacier View), not 2', reviewSummary(dayStatuses(tue, {}, null)).marked, 1);

// what a tap sends
const sro = card(tue, 'Snake River Overlook');
eq("R2 Missed it on Tue never clears Sunday's Go back", reviewSendsMark(sro, 'missed', null), false);
eq("R2 Go back on Tue over Sunday's Go back: Tue's record only", reviewSendsMark(sro, 'got', null), false);
eq("R2 Nailed on Tue over Sunday's Go back: sends (higher)", reviewSendsMark(sro, 'nailed', null), true);
const glaSun = card(sun, 'Glacier View Turnout');
eq("R2 Go back on Sun never lowers Tue's Nailed", reviewSendsMark(glaSun, 'got', null), false);
eq("R2 Missed it on Tue clears Tue's own Nailed", reviewSendsMark(card(tue, 'Glacier View Turnout'), 'missed', null), true);
eq('R2 a place with no mark: Missed sends nothing, Nailed sends', [reviewSendsMark(card(tue, 'North of Kelly'), 'missed', null), reviewSendsMark(card(tue, 'North of Kelly'), 'nailed', null)], [false, true]);
// a mark made in this day's review, still waiting for signal, is this day's own
const pend = new Map<string, MarkStatus>([['sro-tue', 'nailed']]);
eq("R2 pending mark from Tue's review is Tue's", [ownMark(sro, pend), cardStatus(sro, {}, pend), reviewSendsMark(sro, 'missed', pend)], ['nailed', 'nailed', true]);
// no shot_at (a mark from before shot_at was stored): taken as this day's, as before
const noAt = new Map<string, any>([['kel-tue', { tier: 'A', shot_status: 'got', shot_at: null }]]);
eq('R2 a mark with no date stays on the card', reviewStops(days[1], noAt, reviewMarkDates(noAt, days, TZ))[0].mark, 'got');
eq('R2 without markOn: as before', card(reviewStops(days[1], settings), 'Snake River Overlook').mark, 'got');
// the visit's time travels with the queued mark and merges with a later save
eq('R2 markAt merged', mergePatch({ marks: { a: 'got' }, markAt: { a: '2026-12-08T15:00:00.000Z' } }, { marks: { b: 'nailed' }, markAt: { b: 'x' } }).markAt,
  { a: '2026-12-08T15:00:00.000Z', b: 'x' });

// ---- R4: Teton Live Mon 7 Dec, t_day_sky at 11:28 AM: 63% 7:15-7:45 AM, then 41, 33, 28, 26 ... 9
const slot = (hhmm: string, pct: number) => ({ t: `2026-12-07T${hhmm}:00-07:00`, pct });
const sky = [slot('07:15', 63), slot('07:30', 63), slot('07:45', 63), slot('08:00', 41), slot('09:00', 33), slot('10:00', 28), slot('11:15', 26), slot('11:30', 26), slot('12:00', 22), slot('15:00', 9)];
const minOf = (iso: string) => { const m = /T(\d\d):(\d\d)/.exec(iso)!; return +m[1] * 60 + +m[2]; };
eq('R4 another day: the whole day (63)', bestPct(sky, aheadOk(null, null, minOf)), 63);
eq('R4 today at 11:28 AM: only what is ahead (26)', bestPct(sky, aheadOk(null, 11 * 60 + 28, minOf)), 26);
eq('R4 the 11:15 slot counts until 11:30', aheadOk(null, 11 * 60 + 29, minOf)!(sky[6].t), true);
eq('R4 ... and not at 11:30', aheadOk(null, 11 * 60 + 30, minOf)!(sky[6].t), false);
eq('R4 evening: nothing left (-1)', bestPct(sky, aheadOk(null, 16 * 60, minOf)), -1);
eq('R4 daylight rule still applies', bestPct(sky, aheadOk(iso => minOf(iso) < 12 * 60, 9 * 60 + 5, minOf)), 33);

// ---- R7
eq('R7 all went', uploadResultText(5, 5, null), null);
eq('R7 3 of 5', uploadResultText(3, 5, 'Network request failed'), '3 of 5 uploaded. 2 failed: Network request failed');
eq('R7 one photo', uploadResultText(0, 1, 'Network request failed'), 'Upload failed: Network request failed');

// ---- R3: the 4 s wait outlives the screen; two screens' taps = one request; flush on background
(async () => {
  const sent: string[] = [];
  let doneCalls = 0;
  const rs = makeReplanSoon(async (trip) => { sent.push(trip); }, () => {}, 40);
  const screenDone = () => { doneCalls++; };
  rs.soon('T1', 'Teton', screenDone);
  rs.forget(screenDone);                       // the page closes 10 ms later (unmount)
  eq('R3 pending after the page closed', rs.pending('T1'), true);
  await new Promise(r => setTimeout(r, 80));
  eq('R3 sent although the page closed', sent, ['T1']);
  eq("R3 the closed page's callback is not called", doneCalls, 0);
  rs.soon('T1'); await new Promise(r => setTimeout(r, 20)); rs.soon('T1');   // a second tap restarts the wait
  await new Promise(r => setTimeout(r, 30));
  eq('R3 still waiting 30 ms after the second tap', sent.length, 1);
  await new Promise(r => setTimeout(r, 40));
  eq('R3 two taps = one request', sent, ['T1', 'T1']);
  rs.soon('T2'); rs.flush();
  eq('R3 flush sends at once (app to the background)', sent, ['T1', 'T1', 'T2']);
  await new Promise(r => setTimeout(r, 60));
  eq('R3 no second send after a flush', sent.length, 3);
  // ---- follow-up (reviewer of 300f4a0): a mark set on a past day's row is dated by that visit (trip time); a row of
  // today or later, or with no time, is marked now (null).
  eq('R2b past row: its 7:30 AM Jackson start', pastVisitAt('2026-12-06', 7 * 60 + 30, TZ, '2026-12-07'), '2026-12-06T14:30:00.000Z');
  eq('R2b today row: now', pastVisitAt('2026-12-07', 7 * 60 + 30, TZ, '2026-12-07'), null);
  eq('R2b later row: now', pastVisitAt('2026-12-08', 9 * 60, TZ, '2026-12-07'), null);
  eq('R2b no time: now', pastVisitAt('2026-12-06', null, TZ, '2026-12-07'), null);
  eq('R2b no date: now', pastVisitAt(null, 600, TZ, '2026-12-07'), null);
  // ---- R4b: a long stay under way today (Moulton 9:00 AM - 1:00 PM, now 11:28 AM): best around 10:00 AM (73%) is behind
  // you; read from now on it is the 11:15 AM slot (40%), still inside the stay.
  const st = [{ m: 540, p: 50 }, { m: 600, p: 73 }, { m: 675, p: 40 }, { m: 720, p: 30 }];
  const allStay = judgeStay(st, s => s.m, s => s.p, 540, 240, null);
  const cut = aheadOk(null, 688, (m: any) => m as number);
  const leftStay = judgeStay(st, s => s.m, s => s.p, 540, 240, cut ? (s => cut(s.m as any)) : null);
  eq('R4b whole stay best (old reading)', allStay.best?.min, 600);
  eq('R4b under way: best from now on', leftStay.best?.min, 675);
  const lateCut = aheadOk(null, 800, (m: any) => m as number);
  eq('R4b nothing left in the stay', judgeStay(st, s => s.m, s => s.p, 540, 240, lateCut ? (s => lateCut(s.m as any)) : null).best, null);
  // ---- R8b (emulator run 47944925622, bh2-r8-retry-once): one Retry tap, two reads of the note. A waiting note is in
  // flight at most once: flushes never overlap, a call during a flush runs once more after it (not beside it, not dropped),
  // and the same note is never queued twice.
  {
    let running = 0, maxRunning = 0, runs = 0;
    const flush = makeFlusher(async () => { runs++; running++; maxRunning = Math.max(maxRunning, running); await new Promise(r => setTimeout(r, 30)); running--; });
    const a = flush();                         // the app comes to the front
    const b = flush(), c = flush();            // Retry tapped (twice) while it runs
    await Promise.all([a, b, c]);
    eq('R8b flushes never overlap', maxRunning, 1);
    eq('R8b calls during a flush = one more run after it', runs, 2);
    await flush();
    eq('R8b a later call runs again', runs, 3);
    let n = 0;
    const bad = makeFlusher(async () => { n++; if (n === 1) throw new Error('x'); });
    await bad(); await bad();
    eq('R8b a failed flush does not block the next', n, 2);
    const w1 = { key: '1', tripId: 'R', date: '2026-12-08', text: 'Tuesday back at the hotel by 5 PM', at: 1, error: 'test fault: server error', after: null };
    const w2 = { key: '2', tripId: 'R', date: '2026-12-08', text: ' Tuesday back at the hotel by 5 PM ', at: 2, after: null };
    const q1 = addWaiting([w1], w2);
    eq('R8b the same note is not queued twice', q1.map(x => [x.key, x.error]), [['1', null]]);
    eq('R8b another day is another note', addWaiting([w1], { ...w2, date: '2026-12-09' }).length, 2);
    eq('R8b note id trims the words', noteId(w1) === noteId(w2), true);
  }
  console.log(fail ? `${fail} FAILED` : 'ALL PASS');
  if (fail) process.exit(1);
})();
