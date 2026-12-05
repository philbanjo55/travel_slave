// Round 10 (third independent review, run 11, 1 Dec 2026): every new rule, on the cases the review quoted.
// npx esbuild tools/day_number/round10_test.ts --bundle --platform=node --outfile=/tmp/r10.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/r10.js
import { dayTen, peaksWords, peaksOutIn, tenText, tenVerdict, tileWords, verdictOf, SPLIT_WORDS, UNSURE_WORDS } from '../../src/services/plannerWords';
import { cloudHigh } from '../../src/services/stopPagePure';
import { skyParts } from '../../src/services/daySky';
import { tripMs, weatherAt } from '../../src/services/cardWeather';
import { camNowText, camerasDisagree, camerasNow } from '../../src/services/cameraAge';
import { stayBestWords, tMoveWhy } from '../../src/services/stopPagePure';
import { moveWhyPlain } from '../../src/services/oldPlanner';
import { driveWords, markedVisitDates, overlapsByList } from '../../src/services/dayOrder';

let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), ok ? '' : `want ${JSON.stringify(want)}`); };
const tz = 'America/Denver';

// T5 / R3-10: Thu's six T cards 39, 39, 40, 40, 40, 40 -> 4 Toss-up (was "3/10 · Long shot day"); Tue's one 77% -> 8
const plan = (ps: number[]) => ({ visits: ps.map((p, i) => ({ stop_id: `s${i}`, p_good: p })) }) as any;
const all = () => 'A';
eq('Thu number', tenText(dayTen(plan([0.391, 0.389, 0.40, 0.402, 0.399, 0.40]), all)), '4');
eq('Thu word', tenVerdict(dayTen(plan([0.391, 0.389, 0.40, 0.402, 0.399, 0.40]), all)), 'even');
eq('Tue one 77% stop (round 12: 7)', tenText(dayTen(plan([0.77]), all)) + tenVerdict(dayTen(plan([0.77]), all)), '7good');
eq('Wed 23 / 34 / 50 / 50 -> 39% -> 3 (round 12)', tenText(dayTen(plan([0.23, 0.34, 0.5, 0.5]), all)), '3');
eq('a 39.6% card reads 40% and Toss-up', verdictOf(0.396), 'even');
eq('a 69.6% card reads 70% and Good bet', verdictOf(0.696), 'good');
eq('9.4% is Skip', verdictOf(0.094), 'skip');

// NEW-3: the count's size must fit the chance beside it
eq('Moulton all 6 hidden / 34% (sweep 2 B-3: lean)', peaksWords(0, 6, 34), 'all 6 lean hidden');
eq('North of Kelly all 6 hidden / 23% (sweep 2: lean)', peaksWords(0, 6, 23), 'all 6 lean hidden');
eq('Thu Oxbow 6 of 7 hidden / 39%', peaksWords(1, 7, 39), SPLIT_WORDS);
eq('Teton Point 6 of 7 hidden / 35%', peaksWords(1, 7, 35), SPLIT_WORDS);
eq('all 6 hidden / 5% stays', peaksWords(0, 6, 5), 'all 6 say peaks hidden');
eq('all 6 hidden / 12%: 12 points off, more than half a source (round 12)', peaksWords(0, 6, 12), 'all 6 lean hidden');
eq('all 6 hidden / 8% stays', peaksWords(0, 6, 8), 'all 6 say peaks hidden');
eq('5 of 6 hidden / 25%: 8 points off the 17% it reads as, unsure (round 13)', peaksWords(1, 6, 25), 'sources unsure about the peaks');
eq('all 6 out / 77% stays (Good bet)', peaksWords(6, 6, 77), 'all 6 say peaks out');
eq('all 6 out / 50% (Toss-up: lean, sweep 2)', peaksWords(6, 6, 50), 'all 6 lean out');
eq('4 of 6 out / 64% stays', peaksWords(4, 6, 64), '4 of 6 say peaks out');
eq('round 5 direction: all 6 hidden / 40% (lean)', peaksWords(0, 6, 40), 'all 6 lean hidden');
eq('round 5 direction: 4 of 6 hidden / 47%', peaksWords(2, 6, 47), SPLIT_WORDS);
eq('no chance given: the count as is', peaksWords(0, 6, null), 'all 6 say peaks hidden');
eq('best window 1 of 6 / 35%', peaksOutIn(1, 6, 35), SPLIT_WORDS);
eq('best window 2 of 6 / 30% stays', peaksOutIn(2, 6, 30), 'peaks out in 2 of 6 forecasts');
// every combination: a count is never shown whose share is > 15 points off a chance under 70%, nor one pointing the other way
for (let of = 2; of <= 8; of++) for (let n = 0; n <= of; n++) for (let pct = 0; pct <= 100; pct++) {
  const w = peaksWords(n, of, pct);
  if (w === SPLIT_WORDS || w === UNSURE_WORDS || / lean (hidden|out)$/.test(w)) continue;   // a lean says 'none sure' with the number beside it
  if (/lean hidden$/.test(w) && (n !== 0 || pct >= 50)) eq(`lean hidden ${n}/${of} beside ${pct}%`, w, 'only when none out and under 50');
  const share = (100 * n) / of;
  const wrongWay = (of - n > n && pct >= 40) || (n > of - n && pct < 40);
  if (wrongWay || (pct < 70 && Math.abs(share - pct) > 15)) eq(`count ${n}/${of} beside ${pct}%`, w, 'split or unsure');
}

