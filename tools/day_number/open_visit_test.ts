// Which row a stop page opens for one of T's visits (services/openVisit, 7 Dec 2026): Teton Live's rows as they stood on
// Mon 7 Dec 2026, 6:20 AM MST (live data), and the cases of the bug hunt (F1, F2, F3, F6, F7, F8).
// npx esbuild tools/day_number/open_visit_test.ts --bundle --platform=node --outfile=/tmp/ov.js && node /tmp/ov.js
import { openVisit, rowOver } from '../../src/services/openVisit';
import { markedVisitDates } from '../../src/services/dayOrder';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), ok ? '' : `want ${JSON.stringify(want)}`); };

const R = (id: string, name: string, time_label: string, duration_minutes: number) => ({ id, name, time_label, duration_minutes });
const days = [
  { id: 'fri', date: '2026-12-04', stops: [R('sro4', 'Snake River Overlook', '2:30 PM', 45), R('gv4', 'Glacier View Turnout', '4:30 PM', 45)] },
  { id: 'sat', date: '2026-12-05', stops: [R('cun5', 'Cunningham Cabin', '7:30 AM', 40), R('tp5', 'Teton Point Turnout', '12:45 PM', 20), R('gv5', 'Glacier View Turnout', '3:30 PM', 40)] },
  { id: 'sun', date: '2026-12-06', stops: [R('gv6', 'Glacier View Turnout', '7:45 AM', 30), R('jen6', 'Jenny Lake', '8:45 AM', 300), R('tp6', 'Teton Point Turnout', '3:30 PM', 20), R('cun6', 'Cunningham Cabin', '4:30 PM', 40)] },
  { id: 'mon', date: '2026-12-07', stops: [R('moul7', 'T.A. Moulton Barn', '8:30 AM', 180), R('tpr7', 'Teton Park Road', '1:30 PM', 165)] },
  { id: 'tue', date: '2026-12-08', stops: [R('sro8', 'Snake River Overlook', '7:30 AM', 45)] },
  { id: 'wed', date: '2026-12-09', stops: [] },
  { id: 'thu', date: '2026-12-10', stops: [R('tp10', 'Teton Point Turnout', '11:15 AM', 20), R('sro10', 'Snake River Overlook', '12:00 PM', 85), R('gv10', 'Glacier View Turnout', '1:45 PM', 30)] },
];
const aside = [{ id: 'tag', name: 'Taggart & Bradley Lakes' }, { id: 'emily', name: "Emily's Pond" }];
const now = { date: '2026-12-07', min: 6 * 60 + 20 };

// F1: Mon's dashed "T adds this" Glacier View 8:45 AM (T's visit names Sunday's row gv6): Thursday's row, Monday shown
eq('F1 Glacier View Mon 8:45 -> Thu row, Mon shown', openVisit({ stopId: 'gv6', name: 'Glacier View Turnout' }, { date: '2026-12-07', time: '8:45 AM' }, days, now, aside, 'gv10'),
  { stopId: 'gv10', dayId: 'thu', viewDate: '2026-12-07', tTime: '8:45 AM' });
// the label's fromStop not given: still the nearest row ahead, never Sunday's
eq('F1 without fromStop', openVisit({ stopId: 'gv6', name: 'Glacier View Turnout' }, { date: '2026-12-07', time: '8:45 AM' }, days, now, aside, 'gv6'),
  { stopId: 'gv10', dayId: 'thu', viewDate: '2026-12-07', tTime: '8:45 AM' });
// F1: Cunningham has no row ahead: the place on no day (its last row's stop), Monday shown
eq('F1 Cunningham Mon 9:45 -> no row ahead, place page', openVisit({ stopId: 'cun6', name: 'Cunningham Cabin' }, { date: '2026-12-07', time: '9:45 AM' }, days, now, aside, 'cun6'),
  { stopId: 'cun6', dayId: null, viewDate: '2026-12-07', tTime: '9:45 AM' });
// F1: today's row counts until its stay has ended (Teton Park Road 1:30-4:15 PM)
const tpr = (min: number) => openVisit({ stopId: 'tpr7', name: 'Teton Park Road' }, { date: '2026-12-09', time: '10:00 AM' }, days, { date: '2026-12-07', min }, aside, 'tpr7');
eq('F1 Wed Teton Park Road, Mon row not over yet -> Mon row', tpr(14 * 60), { stopId: 'tpr7', dayId: 'mon', viewDate: '2026-12-09', tTime: '10:00 AM' });
eq('F1 Wed Teton Park Road after Mon row ended -> place page', tpr(16 * 60 + 30), { stopId: 'tpr7', dayId: null, viewDate: '2026-12-09', tTime: '10:00 AM' });
// F3: a moved card (Mon Moulton, your 8:30 AM, T's 11:30 AM): your own row, T's time with it
eq('F3 moved Moulton', openVisit({ stopId: 'moul7', name: 'T.A. Moulton Barn' }, { date: '2026-12-07', time: '11:30 AM' }, days, now, aside, 'moul7'),
  { stopId: 'moul7', dayId: 'mon', viewDate: '2026-12-07', tTime: '11:30 AM' });
