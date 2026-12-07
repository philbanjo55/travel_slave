// End-of-day review (Phil, 6 Dec 2026): which stops get a card, what each card shows as its mark, the day bar's words,
// what the cameras saw over a stay, and how a save changes the phone's record (services/dayReviewPure).
// npx esbuild tools/day_number/day_review_test.ts --bundle --platform=node --outfile=/tmp/dr.js && node /tmp/dr.js
import {
  applyPatch, backOnLine, cardStatus, dayStatuses, dayTitle, laterDays, markedLine, mergeItems, mergePatch, metaParts, oddsLine,
  replanLine, reviewBar, reviewStops, reviewSummary, saveLabel, seenWord, stopsLine, summaryParts, weekdayLong, SEEN_TEXT,
  MarkStatus, SeenHour,
} from '../../src/services/dayReviewPure';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };

// Teton Live, Sun 6 Dec 2026 (the day's real rows), stored out of time order, plus a second Snake River visit
const day = { date: '2026-12-06', stops: [
  { id: 'dep', name: 'Mountain Modern Motel — Depart', time_label: '6:37 AM', duration_minutes: null, shot_type: 'logistics' },
  { id: 'jen', name: 'Jenny Lake', time_label: '8:45 AM', duration_minutes: 300, shot_type: 'mountain' },
  { id: 'kel', name: 'North of Kelly', time_label: '7:00 AM', duration_minutes: 30, shot_type: 'mountain' },
  { id: 'gla', name: 'Glacier View Turnout', time_label: '7:45 AM', duration_minutes: 30, shot_type: 'mountain' },
  { id: 'tpt', name: 'Teton Point Turnout', time_label: '3:30 PM', duration_minutes: 20, shot_type: 'mountain' },
  { id: 'sro1', name: 'Snake River Overlook', time_label: '2:15 PM', duration_minutes: 30, shot_type: 'mountain' },
  { id: 'cun', name: 'Cunningham Cabin', time_label: '4:30 PM', duration_minutes: 40, shot_type: 'historic' },
  { id: 'sro2', name: 'snake river overlook ', time_label: '4:00 PM', duration_minutes: 15, shot_type: 'mountain' },
  { id: 'unr', name: 'Some Pullout', time_label: '1:00 PM', duration_minutes: 10, shot_type: 'mountain' },     // not rated
  { id: 'motel', name: 'Back at Mountain Modern Motel', time_label: '5:51 PM', shot_type: 'logistics' },
  { id: 'figs', name: 'Dinner — FIGS', time_label: '8:15 PM', duration_minutes: 90, shot_type: null },
  { id: 'lot', name: 'Ski rental', time_label: '9:00 AM', shot_type: 'logistics' },
] };
const S = (tier: string | null, shot_status: string | null = null) => ({ tier, shot_status });
const settings = new Map<string, any>([
  ['kel', S('A')], ['gla', S('GOD', 'nailed')], ['jen', S('S')], ['tpt', S('S')], ['cun', S('S', 'got')], ['sro1', S('GOD')], ['sro2', S('GOD')],
  ['unr', S(null)], ['lot', S('B')], ['figs', S('A')],
]);
const cards = reviewStops(day, settings);
eq('cards: rated photo stops in time order, one per place', cards.map(c => c.stopId), ['kel', 'gla', 'jen', 'sro1', 'tpt', 'cun']);
eq('a place twice = one card with both visits', cards.find(c => c.stopId === 'sro1')?.stopIds, ['sro1', 'sro2']);
eq('time text: short stay, long stay, two visits', [cards[0].timeText, cards[2].timeText, cards[3].timeText], ['7:00 AM', '8:45 AM – 1:45 PM', '2:15 PM & 4:00 PM']);
eq('tier and the current mark ride on the card', cards.map(c => `${c.tier}:${c.mark}`), ['A:null', 'GOD:nailed', 'S:null', 'GOD:null', 'S:null', 'S:got']);
eq('no settings yet: no cards', reviewStops(day, new Map()), []);
eq('no day: no cards', reviewStops(null, settings), []);
eq('a mark on the second visit only still shows', reviewStops(day, new Map([...settings, ['sro2', S('GOD', 'nailed')]])).find(c => c.stopId === 'sro1')?.mark, 'nailed');

