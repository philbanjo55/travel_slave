// "Wanted, not today" (Phil, 5 Dec 2026): which stops show at the bottom of today's page and on the Stops page, which day
// page shows them, the card's line, and the Accept sheet's words (services/wantedPure).
// npx esbuild tools/day_number/wanted_test.ts --bundle --platform=node --outfile=/tmp/w.js && node /tmp/w.js
import { asideSplit, wantedDayId, wantedLine, wantedLines, wantedStops } from '../../src/services/wantedPure';
import { acceptLine } from '../../src/services/plannerDay';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };

const days = [
  { id: 'd1', date: '2026-12-04', stops: [{ id: 'sro1', name: 'Snake River Overlook' }, { id: 'barn1', name: 'T.A. Moulton Barn' }] },
  { id: 'd2', date: '2026-12-05', stops: [{ id: 'ox2', name: 'Oxbow Bend' }] },
  { id: 'd3', date: '2026-12-06', stops: [{ id: 'sro3', name: 'snake river overlook ' }, { id: 'motel', name: 'Back at Mountain Modern Motel', shot_type: 'logistics' }] },
];
const aside = [
  { id: 'tag', name: 'Taggart & Bradley Lakes', day_id: null },        // rated, star: wanted
  { id: 'sroX', name: 'Snake River Overlook', day_id: null },          // same place on Sun (ahead): shows there instead
  { id: 'barnX', name: 'T.A. Moulton Barn', day_id: null },            // same place only on a past day: wanted
  { id: 'idea', name: 'Idea: Schwabacher Landing', day_id: null },     // tier null (Phil's own set-aside): out
  { id: 'glac', name: 'Glacier View Turnout', day_id: null },          // nailed: out
  { id: 'jen', name: 'Jenny Lake', day_id: null },                     // no star and no shot: out
  { id: 'jen2', name: 'Swan Lake', day_id: null },                     // no star in settings, shots not known: counted
  { id: 'park', name: 'Lot', day_id: null, shot_type: 'logistics' },    // logistics: out
  { id: 'tag2', name: 'TAGGART & Bradley Lakes', day_id: null },       // second entry of a wanted place: one entry
];
const S = (tier: string | null, star: string | null = 'v', shot_status: string | null = null) => ({ tier, star_vantage_id: star, shot_status });
const settings = new Map<string, any>([
  ['tag', S('B')], ['tag2', S('A')], ['sroX', S('GOD')], ['barnX', S('GOD')], ['idea', S(null)], ['glac', S('GOD', 'v', 'nailed')],
  ['jen', S('A', null)], ['jen2', S('B', null)], ['park', S('C')], ['sro1', S('GOD')], ['sro3', S('GOD')],
]);
const trip = { days, aside };
const hasShot = (id: string) => (id === 'jen' ? false : null);
const w = wantedStops(trip, settings, '2026-12-05', hasShot);
eq('wanted list, highest tier first', w.map(s => s.id), ['barnX', 'tag2', 'jen2']);
eq('before the trip every day counts as ahead: barn shows on Fri', wantedStops(trip, settings, '2026-12-01', hasShot).map(s => s.id), ['tag2', 'jen2']);
eq('nailed on another visit: out', wantedStops(trip, new Map([...settings, ['barn1', S('GOD', 'v', 'nailed')]]), '2026-12-05', hasShot).map(s => s.id), ['tag2', 'jen2']);
eq('no aside list (older saved copy): none', wantedStops({ days }, settings, '2026-12-05'), []);
eq('after Sunday: Snake River has no day ahead', wantedStops(trip, settings, '2026-12-07', hasShot).map(s => s.id), ['sroX', 'barnX', 'tag2', 'jen2']);

eq('day page: today', wantedDayId(days, '2026-12-05'), 'd2');
eq('day page: before the trip, its first day', wantedDayId(days, '2026-11-30'), 'd1');
eq('day page: after the trip, none', wantedDayId(days, '2026-12-07'), null);
eq('day page: no days', wantedDayId([], '2026-12-05'), null);

eq('line, both known', wantedLine('2026-12-08', { date: '2026-12-09', pct: 74 }), { lead: 'T left it off Tue · it can go on a later day', best: 'Best Wed 74%' });
eq('line, no day seen, no best', wantedLine(null, null), { lead: 'It can go on a later day', best: null });

const pv = {
  stops_changed: 9,
  days: [{ date: '2026-12-06', stops: [{ name: 'Snake River Overlook', kind: 'planned' }, { name: 'Oxbow Bend', kind: 'stay', moved_from: '2026-12-05' }] }],
  set_aside: [{ name: 'Taggart & Bradley Lakes', from: '2026-12-08' }, { name: 'Snake River Overlook', from: '2026-12-07' }],
};
eq('split: wanted vs extra visit', asideSplit(pv), { wanted: [pv.set_aside[0]], extra: [pv.set_aside[1]] });
eq('Accept line', acceptLine(pv), '9 stops change: 1 moved or added · 1 to Wanted, not today · 1 extra visit off · 6 only reordered or new drive time');
eq('detail, one', wantedLines([pv.set_aside[0]]), ['Taggart & Bradley Lakes leaves Tue. It stays rated; T can put it on a later day.']);
eq('detail, two', wantedLines([pv.set_aside[0], { name: 'Swan Lake', from: '2026-12-09' }]),
  ['Taggart & Bradley Lakes leaves Tue.', 'Swan Lake leaves Wed.', 'They stay rated; T can put them on a later day.']);
eq('detail, none', wantedLines([]), []);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