// T10: the day weather's part words come off the cards (same count, same number) and daylight slots only
const at = (h: number, m = 0) => new Date(Date.UTC(2026, 11, 3, 7 + h, m)).toISOString();   // MST = UTC-7
const slot = (h: number, m: number, out: number, n: number, of = 7) => ({ t: at(h, m), out, n, of });
const sky = { slots: [slot(9, 0, 30, 1), slot(12, 0, 30, 1), slot(12, 45, 31, 1), slot(15, 0, 20, 1), slot(20, 0, 2, 0), slot(22, 0, 1, 0)] };
const cards = [{ at: Date.parse(at(12, 0)), pct: 40 }, { at: Date.parse(at(12, 45)), pct: 40 }];
eq('Thu afternoon reads its 12:00 / 12:45 cards', skyParts(sky, tz, { cards })[1], `Afternoon: ${SPLIT_WORDS} · 40%`);   // look-around #9: the chance follows the words
eq('the card words at the same slot', peaksWords(1, 7, 40), SPLIT_WORDS);
const lit = (iso: string) => { const h = (Date.parse(iso) / 3600000 - 7 + 48) % 24; return h >= 7.6 && h <= 16.75; };
eq('no cards: daylight slots only (night slots left out)', skyParts(sky, tz, { lit })[1], `Afternoon: ${peaksWords(1, 7, Math.round((30 + 31 + 20) / 3))} · ${Math.round((30 + 31 + 20) / 3)}%`);
eq('morning with no card', skyParts(sky, tz, { cards, lit })[0], `Morning: ${peaksWords(1, 7, 30)} · 30%`);

// R3-1: a card shows the reading for its own time
const row = (stop_id: string, h: number, c: number) => ({ stop_id, forecast_valid_for: `${at(h)}`, temperature_c: c });
const rows = [row('kelly', 14, 3.9), row('oxbow', 7, -1.1), row('moulton', 8, 0), row('far', 7, -9)];
const pos = (id: string) => ({ kelly: { lat: 43.66, lng: -110.62 }, oxbow: { lat: 43.865, lng: -110.548 }, moulton: { lat: 43.66, lng: -110.66 }, far: { lat: 44.6, lng: -111.0 } } as any)[id] ?? null;
const t730 = tripMs('2026-12-03', 7 * 60 + 30, tz);
eq('card time 7:30 AM is 14:30 UTC', t730 != null ? new Date(t730).toISOString() : null, '2026-12-03T14:30:00.000Z');
eq('North of Kelly at T 7:30 AM: not its 2 PM 39°F', weatherAt(rows[0], rows, t730, pos, 'kelly')?.stop_id, 'moulton');
eq('at its own 2 PM: its own row', weatherAt(rows[0], rows, tripMs('2026-12-03', 14 * 60, tz), pos, 'kelly')?.stop_id, 'kelly');
eq('nothing near in time: no reading', weatherAt(rows[0], rows, tripMs('2026-12-03', 11 * 60, tz), pos, 'kelly'), null);
eq('a far stop is never borrowed', weatherAt(rows[0], [rows[0], rows[3]], t730, pos, 'kelly'), null);
eq('no time given: own row', weatherAt(rows[0], rows, null, pos, 'kelly')?.stop_id, 'kelly');