// two rows of the place on the date: the one nearest T's time
eq('two rows on the day: nearest T', openVisit({ stopId: 'sro4', name: 'Snake River Overlook' }, { date: '2026-12-10', time: '12:15 PM' }, days, now, aside),
  { stopId: 'sro10', dayId: 'thu', viewDate: '2026-12-10', tTime: '12:15 PM' });
// F2: Stops page, best day Thu (T's 1:45 PM = your row): that row
eq('F2 Glacier View best Thu', openVisit({ stopId: 'gv4', name: 'Glacier View Turnout' }, { date: '2026-12-10', time: '1:45 PM' }, days, now, aside),
  { stopId: 'gv10', dayId: 'thu', viewDate: '2026-12-10', tTime: '1:45 PM' });
// F2: Stops page with no best day: the next row not yet over (Snake River: Tue), never Friday's first visit
eq('F2 Snake River, no best day', openVisit({ stopId: 'sro4', name: 'Snake River Overlook' }, null, days, now, aside), { stopId: 'sro8', dayId: 'tue' });
// F2: everything over and no best day: the last row as before
eq('F2 Cunningham, no best day', openVisit({ stopId: 'cun5', name: 'Cunningham Cabin' }, null, days, now, aside), { stopId: 'cun6', dayId: 'sun' });
// F6: old Planner Plans tab, Mon's Teton Point visit naming Saturday's row: Thursday's row, Monday shown
eq('F6 Teton Point Mon', openVisit({ stopId: 'tp5', name: 'Teton Point Turnout' }, { date: '2026-12-07', time: '10:30 AM' }, days, now, aside, 'tp5'),
  { stopId: 'tp10', dayId: 'thu', viewDate: '2026-12-07', tTime: '10:30 AM' });
// F7: a "Wanted, not today" stop opens as itself with its best day
eq('F7 wanted Taggart, best Wed', openVisit({ stopId: 'tag', name: 'Taggart & Bradley Lakes' }, { date: '2026-12-09', time: null }, days, now, aside, 'tag'),
  { stopId: 'tag', dayId: null, viewDate: '2026-12-09' });
// F8: a dashed card whose stop is set aside and no day has the place: that stop, on no day, the card's day shown
eq("F8 set-aside Emily's Pond", openVisit({ stopId: 'emily', name: "Emily's Pond" }, { date: '2026-12-08', time: '2:00 PM' }, days, now, aside),
  { stopId: 'emily', dayId: null, viewDate: '2026-12-08', tTime: '2:00 PM' });
eq('unknown place: nothing', openVisit({ stopId: 'x', name: 'Nowhere' }, { date: '2026-12-08' }, days, now, aside), null);
// rowOver: today's row over once its stay has ended
eq('rowOver Moulton 11:31', rowOver('2026-12-07', days[3].stops[0], { date: '2026-12-07', min: 11 * 60 + 31 }), true);
eq('rowOver Moulton 11:29', rowOver('2026-12-07', days[3].stops[0], { date: '2026-12-07', min: 11 * 60 + 29 }), false);
// F5: a mark names the visit that earned it, T's visits included (trip time zone)
const tMon = [{ name: 'Glacier View Turnout', date: '2026-12-07', start: '2026-12-07T15:45:00Z' }];
const mk = (at: string) => markedVisitDates([{ stop_id: 'gv10', shot_status: 'nailed', shot_at: at }], days, 'America/Denver', tMon).get('gv10');
eq('F5 nailed Mon 9:00 AM at T-added Glacier View -> Mon', mk('2026-12-07T16:00:00Z'), '2026-12-07');
eq('F5 marked Mon 7:00 AM, before T\'s 8:45 visit -> Sun', mk('2026-12-07T14:00:00Z'), '2026-12-06');
eq('F5 marked Sun 9 PM MST (Mon UTC) -> Sun, trip zone', mk('2026-12-07T04:00:00Z'), '2026-12-06');
eq('F5 without T visits as before -> Sun', markedVisitDates([{ stop_id: 'gv10', shot_status: 'nailed', shot_at: '2026-12-07T16:00:00Z' }], days, 'America/Denver').get('gv10'), '2026-12-06');
console.log(fail ? `${fail} FAILED` : 'all passed');
if (fail) process.exit(1);
