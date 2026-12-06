// Parity fixes, helper A (2 Dec 2026): Q-02, Q-03, Q-05, Q-11, Q-12, Q-14, Q-17 (pure parts, plus chanceFor with the
// day-sky RPC stubbed and a memory AsyncStorage).
// npx esbuild tools/day_number/parity_a_test.ts --bundle --platform=node --outfile=/tmp/pa.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage-mem.js && node /tmp/pa.js
import { planTen, planVisits, dayTen, tenText } from '../../src/services/plannerWords';
import { chanceFor, frameSummary, withTripTz } from '../../src/services/planner';
import { supabase } from '../../src/services/supabase';
import { dayScore } from '../../src/services/plannerDay';
import { driveBetween } from '../../src/services/dayOrder';
import { camNowText, camerasNow, tVoteNow } from '../../src/services/cameraAge';
import AsyncStorage from '@react-native-async-storage/async-storage';

let fail = 0;
const eq = (name: string, got: any, want: any) => {
  const ok = typeof want === 'number' && typeof got === 'number' ? Math.abs(got - want) < 1e-9 : JSON.stringify(got) === JSON.stringify(want);
  if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want));
};
const tz = 'America/Denver';
const iso = (h: number, m = 0) => new Date(Date.UTC(2026, 11, 2, 7 + h, m)).toISOString();   // Jackson local (MST) -> UTC
const tiers: Record<string, string> = { sr: 'GOD', jl: 'S', cun: 'S', cun2: 'S', ox: 'A', em: 'C' };
const tierOf = (id: string) => tiers[id] ?? null;
const V = (stop_id: string, name: string, h: number, len: number, p: number, extra: any = {}) =>
  ({ stop_id, name, start: iso(h), end: new Date(Date.parse(iso(h)) + len * 60_000).toISOString(), p_good: p, rated: true, ...extra });

// ---- Q-03 / Q-14: one day number, tile and bar ------------------------------------------------------------------------
// T's plan today: Cunningham 7:15 AM done by T (33%), Snake River 9:00-9:45 (76%), Cunningham again 4:30 PM (47%),
// Jenny Lake 11:00 AM-5:00 PM (77%), Oxbow 3:00-3:30 PM (40%, nailed), a hotel row.
const best = { visits: [V('cun', 'Cunningham Cabin', 7.25, 30, 0.33, { done: true }), V('sr', 'Snake River Overlook', 9, 45, 0.76),
  V('jl', 'Jenny Lake', 11, 360, 0.77), V('ox', 'Oxbow Bend', 15, 30, 0.4), V('cun2', 'Cunningham Cabin', 16.5, 40, 0.47),
  { stop_id: 'hotel', name: 'Motel', start: iso(18), booked: true, p_good: 1 }] } as any;
const nailed = new Set(['ox']);
// Closed tile before: dayTen counted both Cunningham entries, Oxbow (nailed) and not the done one
eq('old dayTen (for the record)', tenText(dayTen(best, tierOf)), '6');
// 10:00 AM: Snake River over by the clock (T has not re-planned since), Oxbow nailed, Cunningham once (4:30 PM)
const now10 = Date.parse(iso(10));
eq('planTen at 10 AM = Jenny 77, Cunningham 47', planTen(best, tierOf, { nailed, nowMs: now10 }), (77 + 47) / 20);
eq('planVisits at 10 AM = the curve', planVisits(best, tierOf, { nailed, nowMs: now10 }).map(v => v.stop_id), ['jl', 'cun2']);
eq('no clock (another day): Snake River counts', planTen(best, tierOf, { nailed }), (76 + 77 + 47) / 30);
// a place twice on the day counts once, at its better visit
const twice = { visits: [V('cun', 'Cunningham Cabin', 8.5, 40, 0.2), V('cun2', 'Cunningham Cabin', 16.5, 40, 0.56)] } as any;
eq('place twice counts once (better visit)', planTen(twice, tierOf), 5.6);
// your own row that is T's visit (same place, < 10 min apart): the card's number (your plan's visit)
const mine = { visits: [V('jl', 'Jenny Lake', 11.1, 360, 0.75), V('cun2', 'Cunningham Cabin', 15, 40, 0.3)] } as any;
eq('your row within 10 min: card number', planVisits(best, tierOf, { mine, nailed, nowMs: now10 }).map(v => v.shown), [0.75, 0.47]);
// dayScore (the day bar) and the tile give the same number with the same inputs
const run = { id: 'r', created_at: iso(6), params: { tz }, stats: { days: [{ trip_date: '2026-12-02' }] } } as any;
const core = { run, best, mine, tiers: new Map(Object.entries(tiers)), nailed, week: null } as any;
const sc = dayScore(core, '2026-12-02', [], [], now10);
eq('day bar ten = tile ten', sc?.ten, planTen(best, tierOf, { mine, nailed, nowMs: Date.parse(iso(10)) }));

// ---- Q-05: drive line only from T's matrix ----------------------------------------------------------------------------
const a = { id: 'a', time_label: '9:00 AM', duration_minutes: 30 }, b = { id: 'b', time_label: '10:00 AM', drive_override_minutes: 4 };
const ml = (l?: string | null) => (l === '9:00 AM' ? 540 : l === '10:00 AM' ? 600 : null);
eq('old look: stored leg while no matrix', driveBetween(a, b, a, null, ml).min, 4);
eq('new look: no minutes until the matrix', driveBetween(a, b, a, null, ml, true).min, null);
eq('new look: the matrix', driveBetween(a, b, a, new Map([['a>b', 22]]), ml, true).min, 22);