// what a card shows
const items = { tpt: { status: 'missed' as const, note: 'cloud came in' }, kel: { status: 'nailed' as const }, sro2: { status: 'missed' as const } };
const card = (id: string) => cards.find(c => c.stopId === id)!;
eq('the stop\'s own mark shows', [cardStatus(card('gla'), items), cardStatus(card('cun'), items)], ['nailed', 'got']);
eq('reviewed as missed shows as missed', cardStatus(card('tpt'), items), 'missed');
eq('missed on the place\'s second visit counts for the card', cardStatus(card('sro1'), items), 'missed');
eq('the review said nailed but the stop has no mark now (unmarked since): not marked', cardStatus(card('kel'), items), null);
eq('never touched: not marked', cardStatus(card('jen'), items), null);
const pending = new Map<string, MarkStatus>([['kel', 'nailed'], ['cun', null]]);
eq('a mark waiting to be sent shows at once', cardStatus(card('kel'), items, pending), 'nailed');
eq('a waiting Missed it takes the old mark off', cardStatus(card('cun'), { cun: { status: 'missed' } }, pending), 'missed');
eq('a mark beats an old "missed"', cardStatus(card('gla'), { gla: { status: 'missed' } }), 'nailed');

const st = dayStatuses(cards, items, pending);
eq('day statuses, one per card', Object.entries(st).map(([k, v]) => `${k}:${v.status}`), ['kel:nailed', 'gla:nailed', 'jen:null', 'sro1:missed', 'tpt:missed', 'cun:null']);
eq('the note rides along', st.tpt.note, 'cloud came in');
const sum = reviewSummary(st);
eq('summary counts', sum, { nailed: 2, got: 0, missed: 2, marked: 4, total: 6 });
eq('summary of nothing', reviewSummary(null), { nailed: 0, got: 0, missed: 0, marked: 0, total: 0 });
eq('"X of N marked"', markedLine(sum), '4 of 6 marked');
eq('parts: zero counts left out, tones', summaryParts({ nailed: 3, got: 1, missed: 1, marked: 5, total: 5 }), [{ text: '3 nailed', tone: 'ok' }, { text: '1 go back', tone: 'warn' }, { text: '1 missed', tone: 'bad' }]);
eq('parts of the day above', summaryParts(sum).map(p => p.text), ['2 nailed', '2 missed']);
eq('stops line: none marked', stopsLine({ nailed: 0, got: 0, missed: 0, marked: 0, total: 5 }), '5 stops · none marked yet');
eq('stops line: some marked', stopsLine(sum), '6 stops · 4 marked');
eq('stops line: one stop', stopsLine({ nailed: 1, got: 0, missed: 0, marked: 1, total: 1 }), '1 stop · 1 marked');

// dates are the trip's own: no time zone can move them
eq('weekday', [weekdayLong('2026-12-06'), weekdayLong('2026-12-07'), weekdayLong('bad')], ['Sunday', 'Monday', '']);
eq('header', dayTitle('2026-12-06'), 'Sunday 6 Dec');

// the day bar
const none = { nailed: 0, got: 0, missed: 0, marked: 0, total: 5 };
eq('today still going: no review bar', reviewBar({ date: '2026-12-06', today: '2026-12-06', clockOver: false, review: null, counts: none }), null);
eq('a day ahead: no review bar', reviewBar({ date: '2026-12-07', today: '2026-12-06', clockOver: true, review: null, counts: none }), null);
eq('today over by the clock', reviewBar({ date: '2026-12-06', today: '2026-12-06', clockOver: true, review: null, counts: none }),
  { kind: 'done', title: 'Today is done', sub: '5 stops · none marked yet', canReview: true, early: false });
