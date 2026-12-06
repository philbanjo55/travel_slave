// "Wanted, not today" (Phil, 5 Dec 2026): which stops show at the bottom of today's page and on the Stops page, which day
// page shows them, the card's line, and the Accept sheet's words (services/wantedPure).
// npx esbuild tools/day_number/wanted_test.ts --bundle --platform=node --outfile=/tmp/w.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/w.js
import { asideSplit, lengthsFrom, nailedFrom, offDaySunDate, visitIsOver, wantedDayId, wantedLine, wantedLines, wantedStops } from '../../src/services/wantedPure';
import { acceptLine } from '../../src/services/plannerDay';
import { photoGroupStops, stopPagePhotos } from '../../src/utils/photoGroups';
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
eq('Accept line, main app words', acceptLine(pv), '9 stops change: 1 moved or added · 2 set aside · 6 only reordered or new drive time');
eq('Accept line', acceptLine(pv, true), '9 stops change: 1 moved or added · 1 to Wanted, not today · 1 extra visit off · 6 only reordered or new drive time');
eq('detail, one', wantedLines([pv.set_aside[0]]), ['Taggart & Bradley Lakes leaves Tue. It stays rated; T can put it on a later day.']);
eq('detail, two', wantedLines([pv.set_aside[0], { name: 'Swan Lake', from: '2026-12-09' }]),
  ['Taggart & Bradley Lakes leaves Tue.', 'Swan Lake leaves Wed.', 'They stay rated; T can put them on a later day.']);
eq('detail, none', wantedLines([]), []);

// F4: places, not entries (two entries of one place leave together: one line, one count, the earliest day)
const pv2 = {
  stops_changed: 6,
  days: [{ date: '2026-12-06', stops: [{ name: 'Oxbow Bend', kind: 'planned', time_label: '7:30 AM' }] }],
  set_aside: [{ name: 'Taggart & Bradley Lakes', from: '2026-12-09' }, { name: 'taggart & bradley lakes ', from: '2026-12-08' },
              { name: 'Oxbow Bend', from: '2026-12-07' }, { name: 'Oxbow Bend', from: '2026-12-08' }],
};
eq('F4 split counts places', [asideSplit(pv2).wanted.length, asideSplit(pv2).extra.length], [1, 1]);
eq('F4 wanted keeps the earliest day', asideSplit(pv2).wanted[0].from, '2026-12-08');
eq('F4 Accept line: Wanted in places, the other entries extra visits, parts add up', acceptLine(pv2, true), '6 stops change: 0 moved or added · 1 to Wanted, not today · 3 extra visits off · 2 only reordered or new drive time');
eq('F4 detail: one place, one line', wantedLines(pv2.set_aside.slice(0, 2)), ['taggart & bradley lakes  leaves Tue. It stays rated; T can put it on a later day.']);

// F5: a visit already over does not keep its place
const tripDays5 = [{ date: '2026-12-05', stops: [{ name: 'Snake River Overlook', time_label: '7:30 AM', duration_minutes: 60 }] },
                   { date: '2026-12-06', stops: [{ name: 'Oxbow Bend', time_label: '8:00 AM', duration_minutes: 45 }] }];
const ctx = (min: number) => ({ today: '2026-12-05', min, lengthOf: lengthsFrom(tripDays5) });
const pv5 = {
  stops_changed: 3,
  days: [
    { date: '2026-12-04', stops: [{ name: 'Glacier View Turnout', kind: 'stay', time_label: '9:00 AM' }] },        // past day
    { date: '2026-12-05', stops: [{ name: 'Snake River Overlook', kind: 'stay', time_label: '7:30 AM' }] },        // today, frozen
    { date: '2026-12-06', stops: [{ name: 'Oxbow Bend', kind: 'planned', time_label: '8:00 AM' }] },
  ],
  set_aside: [{ name: 'Glacier View Turnout', from: '2026-12-07' }, { name: 'Snake River Overlook', from: '2026-12-07' },
              { name: 'Oxbow Bend', from: '2026-12-08' }],
};
const names = (xs: any[]) => xs.map(x => x.name);
eq('F5 no clock: every row keeps (old rule)', names(asideSplit(pv5).wanted), []);
eq('F5 8 AM: past day keeps nothing, today\'s visit still on', [names(asideSplit(pv5, ctx(480)).wanted), names(asideSplit(pv5, ctx(480)).extra)],
  [['Glacier View Turnout'], ['Snake River Overlook', 'Oxbow Bend']]);
eq('F5 8:30 AM is the end: still on', names(asideSplit(pv5, ctx(510)).wanted), ['Glacier View Turnout']);
eq('F5 noon: today\'s visit over too', [names(asideSplit(pv5, ctx(720)).wanted), names(asideSplit(pv5, ctx(720)).extra)],
  [['Glacier View Turnout', 'Snake River Overlook'], ['Oxbow Bend']]);