// R3-2: the cameras' majority now
const now = Date.parse('2026-12-01T22:40:00Z');
const fr = (vis: boolean | null, minAgo: number) => ({ frame: { hills_visible: vis, taken_at: new Date(now - minAgo * 60000).toISOString() } });
const c3 = camerasNow([fr(false, 5), fr(false, 10), fr(false, 20), fr(null, 3)], now);
eq('three cameras hidden', c3 && camNowText(c3), 'Cameras now: peaks hidden (3 of 3)');
eq('against all 6 out 77%', camerasDisagree(c3, 77), true);
eq('not against a 20% Long shot', camerasDisagree(c3, 20), false);
eq('old readings do not count', camerasNow([fr(false, 200), fr(false, 300)], now), null);
eq('one camera is not a majority', camerasNow([fr(true, 5)], now), null);
eq('a tie says nothing', camerasNow([fr(true, 5), fr(false, 5)], now), null);
const cc = camerasNow([fr(true, 5), fr(true, 8), fr(false, 9)], now);
eq('clear 2 of 3 against 23%', cc && camerasDisagree(cc, 23) ? camNowText(cc) : null, 'Cameras now: peaks clear (2 of 3)');

// R3-11: a long stay's best moment that is still a Long shot is not "best"
eq('best of your stay at 45%', stayBestWords(45), 'best of your stay');
eq('all hidden at 12%: highest chance', stayBestWords(12), "your stay's highest chance");

// S6 / R3-3: the reason names the stop that really holds the best window, and a move to a lower chance never borrows it
const hm = (h: number, m = 0) => h * 60 + m;
const wed = [{ name: 'Snake River Overlook', from: hm(14, 30), to: hm(16, 10) }, { name: 'Cunningham Cabin', from: hm(16, 30), to: hm(17, 10) },
  { name: 'T.A. Moulton Barn', from: hm(8, 15), to: hm(12, 20) }];
eq('Moulton: best 4:00-4:45 PM goes to Cunningham', tMoveWhy({ visits: wed, winFrom: hm(16), winTo: hm(16, 45), youFrom: hm(8), youTo: hm(12, 5), youLabel: '8:00 AM', tP: 0.34, youP: 0.34 }),
  'its best hour goes to Cunningham Cabin');
eq('North of Kelly 44% at 2 PM -> 23% at 7:30 AM: lower, said plainly, no reason (round 13)', tMoveWhy({ visits: wed, winFrom: hm(16), winTo: hm(16, 45), youFrom: hm(14), youTo: hm(14, 30), youLabel: '2:00 PM', tP: 0.23, youP: 0.44 }),
  'T moved it to a lower chance (44% at your 2:00 PM)');
eq('lower chance, your time held by Snake River', tMoveWhy({ visits: wed, winFrom: hm(16), winTo: hm(16, 45), youFrom: hm(15), youTo: hm(15, 30), youLabel: '3:00 PM', tP: 0.23, youP: 0.44 }),
  'T moved it to a lower chance (44% at your 3:00 PM); your 3:00 PM goes to Snake River Overlook');
eq('window free: route', tMoveWhy({ visits: [], winFrom: hm(16), winTo: hm(16, 45), youFrom: hm(9), youTo: hm(9, 30), youLabel: '9:00 AM', tP: 0.5, youP: 0.48 }), "fits T's route that day");

// R3-7: no "Moved here" for a place already on Phil's list that day
eq('Snake River on Tue, already on the list', moveWhyPlain('moved here from your Fri, Nov 27: good in 8 of 51 forecasts today', '2026-12-01', true), null);
eq('really moved here', moveWhyPlain('moved here from your Fri, Nov 27: good in 8 of 51 forecasts today', '2026-12-01', false), 'Moved here from another day');
eq('a time move is still said', moveWhyPlain('moved from your 8:45 AM to 10:15 AM: good in 14 of 51 forecasts then vs 7 of 51 at yours', '2026-12-01', true), 'Moved from your 8:45 AM to 10:15 AM');