eq('done for today, tapped early: can be undone', reviewBar({ date: '2026-12-06', today: '2026-12-06', clockOver: false, review: { done_at: 'x', reviewed_at: null }, counts: { ...none, nailed: 2, marked: 2 } }),
  { kind: 'done', title: 'Today is done', sub: '5 stops · 2 marked', canReview: true, early: true });
eq('today over, no rated stops: nothing to review', reviewBar({ date: '2026-12-06', today: '2026-12-06', clockOver: true, review: null, counts: { ...none, total: 0 } }),
  { kind: 'done', title: 'Today is done', sub: 'No rated stops today', canReview: false, early: false });
eq('reviewed', reviewBar({ date: '2026-12-06', today: '2026-12-06', clockOver: true, review: { done_at: 'x', reviewed_at: 'y' }, counts: { nailed: 3, got: 1, missed: 1, marked: 5, total: 5 } }),
  { kind: 'reviewed', title: 'Sunday reviewed', parts: [{ text: '3 nailed', tone: 'ok' }, { text: '1 go back', tone: 'warn' }, { text: '1 missed', tone: 'bad' }], label: 'Sunday reviewed. 3 nailed, 1 go back, 1 missed' });
eq('yesterday, never reviewed, rated stops: review this day', reviewBar({ date: '2026-12-05', today: '2026-12-06', clockOver: false, review: null, counts: none }), { kind: 'past', canReview: true });
eq('yesterday, no rated stops: just over', reviewBar({ date: '2026-12-05', today: '2026-12-06', clockOver: false, review: null, counts: { ...none, total: 0 } }), { kind: 'past', canReview: false });
eq('yesterday reviewed', reviewBar({ date: '2026-12-05', today: '2026-12-06', clockOver: false, review: { done_at: null, reviewed_at: 'y' }, counts: { ...none, missed: 5, marked: 5 } })?.kind, 'reviewed');

// what the cameras saw (Teton Live 5 Dec 2026 as t_day_seen gives it: hidden all day, cloud touching the tops at 4 PM)
const seen: SeenHour[] = [7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17].map(h => ({ hour: h, out: false, cams: 10, tops: h === 16 }));
eq('hidden over a morning stop', seenWord(seen, 7 * 60 + 15, 45), 'hidden');
eq('cloud on the tops over the 4 PM stop', seenWord(seen, 16 * 60 + 10, 40), 'tops');
eq('a stay across 3-5 PM: one of three hours tops = hidden', seenWord(seen, 15 * 60, 170), 'hidden');
const mixed: SeenHour[] = [{ hour: 9, out: false }, { hour: 10, out: false }, { hour: 11, out: true, tops: true }, { hour: 12, out: true }];
eq('out in any hour of the stay = out (whole-stay rule)', seenWord(mixed, 9 * 60, 245), 'out');
eq('a short stop in a hidden hour', seenWord(mixed, 10 * 60, 30), 'hidden');
eq('a stop ending exactly on the hour does not take the next hour', seenWord(mixed, 10 * 60 + 30, 30), 'hidden');
eq('before the first reading: the nearest hour within one', seenWord(mixed, 8 * 60 + 40, 15), 'hidden');
eq('too far from any reading: unknown', seenWord(mixed, 6 * 60, 30), null);
eq('no readings: unknown', [seenWord([], 600, 30), seenWord(null, 600, 30), seenWord(mixed, null, 30)], [null, null, null]);
eq('the words', [SEEN_TEXT.out, SEEN_TEXT.hidden, SEEN_TEXT.tops], ['peaks out', 'peaks hidden', 'cloud on the tops']);

eq('odds line (the mockup: 58 81 74 77 69, out out hidden out tops)', oddsLine([{ pct: 58, seen: 'out' }, { pct: 81, seen: 'out' }, { pct: 74, seen: 'hidden' }, { pct: 77, seen: 'out' }, { pct: 69, seen: 'tops' }]),
  'T said good odds at 3 · peaks out at 3');