eq('F5 Accept line at noon', acceptLine(pv5, true, ctx(720)), '3 stops change: 0 moved or added · 2 to Wanted, not today · 1 extra visit off');
eq('visit over: no length, past start', visitIsOver('2026-12-05', '7:30 AM', null, '2026-12-05', 451), true);
eq('visit over: tomorrow', visitIsOver('2026-12-06', '7:30 AM', 30, '2026-12-05', 1400), false);
eq('visit over: no clock, today', visitIsOver('2026-12-05', '7:30 AM', 30, '2026-12-05', null), false);

// F5 in the wanted list: a visit today that is over does not hide the place
const daysW = [{ id: 'dd', date: '2026-12-05', stops: [{ id: 'sroT', name: 'Snake River Overlook', time_label: '7:30 AM', duration_minutes: 60 }] }];
const tripW = { days: daysW, aside: [{ id: 'sroW', name: 'Snake River Overlook', day_id: null }] };
const setW = new Map<string, any>([['sroW', S('GOD')], ['sroT', S('GOD')]]);
eq('F5 wanted: no clock, today\'s visit hides it', wantedStops(tripW, setW, '2026-12-05').map(s => s.id), []);
eq('F5 wanted: 8 AM, visit under way hides it', wantedStops(tripW, setW, '2026-12-05', null, 480).map(s => s.id), []);
eq('F5 wanted: 9 AM, visit over: wanted again', wantedStops(tripW, setW, '2026-12-05', null, 540).map(s => s.id), ['sroW']);

// F1: the date a stop on no day is drawn for
eq('sun date: in the trip, today', offDaySunDate(days, '2026-12-05'), '2026-12-05');
eq('sun date: before the trip, its first day', offDaySunDate(days, '2026-11-30'), '2026-12-04');
eq('sun date: after the trip, today', offDaySunDate(days, '2026-12-09'), '2026-12-09');

// F8: photos of a stop on no day
const P = (id: string) => ({ id, position: 1 });
const tripP = {
  days: [{ id: 'd1', stops: [{ id: 'a1', name: 'Oxbow Bend', day_id: 'd1', photo_group: 'g1', stop_photos: [P('pa1')] },
                             { id: 'b1', name: 'Swan Lake', day_id: 'd1', stop_photos: [P('pb1')] }] }],
  aside: [{ id: 'aX', name: 'Oxbow Bend', day_id: null, photo_group: 'g1', stop_photos: [P('paX')] },
          { id: 'bX', name: 'swan lake', day_id: null, stop_photos: [P('pbX'), P('pb1')] },
          { id: 'cX', name: 'Teton Point Turnout', day_id: null, photo_group: 'g9', stop_photos: [P('pcX')] }],
};
const ids = (xs: any[]) => xs.map(x => x.id).sort();
eq('F8 group with a mate on a day: the group', ids(photoGroupStops(tripP, tripP.aside[0])), ['a1', 'aX']);
eq('F8 day stop sees its wanted group mate', ids(photoGroupStops(tripP, tripP.days[0].stops[0])), ['a1', 'aX']);
eq('F8 no group: own + the place by name', ids(photoGroupStops(tripP, tripP.aside[1])), ['b1', 'bX']);
eq('F8 group with no mate on a day: own + by name', ids(photoGroupStops(tripP, tripP.aside[2])), ['cX']);
eq('F8 a photo shows once', ids(stopPagePhotos(tripP, 'bX')), ['pb1', 'pbX']);
eq('F8 day stop with no group: unchanged', ids(photoGroupStops(tripP, tripP.days[0].stops[1])), ['b1']);
// Checkers 5 Dec: a nailed place's entry Accept takes off is an extra visit off, never "to Wanted, not today"
const nTrip = { days: [{ id: 'n1', date: '2026-12-04', stops: [{ id: 'gv1', name: 'Glacier View Turnout' }] }], aside: [] };
const nSet = new Map<string, any>([['gv1', { stop_id: 'gv1', tier: 'S', shot_status: 'nailed' }]]);
const nPv = { days: [{ date: '2026-12-08', stops: [] }], set_aside: [{ id: 'gv9', name: 'glacier view turnout', from: '2026-12-08' },
                                                                    { id: 'tg9', name: 'Taggart & Bradley Lakes', from: '2026-12-08' }] };
const nCtx = { today: '2026-12-05', min: 600, nailed: nailedFrom(nTrip, nSet) };
eq('nailed: extra, not wanted', [asideSplit(nPv, nCtx).wanted.map(x => x.id), asideSplit(nPv, nCtx).extra.map(x => x.id)], [['tg9'], ['gv9']]);
eq('nailed: without settings unchanged', asideSplit(nPv, { today: '2026-12-05', min: 600 }).wanted.length, 2);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
process.exit(fail ? 1 : 0);