// ---- Q-11: which cameras ----------------------------------------------------------------------------------------------
const nowMs = Date.parse('2026-12-02T21:05:00Z');
const fr = (v: boolean, min: number) => ({ frame: { hills_visible: v, taken_at: new Date(nowMs - min * 60_000).toISOString() } });
const near = camerasNow([fr(false, 20), fr(false, 30)], nowMs, 75, 'Nearest 3 cameras now');
eq('stop page names its cameras', near && camNowText(near), 'Nearest 3 cameras now: peaks hidden (2 of 2)');
eq('no name: the old words', camNowText(camerasNow([fr(false, 20), fr(false, 30)], nowMs)!), 'Cameras now: peaks hidden (2 of 2)');
const vote = { hr: '2026-12-02T20:00:00Z', cam_a: 1, cams: 10, cams_hidden: 10, airport: 1 };
eq("trip page: T's vote", camNowText(tVoteNow(vote, nowMs)!), "T's cameras + airport now: peaks hidden (11 of 11)");
eq('T vote clear, airport hidden', camNowText(tVoteNow({ hr: '2026-12-02T20:00:00Z', cam_a: 0, cams: 5, cams_hidden: 1, airport: 1 }, nowMs)!),
  "T's cameras + airport now: peaks clear (4 of 6)");
eq('T vote too old', tVoteNow(vote, Date.parse('2026-12-02T22:00:00Z')), null);
eq('T vote of one camera', tVoteNow({ ...vote, cams: 1, cams_hidden: 1 }, nowMs), null);

// ---- Q-12: one wording for a camera reading ---------------------------------------------------------------------------
const f = (x: any) => ({ id: '1', captured_at: '', url: null, label: 'low_cloud', hills_visible: false, cloud_on_hills: 'covering_hills',
  sun_on_land: false, label_note: null, label_model: null, label_error: null, phil_label: null, ...x });
eq('reading = Feeds words', frameSummary(f({})), 'Peaks hidden, cloud covering the peaks');
eq('clear', frameSummary(f({ label: 'clear', hills_visible: true, cloud_on_hills: null })), 'Peaks clear');
eq('dark: the label', frameSummary(f({ label: 'dark', hills_visible: null })), 'Too dark to read');
eq('not read', frameSummary(f({ label: null, hills_visible: null, label_error: 'read tonight' })), 'Read tonight');

// ---- Q-17: the trip's zone on a run -----------------------------------------------------------------------------------
eq('trip zone wins', withTripTz({ params: { tz: 'UTC' } } as any, tz).params.tz, tz);
eq('no trip zone: the run keeps its own', withTripTz({ params: { tz: 'UTC' } } as any, null).params.tz, 'UTC');

// ---- Q-02: one chance from every loader -------------------------------------------------------------------------------
(async () => {
  // Emily's Pond (fine under cloud: no peaks), T's calibrated 97%; the day's sky says 76% over its stay
  const sky = { made: iso(0), of: 7, slots: [6.75, 7, 7.25, 7.5, 7.75, 8, 8.25, 8.5, 8.75, 9, 9.25, 9.5].map((h, i) => ({ t: iso(h), out: i < 11 ? 33 : 76, n: 2, of: 7 })) };
  const calls: string[] = [];
  (supabase as any).rpc = async (fn: string, args: any) => {
    calls.push(`${fn}:${args.p_trip}`);
    if (args.p_trip === 'trip-offline') return { data: null, error: { message: 'Network request failed' } };
    return { data: sky, error: null };
  };
  const plan = () => ({ visits: [{ stop_id: 'em', name: "Emily's Pond Levee", start: iso(6.75), end: iso(9.75), chance: 0.97, p_good: 0.9, rated: true }] }) as any;
  const frun = { ...run, stats: { days: [{ date: '2026-12-01', trip_date: '2026-12-01' }] } };
  const days = [{ stops: [{ id: 'em', lat: 43.6, lng: -110.8, duration_minutes: 180 }] }];
  const p1 = plan(); await chanceFor('trip-a', frun, [p1], days);
  eq('online: the sky, as the trip page', p1.visits[0].p_good, 0.76);
  // with no signal: the sky saved on the phone (from an earlier good read)
  await AsyncStorage.setItem('daysky:trip-offline:2026-12-01', JSON.stringify(sky));
  const p2 = plan(); await chanceFor('trip-offline', frun, [p2], days);
  eq('offline: the saved sky, same number', p2.visits[0].p_good, 0.76);
  // a day on typical light: no sky asked, T's own chance
  const n0 = calls.length;
  const p3 = plan(); await chanceFor('trip-a', { ...frun, stats: { days: [{ date: '2026-12-05', trip_date: '2026-12-05', light_only: true }] } }, [p3], days);
  eq('typical light: no sky read', calls.length, n0);
  eq('typical light: T chance', p3.visits[0].p_good, 0.97);
  // a preview run (another date's forecast as this day): no sky
  const p4 = plan(); await chanceFor('trip-a', { ...frun, stats: { days: [{ trip_date: '2026-12-01', date: '2026-11-28' }] } }, [p4], days);
  eq('preview: T chance', p4.visits[0].p_good, 0.97);
  // the sky is read once a minute per day, whatever loader asks
  const n1 = calls.length;
  await chanceFor('trip-a', frun, [plan()], days);
  eq('second loader within a minute: no second read', calls.length, n1);
  console.log(fail ? `${fail} FAILED` : 'ALL PASS');
  process.exit(fail ? 1 : 0);
})();