eq('odds line needs both', [oddsLine([{ pct: 58, seen: null }]), oddsLine([{ pct: null, seen: 'out' }]), oddsLine([])], [null, null, null]);
eq('meta parts', [metaParts(cards[0], 58), metaParts(cards[2], null)], [['7:00 AM', 'T said 58%'], ['8:45 AM – 1:45 PM']]);

// after the save
const dates = ['2026-12-04', '2026-12-05', '2026-12-06', '2026-12-07', '2026-12-08', '2026-12-09', '2026-12-10'];
eq('later days', [laterDays(dates, '2026-12-06'), laterDays(dates, '2026-12-09'), laterDays(dates, '2026-12-10')], ['Mon–Thu', 'Thu', null]);
eq('save: today', saveLabel({ date: '2026-12-06', today: '2026-12-06', dates, tPlans: true }), { text: 'Save and plan tomorrow', replan: true });
eq('save: yesterday in the morning', saveLabel({ date: '2026-12-05', today: '2026-12-06', dates, tPlans: true }), { text: 'Save and re-plan', replan: true });
eq('save: the trip\'s last day', saveLabel({ date: '2026-12-10', today: '2026-12-10', dates, tPlans: true }), { text: 'Save', replan: false });
eq('save: an old day after the trip', saveLabel({ date: '2026-12-08', today: '2026-12-12', dates, tPlans: true }), { text: 'Save', replan: false });
eq('save: the last day\'s stops are over (trip over)', saveLabel({ date: '2026-12-09', today: '2026-12-10', dates, tPlans: true, tripOver: true }), { text: 'Save', replan: false });
eq('save: a trip T does not plan', saveLabel({ date: '2026-12-06', today: '2026-12-06', dates, tPlans: false }), { text: 'Save', replan: false });
const t0 = Date.parse('2026-12-07T00:30:00Z');
const rp = { at: '2026-12-07T00:30:00Z' };
eq('re-plan line: planning', replanLine({ replan: rp, newestPlanAt: '2026-12-07T00:10:00Z', nowMs: t0 + 60_000, range: 'Mon–Thu' }), 'T is re-planning Mon–Thu from your marks…');
eq('re-plan line: done', replanLine({ replan: rp, newestPlanAt: '2026-12-07T00:31:10Z', nowMs: t0 + 90_000, range: 'Mon–Thu' }), 'T re-planned Mon–Thu from your marks');
eq('re-plan line: gone quiet after 15 min', replanLine({ replan: rp, newestPlanAt: '2026-12-07T00:10:00Z', nowMs: t0 + 16 * 60_000, range: 'Mon–Thu' }), null);
eq('re-plan line: it did not start', replanLine({ replan: { ...rp, error: 'No signal' }, newestPlanAt: null, nowMs: t0 + 1000, range: 'Mon–Thu' }), 'T has not re-planned yet: tap Re-plan');
eq('re-plan line: a failed start that got through after all', replanLine({ replan: { ...rp, error: 'No answer' }, newestPlanAt: '2026-12-07T00:31:00Z', nowMs: t0 + 90_000, range: 'Mon' }), 'T re-planned Mon from your marks');
// batch 7 Dec 2026: a plan of the last later day newer than the Save while the draft is still out is not "re-planned"
const late = '2026-12-07T00:31:10Z';
eq('re-plan line: still planning, plan already newer', replanLine({ replan: rp, newestPlanAt: late, nowMs: t0 + 40_000, range: 'Mon–Thu', planning: { running: true } }), 'T is re-planning Mon–Thu from your marks…');
eq('re-plan line: still planning, with progress', replanLine({ replan: rp, newestPlanAt: late, nowMs: t0 + 40_000, range: 'Mon–Thu', planning: { running: true, done: 2, total: 4 } }), 'T is re-planning Mon–Thu from your marks… · 2 of 4 days');
eq('re-plan line: still planning, forecast first', replanLine({ replan: rp, newestPlanAt: null, nowMs: t0 + 20_000, range: 'Mon–Thu', planning: { running: true, forecast: true, total: 4 } }), 'T is re-planning Mon–Thu from your marks… · getting the newest forecast');
eq('re-plan line: planning over, plan newer', replanLine({ replan: rp, newestPlanAt: late, nowMs: t0 + 90_000, range: 'Mon–Thu', planning: { running: false } }), 'T re-planned Mon–Thu from your marks');
eq('re-plan line: planning over, week not read yet', replanLine({ replan: rp, newestPlanAt: '2026-12-07T00:10:00Z', nowMs: t0 + 90_000, range: 'Mon–Thu', planning: { running: false } }), 'T is re-planning Mon–Thu from your marks…');
eq('re-plan line: the draft failed', replanLine({ replan: rp, newestPlanAt: late, nowMs: t0 + 90_000, range: 'Mon–Thu', planning: { running: false, failed: true } }), 'T has not re-planned yet: tap Re-plan');
eq('re-plan line: none started, or the last day', [replanLine({ replan: null, newestPlanAt: null, nowMs: t0, range: 'Mon' }), replanLine({ replan: rp, newestPlanAt: null, nowMs: t0, range: null })], [null, null]);
const week = [{ date: '2026-12-06', names: ['Teton Point Turnout'] }, { date: '2026-12-08', names: ['Oxbow Bend', 'teton point turnout'] }, { date: '2026-12-07', names: ['Snake River Overlook'] }];
eq('back on: the first missed place with a later day', backOnLine(['Teton Point Turnout', 'Snake River Overlook'], week, '2026-12-06'), 'Teton Point Turnout is back on Tue');
eq('back on: short name', backOnLine(['Shane Cabins + Gros Ventre River'], [{ date: '2026-12-07', names: ['Shane Cabins + Gros Ventre River'] }], '2026-12-06'), 'Shane Cabins is back on Mon');
eq('back on: nowhere later', backOnLine(['Cunningham Cabin'], week, '2026-12-06'), null);