// T15 / R3-4: a drive longer than the gap says how late it arrives
eq('Mon 19 min drive, 5 min gap', driveWords(19, 5).text, '19 min drive, arrives 14 min late');
eq("T's Wed 41 min into Sleep 5 min later", driveWords(41, 5).text, '41 min drive, arrives 36 min late');
eq('a drive that fits', driveWords(23, 40).text, '23 min');
eq('overlap', driveWords(22, -220).text, '22 min drive, but the stops overlap by 3h 40m');
eq('within 2 min fits', driveWords(12, 10).late, false);

// T11: the visit that earned a mark
const tripDays = [{ date: '2026-11-27', stops: [{ id: 'gv1', name: 'Glacier View Turnout' }] }, { date: '2026-11-28', stops: [{ id: 'gv2', name: 'Glacier View Turnout' }, { id: 'bp1', name: 'Blacktail Ponds Overlook' }] },
  { date: '2026-11-29', stops: [{ id: 'bp2', name: 'Blacktail Ponds Overlook' }] }, { date: '2026-12-03', stops: [{ id: 'gv3', name: 'Glacier View Turnout' }] }];
const mk = markedVisitDates([{ stop_id: 'gv3', shot_status: 'nailed', shot_at: '2026-11-29T02:05:36Z' }, { stop_id: 'bp2', shot_status: 'nailed', shot_at: '2026-11-29T02:05:21Z' }], tripDays, tz);
eq('Glacier View: marked Sat 7:05 PM -> the Sat visit', [mk.get('gv1'), mk.get('gv2'), mk.get('gv3')], ['2026-11-28', '2026-11-28', '2026-11-28']);
eq('Blacktail: the Sat visit, not Sun', [mk.get('bp1'), mk.get('bp2')], ['2026-11-28', '2026-11-28']);

// R3-9: a faded row is checked against Phil's own list at his own times, moved rows included
const wedRows = [{ name: 'Oxbow Bend', time_label: '7:10 AM', duration_minutes: 75 }, { name: 'T.A. Moulton Barn', time_label: '8:15 AM', duration_minutes: 245 },
  { name: 'Cunningham Cabin', time_label: '8:40 AM', duration_minutes: 40 }];
const lm = (l?: string | null) => { const m = (l ?? '').match(/^(\d+):(\d+) (AM|PM)$/); return m ? (+m[1] % 12 + (m[3] === 'PM' ? 12 : 0)) * 60 + +m[2] : null; };
const ov = overlapsByList(wedRows, [{ kind: 'skipped' }, { kind: 'moved', mineTime: '8:00 AM' }, { kind: 'skipped' }], lm);
eq('faded Oxbow names your Moulton', ov.get(0), ['T.A. Moulton Barn at 8:00 AM']);
eq('faded Cunningham names your Moulton', ov.get(2), ['T.A. Moulton Barn at 8:00 AM']);
eq("T's Moulton (green) names no faded row", ov.get(1), undefined);

// R3-13: a tile whose week is not read yet says nothing (never "not planned")
eq('unknown tile', tileWords({ past: false, planned: false, changes: 0, moves: 0, unknown: true }).text, '');
eq('not planned tile', tileWords({ past: false, planned: false, changes: 0, moves: 0 }).text, 'not planned');
// S2: mostly high cloud
eq('Jenny 96 / low 39 / high 100: not mostly high (sweep 2 B-10: low under 30)', cloudHigh(96, 39, 100), false);
eq('Jenny 96 / low 22 / high 100: high cloud', cloudHigh(96, 22, 100), true);
eq('Oxbow 100 / low 100: not high', cloudHigh(100, 100, 100), false);
eq('Willow 95 / low 93 / high 11: not high', cloudHigh(95, 93, 11), false);

console.log(fail ? `${fail} FAILED` : 'ALL PASS');
if (fail) process.exit(1);