// the record on the phone (the same merge as the server's day_review_save)
eq('items merge field by field', mergeItems({ a: { status: 'missed', note: 'old' }, z: { status: 'got' } }, { a: { status: 'nailed' }, b: { note: 'pink side' } }),
  { a: { status: 'nailed', note: 'old' }, z: { status: 'got' }, b: { note: 'pink side' } });
const r1 = applyPatch(null, 'trip', '2026-12-06', { done: true, items: { a: { status: 'missed' } } }, 'T1');
eq('first save makes the record', r1, { trip_id: 'trip', trip_date: '2026-12-06', done_at: 'T1', reviewed_at: null, items: { a: { status: 'missed' } }, updated_at: 'T1' });
const r2 = applyPatch(r1, 'trip', '2026-12-06', { done: true, reviewed: true, items: { a: { note: 'windy' } } }, 'T2');
eq('done stamp kept, reviewed stamped, note beside the status', [r2.done_at, r2.reviewed_at, r2.items.a], ['T1', 'T2', { status: 'missed', note: 'windy' }]);
eq('undo of Done for today', applyPatch(r1, 'trip', '2026-12-06', { done: false }, 'T3').done_at, null);
eq('a save that says nothing about done leaves it', applyPatch(r1, 'trip', '2026-12-06', { items: {} }, 'T3').done_at, 'T1');
eq('the phone-only re-plan note survives a save', applyPatch({ ...r2, replan: { at: 'R' } }, 'trip', '2026-12-06', { items: { b: { status: 'nailed' } } }, 'T4').replan, { at: 'R' });
eq('two waiting saves become one', mergePatch({ done: true, items: { a: { status: 'nailed' } }, marks: { a: 'nailed' } }, { reviewed: true, items: { a: { status: 'missed' }, b: { note: 'n' } }, marks: { a: null } }),
  { items: { a: { status: 'missed' }, b: { note: 'n' } }, done: true, reviewed: true, marks: { a: null } });
eq('a later undo wins', mergePatch({ done: true }, { done: false }).done, false);

console.log(fail ? `${fail} FAILED` : 'all passed');
if (fail) process.exit(1);
