import { createClient } from 'jsr:@supabase/supabase-js@2';
import postgres from 'npm:postgres@3.4.4';
import { calChance, CAL_FALLBACK, regionOf, LIGHT_WORD, reasonText, goodShotsOf, moveWhyText } from './t2.ts';
import { outingSearch } from './outing_search.ts';

// SOLVER REPLAY (test bench, backend only; Phil 25 Oct 2026)
// Live candidate, 6 Dec 2026 (prepared, NOT deployed): the lab's file (solver-replay-lab, branch claude/photo-first) with its
// own address and the live-only parts kept (copyfix / look_margin, early_rest chainRest, the 2 Dec dawn set-aside fix).
// Carries the clear-day fix switches (mc_dedupe, sunrise_start, sunrise_outing_min, god_now, dyn_cands), all off by default.
// 7 Dec 2026 (Phil: fix + rule A into T on every trip): + the lab's god_now_min (rule A, 32e07b2) and keep_god_replan (rule B,
// df94622, carried but kept off), ported as is; both inert when their switches are absent.
// LAB COPY (8 Dec 2026, branch claude/jenny-fix): this file = solver-replay (BR) with its own address, plus two lab switches
// for the Jenny Lake miss on Teton Live (draft 18142): s_outing_guard and last_outing_first (both off = plans as BR).
// Lab, 29 Nov 2026 (Phil: "Past weeks we need to update to use the fast ones"): a lab bench run (lane 'lab', not live)
// may chain like a draft: run config chain = each step of a night calls the next itself, chain_nights = a finished
// night starts the next. Builds come from the tick; a night whose builds are missing gets no answer and the tick
// resets it after 2 min and builds them. Off (no chain switches) = unchanged.
// v103 (16 Nov 2026, Faroes boat trips not booked yet: "somewhere 18-21 May"): place day windows. A place may only be
// planned on the trip dates in its window: solver_stop_settings.window_from / window_to (trip-local dates, either end
// open; migration 20261116050000), or the bench fixture run config windows {stop_id: [from, to]} (wins over the
// table). Every search leaves a stop out on a date outside its window (night plan, drafts, Monte Carlo candidates,
// polish, every re-plan; a visit already begun stays); the every-place rule sees a place only on its window's dates,
// so a window in the future is not forced earlier, its last date is its last chance, and a window that has passed
// no longer makes the place required (nor a Monte Carlo miss). A window beats a Tell T note that wants the place
// that day. A once-only place with a window waits when a later forecast day inside it looks clearly better (run config
// window_hold, default 0.05; never on its last day, never for light-only days). No window anywhere = byte-identical to
// v102 (one extra read with the settings).
// v102 (15 Nov 2026, Phil: "if my initial plan has stop A on it but when I replan stop A is no longer there I want that
// to trickle down to the rest of the week so it gets planned somewhere automatically, at the same time"): one-pass
// Re-plan, planner version BH. Run config one_pass (live publish T runs): a finished Re-plan now (button, Tell T note,
// "I'm at X", sky report) goes straight on to the rest of the trip: RPC planner_t_rest queues a week draft from tomorrow
// whose starting state is today's NEW plan (its visits still ahead count as shot at their expected value and as seen,
// like a draft's own earlier days), so a place the re-plan dropped is open again and lands on its best later day,
// and nothing still planned today is planned again for nothing. The request's result carries rest = {run, seeded}.
// Run config chain_nights (drafts): each night, once done, starts the next itself instead of waiting for the 20-s tick
// (the tick still resets a step that got no answer in 2 min). Bench-only switches for the one-pass test: sim_mean = a
// draft that loads the truth (to grade its visits) still counts what it planned at its expected value, as live does;
// sim_info = night 0 stores each stop's subject group, place, weight and rules in stats.sim. All off = as v101.
// v84 (6 Nov 2026, Phil: count blue hour): run config blue = builds and light-only days score a clear blue hour as a
// good shot (lead + 10240); blue_judge = only the truth does (to judge plain T on the same rule).
// v82 (6 Nov 2026): run config sbfix = builds at lead + 5120 with the odds bug fixed (fit loads read sb = 0).
// v85 (6 Nov 2026): tool op audit {visits} (full rule check by exact search) and solve {polish: true} (grading).
// v93 (9 Nov 2026): the whole-day calculation steps an hour at a time and copies repeated members (v92 timed out).
// v98 (11 Nov 2026): a note is about its calendar day (no free stop before local midnight when that day or the day
// before has a note).
// v101 (11 Nov 2026): the Re-plan now step reads `here` from its own request row when the request does not carry it.
// v100 (11 Nov 2026, Tell T "where I really am"): a Re-plan now request may carry here {stop_id?, late_min?,
// stay_min?}: the rest of today is planned from where Phil really is and when he is really free. dry: true = the
// answer only, nothing published or saved (tests).
// v99 (11 Nov 2026): a place a note wants brings its keep-together partner in every search (the polish search added
// one Moulton barn alone and the next step threw the day out: 'no route' on 1 of 98 random-note nights), and the
// partner passes the day's other notes as the wanted place does (keepG), unless a note skips it by name.
// v97 (11 Nov 2026): run config whatif = a week draft that publishes nothing (what a note would cost, driven by
// edge function t-notes: planner_t_whatif_start / _step / _result); more note rules (max_stops, slow_roads, no_gear,
// gear_to / gear_from, first / last / before, optional, only_top, arrive_by).
// v96 (11 Nov 2026, worksheet g4 "Tell T about your day"): note rules. Run config notes (bench fixtures) or, on
// published runs with run config tell, the trip's active t_notes rows: back_by, leave_after, busy, skip, must (with a
// time band), max_visit, max_leg, stay, day_off, per trip day. Every plan made under a note carries stats.notes =
// { rules, broken, lost } from noteCheck. With no note in force nothing changes (56 of 56 bench nights identical).
// v95 (9 Nov 2026, version BF): run config svis = builds at lead + 327680, every model's hidden-peak odds
// also read the UK model's day-ahead visibility (replay_svis_fit).
// v94 (9 Nov 2026, version BE): run config slay = builds at lead + 163840, every model's hidden-peak odds
// also read ECMWF's low cloud (replay_slayer_fit). BC fed it to the ECMWF member alone.
// v92 (8 Nov 2026, worksheet E4/E7, version BD): run config runs = builds at lead + 81920 keep each member's
// hidden chance per slot, and a visit is valued by its expected best moment with persisting hidden / clear spells.
// v91 (8 Nov 2026): published plans carry params/stats.version = the planner_versions winner.
// v90 (8 Nov 2026, F5 / version BC): run config layers = builds at lead + 40960, ECMWF's hidden-peak odds
// from its low cloud (replay_layer_fit, single ECMWF runs in replay_wx_layers).
// v83 (6 Nov 2026): tool ops stop_detail {stop_id} and weather_detail for Claude.
// v81 (6 Nov 2026, worksheet G1): {run_id, kind, night, tool: context | solve | score | grade}: read-only
// tools for Claude planning a past night with the solver (claude-planner function).
// v80 (6 Nov 2026, Phil: test pace options B-D): run config visit_price (tier points per optional rated
// visit), chance_floor (optional stops only where that share of weather versions is good), end_at 'sunset'.
// v79 (6 Nov 2026, worksheet E1): run config cons = builds at lead + 2560, hidden-peak odds from the
// models' agreement at each hour (replay_cons_bin) instead of each model's own.
// v78 (6 Nov 2026, worksheet E2): run config far_hidden = light-only days count the peaks hidden in the
// place's usual share of the cloudiest sun scenarios (replay_clim_hidden) instead of always visible.
// v77 (6 Nov 2026, worksheet C5): week drafts chain their own steps within a night (run config chain:
// true turns it on; off by default) instead of one step per 20-s tick.
// v76 (6 Nov 2026, worksheet A3): run config nopk = builds at lead + 1280, where a stop with
// solver_stop_settings.needs_peaks false keeps its value when the peaks are hidden; nopk_judge = only
// the truth builds do (to judge plain T on the same truth).
// v75 (6 Nov 2026, worksheet B2): live day steps (morning, camera look, re-plan now) mark visits already
// over as done: true in what they publish; the TEST app shows them as done instead of a chance.
// v74 (6 Nov 2026, worksheet B1): run config polish_max lifts the 9-stop limit on the exact polish search
// (default 9 = unchanged); Y (polish_k 10) had never polished.
// v73 (6 Nov 2026, Phil: "Yes" to relearning the odds from the cameras): run config vfit = every build at
// lead + 640, whose hidden-peak odds and morning look odds are learned from the camera vote (replay_hidden_vote:
// cameras + airport majority, else the old rule) instead of the airport / TetonCam rule (planner version AN).
// v69 (5 Nov 2026, Phil: "a sunrise look THEN a before I leave look", "do whatever is smarter"): run config
// depart = a look 15 min before the plan's first departure (airport + cameras when light), as well as the
// dawn look: leaving before the dawn look it comes first and can change the first stop; leaving later it
// follows the dawn look. Its build is made here at that time (replay_build kind 'depart' / 'departf',
// p_look; the nearest fitted look's odds) and reused by look time. Bench only for now (planner version AK).
// (v68's fixed look 2 h before sunrise, run config predawn, was replaced before it ran.)
// v66 (5 Nov 2026, Phil: "an async planner whenever, even mid day"): Re-plan now. A request
// {run_id, kind, now: true, night, build_id, req_id} (queued by planner_t_now, sent by the tick once
// fresh camera pictures are in and the 'now' build is made) rebuilds today's plan as it stands
// (replay_live_today, saved by every live day step), keeps what is begun or left for by now, and
// re-plans the rest of today on the now build; published as 'T: re-plan now'. Nothing else of the run
// changes (no record, no state), and an error marks only the request.
// v65 (5 Nov 2026, Phil: "Yes do 1"): run config early = a second morning look at the first camera
// pictures after sunrise (replay_early_at, ~45-100 min after it): the majority of the cameras and the
// airport re-conditions the odds (replay_build kind 'early' / 'earlyf', morning fit lk 2) and the rest of
// the day is re-planned from where the morning plan is (the sunrise spot is kept). Live: the dawn
// re-plan is published and saved (stage 'morning'), the camera re-plan comes once the pictures are in
// and is published as 'T: morning re-plan (cameras)'.
// v64 (4 Nov 2026): run config fade = morning builds at lead + 160 (the dawn look's odds fade with the hours
// after it, planner version AH); sun = every build at lead + 320 (hidden-peaks odds split by whether the model
// also forecast sun, so thin high cloud is not read as grey overcast, AI).
// v63 (4 Nov 2026): run config fog = builds at lead + 80, whose hidden-peaks odds before 10:00 local come
// from those hours alone (valley inversion fog on clear mornings; planner version AG).
// v62 (4 Nov 2026): run config midday = a second re-plan at local noon (planner version AF): the report on
// the peaks in the hour before noon re-conditions the odds from 13:00 (replay_build kind 'midday' /
// 'middayf'), and the afternoon is re-planned from where the morning plan is. Bench only (not live).
// v61 (3 Nov 2026): bench tests miss_seed (one S/GOD visit a week missed: not shot, not seen, so it must be
// fitted in again) and slow_drive (stats.slow: the route replayed with every drive x that factor, scored).
// v60 (3 Nov 2026): run config shrink / clim_hidden / shrink_morning = careful score: forecast values
// blended toward light x the usual clear-peaks share (see the block after the score loads).
// v59 (3 Nov 2026): run config week_exact = Z, the rest of the week solved exactly per weather version
// in the Monte Carlo (in place of the quick stand-in), from the stand-in's answer, never worse.
// v58 (3 Nov 2026): run config brute = B1 brute-force day (every free place, every start slot, all weather
// versions; exact for the day score), in place of polish on the night plan and morning re-plan.
// v57 (3 Nov 2026): run config dawn_before_min = free stops start no earlier than civil dawn less
// that many minutes (Phil: 25), replacing the 05:00 day start and the 03:45 sunrise exception.
// v56 (3 Nov 2026, T2, on top of v55 learn): run config wx = rain, gusts and the waterfall rained-yesterday bonus in
// the builds (lead + 20); every visit carries chance (calibrated odds of a good shot, from
// solver_t_calib), n_fc / n_good (forecasts good of all), why (one plain line), and on published
// plans light (front/side/back/soft/no sun) and move_why (T's plan, when it moved a stop off Phil's
// time or day); stats exp_big / exp_big_mine (expected good shots, S and GOD, T vs Phil's day, a
// place counted once) and exp_all / exp_all_mine, n_fc; bench nights carry exp_all / exp_big.
// POST {day_id, config?: {name?, tier_w?, lambda?, drive_penalty?, long_leg_min?, long_leg_penalty?, beam?}}
//   or {run_id, kind}: one plan's next night of a whole-trip run (replay_runs), see below.
// Replays one past day (replay_days): plans the trip day `trip_date` on the
// weather of `replay_date` with the same day search as solver-plan (copied
// from solver-plan v16; keep the two in step), then scores every plan against
// what happened (the day's truth build, satellite sunshine):
//   forecast  = planner on the day-ahead forecast build (models as members)
//   light     = planner on light only (51 made-up sun scenarios, no forecast)
//   my_day    = the trip day's own stops at their time_labels
//   hindsight = planner on the truth itself: the best day possible
// realized = tier-weighted value against the truth, same subject and shot
// rules as the planner. Writes replay_results; never touches stops or solver_*.
//
// Whole-trip runs (Phil, 25 Oct 2026): the trip's days in order on past days
// start_date, start_date + 1, ... Each night the planner plans the next 3
// days (forecasts made 1, 2 and 3 days ahead), the first of them is done and
// scored against what happened, and what it got counts as already shot
// ("got", shot_value) from then on, as on the real trip. Plans per night:
//   fc3 = forecast, 3 days ahead     fc1 = forecast, tomorrow only
//   lt3 = light only, 3 days ahead   hs3 = the truth, 3 days ahead (ceiling)
//   my  = the trip day's own stops at their time_labels
//   blk = improve my week, day blocks: the trip's remaining days with Phil's
//         stops on them, whole days swapped between dates and each day put in
//         order (solver-plan v20 improve 'blocks'); forecast 1-3 days ahead,
//         light only beyond; tomorrow is done, the rest carry to the next night
//   imp = improve my week, free: also single stops (or keep-together groups)
//         moved between days (solver-plan improve 'free')
//   mc1 = fm1 plus a Monte Carlo choice between candidate plans for
//         tomorrow, each scored with the rest of the week played out in 51
//         weather versions (see coverPlan); loads the whole week like blk/imp
//   mr1 = fm1 plus the morning-of replan (27 Oct 2026): 30 min before sunrise
//         the planner sees whether the peaks are hidden and re-plans the rest
//         of the day on the morning build (replay_build kind 'morning')
//   mrmc = mc1 plus the same morning replan of the plan Monte Carlo chose
//   fm1 = the old planner (tomorrow only) that also plans every rated place at
//         least once (Phil, 26 Oct 2026: "each stop is technically a must
//         do"): a long place goes on the day of the next 3 whose forecast
//         suits it best, or tomorrow when its last possible day is tomorrow or
//         the days left would not fit everything still to do; once-only stops
//         (solver_stop_settings.once: ski/snowshoe outings) are not repeated.
// fc_days (27 Oct 2026): forecast days ahead for fm1 / blk / imp, 1-7 (default 3).
// Run config (26 Oct 2026, the four-way test): fixed_days, anchors_on, gear as
// in solver-plan; budget_ms for the week search. Every plan obeys done by dark
// and keep together (solver-plan v20); 'my' is Phil's schedule as written.
// Each visit stores truth (V at that time against what happened).
// One request per plan and night (the edge CPU limit is 2 s); each plan's
// night and what it has shot live in replay_run_state. replay_run_tick moves
// the run to the next night once all five are done.

let TIER_W: Record<string, number> = { GOD: 10, S: 5, A: 2, B: 1, C: 1, D: 0.5, F: 0 };
let LAMBDA = 0.5;
const TAIL = 11;             // worst 11 of 51 members
const SLOT = 15;             // minutes
const MAX_WAIT_SLOTS = 16;   // 4 h
let DRIVE_PENALTY = 0.002; // tier points per driving minute: tie-break only
// Drives under an hour are fine for anything (Phil, 21 Oct 2026); minutes
// beyond 60 on one leg cost 1 tier point per hour (made up, adjustable).
let LONG_LEG_MIN = 60;
let LONG_LEG_PENALTY = 1 / 60;
const over = (leg: number) => Math.max(0, leg - LONG_LEG_MIN);
const SAME_SUBJECT_M = 300;
// ...and only from about the same place: the Grand Teton from Mormon Row and
// from Oxbow Bend are different photos (Phil, 21 Oct 2026).
const SAME_STAND_M = 1500;
const DAY_POOL = 60;         // routes per day carried into the multi-day combine
const MULTI_BEAM = 150;
const GOOD = 150;            // V >= 0.6 counts as a good shot (p_good)
// Week plans: a stop that no longer fits its day costs half its tier weight.
const COVER_PENALTY = 0.5;
// fm1: required stops rank first in the day search (ranking only, not value).
const MUST_BONUS = 1000;
const NOTE_BONUS = 3000;      // Tell T: a place a note wants outranks the every-place bonus
// mc1: a ski outing the played-out week never fits costs 5 x its tier weight.
const MISS_PENALTY = 5;
// Day window, local time: leave the hotel no earlier, be back no later
// (made up from Phil's own days, 05:45-22:30). Booked stops override it.
// Body: earliest / latest as "HH:MM".
const EARLIEST = '05:00';
const LATEST = '23:30';
// Sunrise (Phil, 21 Oct 2026): a GOD or S stop may start from 03:45 on a
// forecast day when at least half the members give a good shot there. Not on
// light-only days: no forecast to say it's worth the alarm.
const SUNRISE_EARLIEST = '03:45';
const SUNRISE_MIN_P = 0.5;
// Multi-day: at least 6 h from back at the hotel to leaving again.
const REST_HOURS = 6;
// Morning-of replan (mr1 / mrmc): the planner looks at the peaks this long before sunrise and re-plans the rest of the day.
const LOOK_BEFORE_SUNRISE_MIN = 30;
const DEPART_LOOK_MIN = 15;
// Light-only scenarios: sun visibility (k/50)^2, k = 0..50. Same expansion
// as SQL solver_light_scores; solver_light_terms gives dir/soft per slot.
const SCENARIOS = Array.from({ length: 51 }, (_, k) => (k / 50) ** 2);
// Light-only scores per trip day, kept in the isolate for 10 min (28 Oct 2026: the
// Faroes week plans re-read and re-expanded 12 light days every night and ran out
// of CPU). Read-only once built; same values as before.
const LIGHT_CACHE = new Map<string, { at: number; rows: any[] }>();
// Score builds read in the isolate, kept 10 min (30 Oct 2026: every step of a night
// re-read the same builds). A build never changes once made; rows are read only.
const SCORE_CACHE = new Map<string, { at: number; rows: any[] }>();

type PlanNode = { id: string; name: string; w: number; ws: number; dur: number; group: number; free: boolean; together: string | null; once: boolean };
type Visit = { n: number; arrive: number; start: number; end: number; drive: number; anchor: boolean; len?: number };
type State = {
  t: number; loc: number; next: number; visited: Uint8Array; m0: number; m1: number; groupBest: Map<number, Uint8Array>;
  total: Float32Array; route: Visit[]; drive: number; over: number; j: number; mean: number; cvar: number; mc: number;
  nopt?: number;  // optional rated visits so far (run config visit_price, v80)
  nm?: number;    // places wanted by a note (Tell T) visited so far
};
// Tell T (worksheet g4, Phil 10 Nov 2026): a note Phil types on a day becomes rules the planner follows.
// One stored rule (run config notes for the bench, table t_notes for live runs with run config tell):
// back_by {time} | leave_after {time} | busy {from, to, at?, label?} | skip {stops} | must {stops, from?, to?}
// | max_visit {minutes} | max_leg {minutes} | stay {stops, minutes} | day_off (no free stop that day, bookings stay)
// | max_stops {count} (at most that many stops that day; wanted places count first, bookings do not count)
// | slow_roads {factor} (every drive that day x factor) | no_gear (no rental-gear stops that day)
// | gear_to / gear_from {time, dates: [day]} (the gear return / pickup moves: the shop stop and the gear window)
// | first / last {stops} (the day starts / ends at that place; it is wanted) | before {stops, then} (stops come before then)
// | optional {stops} (never forced; planned only on a good chance) | only_top {tier} (only places of that tier or better)
// | arrive_by {stops, time} (a visit there starts no later than that); scope = dates [trip dates], else
// from_date..to_date (to_date null = the rest of the trip). Times are HH:MM in the trip's time zone.
type NoteRule = { type: string; dates?: string[]; from_date?: string | null; to_date?: string | null; time?: string; from?: string; to?: string;
  at?: string | null; label?: string; stops?: string[]; then?: string[]; minutes?: number; count?: number; factor?: number; tier?: string; priority?: boolean };
// A day's rules on the plan's nodes: skip / must by subject group (a place = every stop of it).
type DayNotes = { n: number; backBy: number | null; leaveAfter: number | null; busy: { from: number; to: number; id: string; label: string }[];
  skipG: Set<number>; must: { g: number; name: string; lo: number | null; hi: number | null }[]; mustG: Set<number>; keepG: Set<number>;
  maxVisit: number | null; maxLeg: number | null; stay: Map<number, number>; off: boolean; maxStops: number | null;
  slow: number | null; noGear: boolean; first: number | null; last: number | null; before: [number, number][]; optG: Set<number>;
  minW: number | null; byG: Map<number, number> };
type DayPlan = {
  date: string; tripDate: string | null; light: boolean; start: number; end: number; dayStart: number; nSlots: number;
  routes: State[]; anchors: number; ms: number; winLo: number; winHi: number; extends?: number; capped?: boolean;
  brute?: { tried: number; capped: boolean; from_inc: boolean };
  W: (n: number, slot: number) => Uint8Array | null;
  peak: (n: number, slot: number) => number;
  pk?: (n: number, slot: number) => number | null;  // chance the peaks are out at that slot (builds that keep h)
};

function metric(total: Float32Array) {
  const n = total.length;
  let sum = 0;
  for (let i = 0; i < n; i++) sum += total[i];
  const sorted = Float32Array.from(total).sort();
  const tail = Math.max(1, Math.min(n, Math.round(n * TAIL / 51)));
  let low = 0;
  for (let i = 0; i < tail; i++) low += sorted[i];
  const mean = sum / n, cvar = low / tail;
  return { mean, cvar, j: mean + LAMBDA * cvar };
}

function metersApart(a: { lat: number; lng: number }, b: { lat: number; lng: number }) {
  const dLat = (b.lat - a.lat) * Math.PI / 180, dLng = (b.lng - a.lng) * Math.PI / 180;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * Math.PI / 180) * Math.cos(b.lat * Math.PI / 180) * Math.sin(dLng / 2) ** 2;
  return 12742000 * Math.asin(Math.sqrt(h));
}

// Sun height in degrees (NOAA low-precision formulas, about a minute off).
function sunAlt(lat: number, lng: number, ms: number) {
  const rad = Math.PI / 180, d = ms / 86400000 - 10957.5;
  const g = (357.529 + 0.98560028 * d) * rad, q = 280.459 + 0.98564736 * d;
  const L = (q + 1.915 * Math.sin(g) + 0.020 * Math.sin(2 * g)) * rad, e = (23.439 - 0.00000036 * d) * rad;
  const ra = Math.atan2(Math.cos(e) * Math.sin(L), Math.cos(L)), dec = Math.asin(Math.sin(e) * Math.sin(L));
  const ha = ((18.697374558 + 24.06570982441908 * d) * 15 + lng) * rad - ra;
  return Math.asin(Math.sin(lat * rad) * Math.sin(dec) + Math.cos(lat * rad) * Math.cos(dec) * Math.cos(ha)) / rad;
}
// Civil dusk after local noon on a date (UTC ms): when it is too dark to be out shooting.
function civilDusk(date: string, lat: number, lng: number, tz: string) {
  let t = zonedToUtc(date, 12 * 60, tz);
  for (let i = 0; i < 144 && sunAlt(lat, lng, t) >= -6; i++) t += 5 * 60000;
  return t;
}

// Sunrise on a date (UTC ms, to the minute): the first minute from 03:00 local with the sun up.
function sunrise(date: string, lat: number, lng: number, tz: string) {
  let t = zonedToUtc(date, 3 * 60, tz);
  for (let i = 0; i < 540 && sunAlt(lat, lng, t) <= -0.833; i++) t += 60000;
  return t;
}

// Sunset after local noon on a date (UTC ms): run config end_at 'sunset' (v80, pace test D).
function sunsetAfterNoon(date: string, lat: number, lng: number, tz: string) {
  let t = zonedToUtc(date, 12 * 60, tz);
  for (let i = 0; i < 720 && sunAlt(lat, lng, t) > -0.833; i++) t += 60000;
  return t;
}

// Civil dawn before local noon on a date (UTC ms).
function civilDawn(date: string, lat: number, lng: number, tz: string) {
  let t = zonedToUtc(date, 12 * 60, tz);
  for (let i = 0; i < 144 && sunAlt(lat, lng, t) >= -6; i++) t -= 5 * 60000;
  return t;
}

async function all<T>(q: (from: number, to: number) => PromiseLike<{ data: T[] | null; error: any }>): Promise<T[]> {
  const out: T[] = [];
  for (let from = 0; ; from += 1000) {
    const { data, error } = await q(from, from + 999);
    if (error) throw error;
    out.push(...(data ?? []));
    if (!data || data.length < 1000) return out;
  }
}

// Wall-clock minutes in a zone on a local date -> UTC ms.
function zonedToUtc(date: string, minutes: number, tz: string) {
  const [y, m, d] = date.split('-').map(Number);
  const guess = Date.UTC(y, m - 1, d) + minutes * 60000;
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', {
    timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
  }).formatToParts(new Date(guess)).map(x => [x.type, x.value]));
  const asLocal = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour, +p.minute);
  return guess - (asLocal - guess);
}

// "5:50 AM", "~5:50 PM", or 24-hour "05:50" / "17:50" -> minutes (350).
// The stop a day ends at (30 Nov 2026). The list order can be wrong after an Accept or a hand edit: Teton Live's
// flight day had a stop listed after "JAC — Depart", so the flight was no longer "the last stop" and T planned on to
// 5:15 PM, past the 3:05 PM airport stop. A time-locked departure with no stop later by the clock is the day's last
// stop wherever it sits in the list; every other day keeps its last stop by position (no change there).
function dayLast<T extends { name: string; time_label: string | null; time_locked?: boolean | null }>(own: T[]): T | undefined {
  if (!own.length) return undefined;
  const last = own[own.length - 1];
  if (last.time_locked) return last;
  const deps = own.filter(s => s.time_locked && /depart/i.test(s.name) && labelMinutes(s.time_label) != null);
  if (!deps.length) return last;
  const dep = deps.reduce((a, b) => (labelMinutes(b.time_label)! > labelMinutes(a.time_label)! ? b : a));
  const later = own.some(s => s !== dep && labelMinutes(s.time_label) != null && labelMinutes(s.time_label)! > labelMinutes(dep.time_label)!);
  return later ? last : dep;
}
function labelMinutes(label: string | null): number | null {
  const m = /^~?\s*(\d{1,2}):(\d{2})\s*(AM|PM)?$/i.exec((label ?? '').trim());
  if (!m || +m[2] > 59) return null;
  if (!m[3]) return +m[1] <= 23 ? +m[1] * 60 + +m[2] : null;
  let h = +m[1] % 12; if (m[3].toUpperCase() === 'PM') h += 12;
  return h * 60 + +m[2];
}

const hhmm = (s: string) => { const [h, m] = s.split(':').map(Number); return h * 60 + (m || 0); };
const addDays = (d: string, n: number) => new Date(Date.parse(`${d}T00:00:00Z`) + n * 86400000).toISOString().slice(0, 10);
const dayBefore = (d: string) => new Date(Date.parse(`${d}T00:00:00Z`) - 86400000).toISOString().slice(0, 10);
const r2 = (x: number) => Math.round(x * 100) / 100;
const DEFAULTS = { TIER_W: { ...TIER_W }, LAMBDA, DRIVE_PENALTY, LONG_LEG_MIN, LONG_LEG_PENALTY };
// Where a draft calls itself (run configs chain / chain_nights). SOLVER_REPLAY_URL (unset on the edge) points a local
// test copy at itself.
// Lab (28 Nov 2026, re-plan speed test): a lab run chains to this lab function, never to the live solver-replay.
const SELF_URL = () => Deno.env.get('SOLVER_REPLAY_URL') ?? `${Deno.env.get('SUPABASE_URL')}/functions/v1/solver-replay-lab`;

Deno.serve(async (req) => {
  const json = (b: any, status = 200) =>
    new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });
  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  let dayId: number | null = null, runId: number | null = null, kindOf: string | null = null;
  let missingBack: () => Promise<void> = async () => {};
  // Timing (28 Oct 2026, Faroes nights ran out of CPU): stats.t = ms to data loaded / to done.
  const tReq = performance.now();
  let tLoaded = 0, tWait = 0, tLight = 0;
  let nowReqId: number | null = null, nowOut: any = null, dryReq = false;
  try {
    const body = await req.json().catch(() => ({}));
    dayId = body.day_id ?? null;
    runId = body.run_id ?? null;
    kindOf = body.kind ?? null;
    nowReqId = body.now && !body.dry ? Number(body.req_id) : null;
    dryReq = !!body.now && !!body.dry;  // a dry Re-plan now (tests) writes nothing, on success or on error
    // What to plan: one replay day, or the next nights of a whole-trip run.
    let run: any = null, tripId: string;
    const week = kindOf === 'blk' || kindOf === 'imp' || kindOf === 'mc1' || kindOf === 'mrmc';
    // Forecast days ahead the week plans see (run config fc_days, 1-7; Previous Runs keeps 7).
    let fcDays = 3;
    let horizon: { i: number; date: string; trip_date: string; dayId: number; lead: number }[];
    if (runId != null) {
      run = (await db.from('replay_runs').select('*').eq('id', runId).single()).data;
      if (!run) return json({ ok: false, error: 'replay run not found' }, 404);
      tripId = run.trip_id;
      // A chained lab bench night that reaches days the tick has not built yet goes straight back to the tick
      // (idle: the tick builds them and sends it again) instead of waiting 2 min for the stuck-step reset.
      missingBack = async () => {
        if (run.config?.lane === 'lab' && !run.config?.live && run.config?.chain_nights === true && kindOf)
          await db.from('replay_run_state').update({ status: 'idle', note: null, updated_at: new Date().toISOString() })
            .eq('run_id', runId).eq('kind', kindOf).eq('status', 'planning');
      };
      // rescore (live runs): body.night is a night already planned whose truth came in.
      const n: number = body.rescore || body.now || body.tool ? Number(body.night) : run.night;
      fcDays = Math.min(Math.max(Number(run.config?.fc_days ?? 3), 1), 7);
      const want = Array.from({ length: Math.min(week ? Infinity : kindOf === 'fm1' || kindOf === 'mr1' ? fcDays : 3, run.nights - n) }, (_, h) => n + h)
        .map(i => ({ i, date: addDays(run.start_date, i), trip_date: run.trip_dates[i], lead: i - n + 1 }));
      const { data: rds } = await db.from('replay_days').select('id, replay_date').eq('trip_id', tripId).in('replay_date', want.map(w => w.date));
      horizon = want.map(w => ({ ...w, dayId: (rds ?? []).find(r => r.replay_date === w.date)?.id }));
      if (horizon.some(h => h.dayId == null && h.lead <= (week || kindOf === 'fm1' || kindOf === 'mr1' ? fcDays : 3))) { await missingBack(); return json({ ok: false, error: 'replay day missing' }, 404); }
    } else {
      const { data: rd, error: rdErr } = await db.from('replay_days').select('id, trip_id, replay_date, trip_date').eq('id', dayId).single();
      if (rdErr || !rd) return json({ ok: false, error: 'replay day not found' }, 404);
      tripId = rd.trip_id;
      horizon = [{ i: 0, date: rd.replay_date, trip_date: rd.trip_date, dayId: rd.id, lead: 1 }];
    }
    const cfg = (run ? run.config : body.config) ?? {};
    const cfgName: string = cfg.name ?? 'base';
    // Test lane (18 Nov 2026, Phil: "build the lane"): a run with config lane 'lab' is planned by the
    // separate function solver-replay-lab and never reaches the app. as_app = plan like the live T run
    // (Phil's ticks, his notes) while the run itself is not a publish run, so no SQL lookup of "the
    // trip's T run" (Re-plan now, notes, camera slots, week drafts) can pick it. publish() writes
    // nothing for a lab run and one-pass never starts a rest-of-trip draft from it. The lab function
    // refuses any run that is not a lab run.
    const lab = cfg.lane === 'lab';
    if (/solver-replay-lab/.test(new URL(req.url).pathname) && run && !lab) return json({ ok: false, error: 'not a lab run' }, 400);
    if (lab) cfg.publish = !!cfg.as_app;
    // trace (run config, 28 Oct 2026): progress marks in app_logs, to see how far a
    // night that runs out of CPU got (ms = wall since the request, wait = DB waits after the load).
    const mark = async (stage: string) => {
      if (!cfg.trace || runId == null) return;
      const t = performance.now();
      await db.from('app_logs').insert({ level: 'trace', message: 'solver-replay', data: { run_id: runId, kind: kindOf, stage,
        ms: Math.round(t - tReq), loaded: Math.round(tLoaded - tReq), wait: Math.round(tWait) } });
      tWait += performance.now() - t;
    };
    // The isolate can serve several requests: start every call from the defaults.
    TIER_W = { ...DEFAULTS.TIER_W, ...(cfg.tier_w ?? {}) };
    LAMBDA = cfg.lambda ?? DEFAULTS.LAMBDA;
    DRIVE_PENALTY = cfg.drive_penalty ?? DEFAULTS.DRIVE_PENALTY;
    LONG_LEG_MIN = cfg.long_leg_min ?? DEFAULTS.LONG_LEG_MIN;
    LONG_LEG_PENALTY = cfg.long_leg_penalty ?? DEFAULTS.LONG_LEG_PENALTY;
    const BEAM = Math.min(Math.max(cfg.beam ?? 150, 10), 400);

    // Latest build per day: the forecast made `lead` days ahead, and the truth.
    // Run config (Faroes forecast tests, 25 Oct 2026): day1_lead 0 plans the
    // next day on the newest run (re-planning as the day goes); calsun reads
    // the build with each model's sun calibrated (stored as lead + 10); learn (v55, Phil 3 Nov
    // 2026) the build whose hidden-peaks odds also learn from the season's last 30 days
    // before the day (lead + 40).
    // wx (run config, T2, v56, 3 Nov 2026): the builds that also weigh rain, wind and the waterfall
    // bonus (replay_build lead + 20, on top of learn's + 40; the truth with ERA5 rain and gusts as
    // lead 20, the morning build as lead 21). Truth and morning builds are matched by lead, so a
    // wx build never stands in for a plain one.
    // Drafts plan from light only (no forecast to carry rain or wind): no wx builds for them.
    const WX = cfg.wx && !cfg.draft ? 20 : 0;
    const FOG = cfg.fog && !cfg.draft ? 80 : 0;
    // vfit (v73, 6 Nov 2026, planner version AN): builds at lead + 640 use the hidden-peak and look odds
    // learned from the camera vote (counts hb + 10 / lk + 10); carried with SUN in every lead below.
    const LTB = cfg.light_tb === 'big' ? 167772160 : cfg.light_tb === 'all' ? 335544320 : 0;  // 10 x 2^24 / 2^25: keeps lead % 10 and the lower switches
    // copyfix (run config, 3 Dec 2026, Phil: "add a way to determine this automatically and to filter those out ... exact"):
    // builds at lead + 2^26 x 10 leave out a source that copies a higher-ranked one hour by hour (replay_model_copies).
    const CPF = cfg.copyfix ? 671088640 : 0;
    // look_margin (run config, 3 Dec 2026, Phil: test on Teton Live): the camera look counts only when two-thirds of the
    // cameras and the airport agree (replay_build, lead + 83886080 = the top bit of the ideal_set range).
    const LMG = cfg.look_margin ? 83886080 : 0;
    // ofl_cap (run config, 13 Dec 2026, backlog #30, lab only): a member whose own cloud is in the overcast bin (>= 95%) has its
    // peaks-out chance capped at ofl_cap (replay_build, lead + 20480 + the cap in hundredths x 2621440, the ideal_set field:
    // never with ideal). The dawn / camera look's odds are left alone. Mirrors replay_ofl_lead(config) in replay_run_tick.
    if (cfg.ofl_cap != null && cfg.ideal) throw new Error('ofl_cap and ideal cannot share a lead');
    const OFL = cfg.ofl_cap != null && !cfg.draft ? 20480 + Math.min(31, Math.max(0, Math.round(Number(cfg.ofl_cap) * 100))) * 2621440 : 0;
    // ideal_full (run config, 15 Dec 2026, Yosemite test, lab only): on top of light_tb 'all', + 167772160 makes the ltb field 3 in
    // replay_build: a shot with a saved ideal sun keeps its full light term on clear moments (value ~ the ideal light, floor 0.3
    // with ideal_strong); other shots keep the tie-break. Needs ideal and light_tb 'all'. Mirrors replay_ofl_lead(config).
    if (cfg.ideal_full && !cfg.draft && (!cfg.ideal || cfg.light_tb !== 'all')) throw new Error('ideal_full needs ideal and light_tb all');
    const IFL = cfg.ideal_full && cfg.ideal && cfg.light_tb === 'all' && !cfg.draft ? 167772160 : 0;
    // streak_look (lab only, 17 Dec 2026, backlog #49): the camera look gets a third state, peaks out with a band of cloud
    // across the slopes below the summits (replay_build m8 2, odds from replay_band_lift). Builds at lead + 491520 = the
    // retired slay and svis bits together (no free lead bit left). Mirrors replay_ofl_lead(config) in replay_run_tick.
    // Drafts read light only / live builds: no term for them, as OFL.
    if (cfg.streak_look && (cfg.slay || cfg.svis)) throw new Error('streak_look cannot share a lead with slay or svis');
    const STK = cfg.streak_look && !cfg.draft ? 491520 : 0;
    const FADE = cfg.fade && !cfg.draft ? 160 : 0, SUN = (cfg.sun && !cfg.draft ? 320 : 0) + (cfg.vfit && !cfg.draft ? 640 : 0) + (cfg.nopk && !cfg.draft ? 1280 : 0) + (cfg.cons && !cfg.draft ? 2560 : 0) + (cfg.sbfix && !cfg.draft ? 5120 : 0) + (cfg.blue && !cfg.draft ? 10240 : 0) + (cfg.layers && !cfg.draft ? 40960 : 0) + (cfg.runs && !cfg.draft ? 81920 : 0) + (cfg.slay && !cfg.draft ? 163840 : 0) + (cfg.svis && !cfg.draft ? 327680 : 0) + (cfg.ideal && !cfg.draft ? 655360 : 0) + (cfg.ideal_strong && !cfg.draft ? 1310720 : 0)
      // ideal_set (18 Nov 2026, test lane): a test set of ideal sun positions (ideal_test_sets) instead of the saved ones.
      + (cfg.ideal && !cfg.draft ? Math.max(0, Math.trunc(Number(cfg.ideal_set ?? 0))) * 2621440 : 0)
      // light_tb (run config, 30 Nov 2026, Phil: "I'd rather worse lighting and clear peaks on a god than better light on a B"):
      // builds at lead + 2^28 ('big': GOD / S stops) or + 2^29 ('all': every rated stop) count a clear-peaks moment as
      // nearly full whatever the light (0.9 + 0.1 x the light term), so light only breaks ties.
      + LTB + CPF + LMG + OFL + IFL + STK;
    // The same switches as a live (non-draft) build carries: what a draft reads on its forecast days (fc_live).
    const SUN_LIVE = (cfg.sun ? 320 : 0) + (cfg.vfit ? 640 : 0) + (cfg.nopk ? 1280 : 0) + (cfg.cons ? 2560 : 0) + (cfg.sbfix ? 5120 : 0) + (cfg.blue ? 10240 : 0) + (cfg.layers ? 40960 : 0) + (cfg.runs ? 81920 : 0) + (cfg.slay ? 163840 : 0) + (cfg.svis ? 327680 : 0) + LTB + CPF + LMG;
    const leadOf = (l: number) => (l === 1 && cfg.day1_lead != null ? Number(cfg.day1_lead) : l) + (cfg.calsun ? 10 : 0) + (cfg.learn ? 40 : 0) + WX + FOG + SUN;
    const { data: blds0 } = await db.from('replay_builds').select('id, replay_day_id, kind, lead, members, look_at, created_at')
      .in('replay_day_id', horizon.map(h => h.dayId).filter(x => x != null)).order('created_at', { ascending: false });
    // lab_asof (lab runs only, 6 Dec 2026, photo_first test): only builds made up to that time are read, so a past live
    // evening's decision can be replayed later on the builds it had (a live run reads the newest build of a day and lead).
    const blds = cfg.lane === 'lab' && cfg.lab_asof ? (blds0 ?? []).filter(b => Date.parse(b.created_at) <= Date.parse(String(cfg.lab_asof))) : blds0;
    let fcB = horizon.map(h => (blds ?? []).find(b => b.replay_day_id === h.dayId && b.kind === 'forecast' && b.lead === leadOf(h.lead)));
    // truth_vote (run config, v71, Phil 6 Nov 2026): days judged by the camera vote (truth build lead + 5).
    // wx_judge false (run config, 30 Nov 2026): plan with the rain / wind penalty but judge on the truth without it, so a
    // run with wx can be compared with one without (the wx truth build marks rain and gusts down; the plain one does not).
    const trLead = (cfg.wx_judge === false ? 0 : WX) + (cfg.truth_vote ? 5 : 0) + (cfg.nopk || cfg.nopk_judge ? 1280 : 0) + (cfg.blue || cfg.blue_judge ? 10240 : 0);
    const trB = horizon.map(h => (blds ?? []).find(b => b.replay_day_id === h.dayId && b.kind === 'truth' && b.lead === trLead));

    // oracle (lab bench only, 30 Nov 2026, Phil: "see the true performance on T given a previous week's data"): T with a
    // perfect forecast. Every forecast day the plan reads is that day's truth build (one weather version: what
    // happened), so T's own rules and search run on the real weather: the yardstick for what a week allowed. Use kind
    // mc1 (no morning look: nothing to correct). A day whose truth build is not made yet keeps its forecast (counted).
    let oracleMiss: number | null = null;
    if (cfg.oracle === true && cfg.lane === 'lab' && !cfg.live && !cfg.draft && runId != null && !body.rescore && !body.now) {
      oracleMiss = 0;
      fcB = fcB.map((b, i) => { const t = trB[i]; if (!t && b) oracleMiss!++; return t ?? b; });
    }

    // A run's plan loads only what it plans on (and the truth of the day it does).
    const k0 = runId != null ? kindOf : null;
    // draft (run config, Phil 31 Oct 2026: T plans every trip day in the TEST app): the whole
    // remaining trip planned night after night from light only (no forecast reaches it yet), no
    // morning step, the day's expected value counted as shot; published as the week draft.
    const draft = !!cfg.draft;
    // fc_live (28 Nov 2026, Phil: "When I do a replan it should always pull the latest weather"): a draft (the
    // rest-of-trip plan after a Re-plan, and the nightly week draft) plans each day the forecast reaches (up to
    // fc_live_days after the draft's own today, default 3) on a forecast build, as the evening plan does, and light
    // only beyond. Live: the newest forecast build of that date with the live switches made before the re-plan
    // (rest_of.at, else now); bench: the build made that many days ahead. Off = every draft day on light only.
    let nLive = 0;
    if (draft && cfg.fc_live === true && run) {
      const FL = (cfg.calsun ? 10 : 0) + (cfg.learn ? 40 : 0) + (cfg.wx ? 20 : 0) + (cfg.fog ? 80 : 0) + SUN_LIVE;
      const today: string = cfg.rest_of?.date ?? addDays(run.start_date, -1);
      const atMs = Date.parse(cfg.rest_of?.at ?? new Date().toISOString());
      const maxK = Math.min(Math.max(Number(cfg.fc_live_days ?? 3), 1), 7);
      fcB = [...fcB];
      for (let i = 0; i < horizon.length; i++) {
        const h = horizon[i], k = Math.round((Date.parse(h.date) - Date.parse(today)) / 86400000);
        if (k < 1 || k > maxK || h.dayId == null) break;
        const b = cfg.live
          ? (blds ?? []).find(x => x.replay_day_id === h.dayId && x.kind === 'forecast' && x.lead - (x.lead % 10) === FL
              && x.lead % 10 >= 1 && x.lead % 10 <= 7 && Date.parse(x.created_at) <= atMs)
          : (blds ?? []).find(x => x.replay_day_id === h.dayId && x.kind === 'forecast' && x.lead === k + FL);
        if (!b) break;
        fcB[i] = b; nLive++;
      }
    }
    // A draft day 0 on its forecast plans like a night plan (the early sunrise start, chances shown as counts).
    const draftLight = draft && nLive === 0;
    // A rescore (live) needs only the day's truth: the forecast builds may be gone by then.
    // A rescore (live) needs only the day's truth: the forecast builds may be gone by then.
    const nFc = body.rescore ? 0 : body.now ? 1 : draft ? nLive : k0 == null ? horizon.length : k0 === 'fc3' || k0 === 'fm1' || k0 === 'mr1' ? horizon.length : k0 === 'fc1' ? 1 : week ? Math.min(fcDays, horizon.length) : 0;
    const needLt = (h: number) => !body.rescore && (k0 == null || k0 === 'lt3' || (week && h >= nFc));
    const nTr = k0 == null || k0 === 'hs3' ? horizon.length : 1;
    // live (run config, 29 Oct 2026): real upcoming dates planned as the trip's days, so the
    // day's truth comes later (the night is scored by a rescore request once it is in).
    const live = !!cfg.live;
    if (fcB.slice(0, nFc).some(b => !b) || trB.slice(0, nTr).some(b => !b) && !live) { await missingBack(); return json({ ok: false, error: 'replay builds missing' }, 404); }
    // mr1 / mrmc: tomorrow's forecast with the look at the peaks before sunrise (replay_build kind 'morning').
    // morning_fresh (run config, 28 Oct 2026, board b06): the morning build also swaps
    // ECMWF's night-before forecast for its overnight (00 UTC) run, ready before the look.
    const morning = (k0 === 'mr1' || k0 === 'mrmc') && !draft;
    const mKind = cfg.morning_fresh ? 'morningf' : 'morning';
    const mB = morning ? (blds ?? []).find(b => b.replay_day_id === horizon[0].dayId && b.kind === mKind && b.lead === 1 + WX + FOG + FADE + SUN) : undefined;
    if (morning && !mB && !live) { await missingBack(); return json({ ok: false, error: 'morning build missing' }, 404); }
    // midday (v62): the noon look's build, same models as the morning one.
    const middayOn = morning && !!cfg.midday && !live && !cfg.early;
    const dKind = cfg.morning_fresh ? 'middayf' : 'midday';
    const dB = middayOn ? (blds ?? []).find(b => b.replay_day_id === horizon[0].dayId && b.kind === dKind && b.lead === 1 + WX + FOG + FADE + SUN) : undefined;
    if (middayOn && !dB) return json({ ok: false, error: 'midday build missing' }, 404);
    // early (v65): the camera look's build, same models and lead as the morning one. Live, it is built
    // only once the pictures are in, so the dawn request runs without it.
    const earlyOn = morning && !!cfg.early;
    const eKind = cfg.morning_fresh ? 'earlyf' : 'early';
    const eB = earlyOn ? (blds ?? []).find(b => b.replay_day_id === horizon[0].dayId && b.kind === eKind && b.lead === 1 + WX + FOG + FADE + SUN) : undefined;
    if (earlyOn && !eB && !live) return json({ ok: false, error: 'early build missing' }, 404);
    // depart (v69): the look before you leave, same models and lead as the morning one; built when needed.
    const departOn = morning && !!cfg.depart && !live;
    // hourly (v89, Phil 7 Nov 2026: "async mid day planning will help"): bench only. From hourly_from to
    // hourly_to (local hours), each hour the camera vote (replay_hidden_vote, the hour just ended) is read;
    // when it flips (peaks came out / clouded over) the rest of the day is re-planned on a look build made
    // for that time (as the look before you leave), at most hourly_max times a day.
    const hourlyOn = morning && !!cfg.hourly && !live;
    const depKind = cfg.morning_fresh ? 'departf' : 'depart';

    const { data: trip } = await db.from('trips').select('timezone').eq('id', tripId).single();
    const tz: string = trip?.timezone ?? 'UTC';
    // One row per stop (replay_scores_c): slot i = t0 + offs[i] x 15 min, v[i] = members.
    // Kept compact (27 Oct 2026, the bench ran out of memory with several plans
    // in one worker): slot time as ms, values (0-250) as bytes; the plans are unchanged.
    // to51: a week plan's forecast days, each model standing for an equal share of 51 versions
    // (done here, once per cached build, instead of on the rows after loading).
    const scoresOf = (buildId: string, to51 = false) => {
      const key = `${buildId}|${to51 ? 51 : 0}`, hit = SCORE_CACHE.get(key);
      if (hit && Date.now() - hit.at < 600000) return Promise.resolve(hit.rows);
      return all<any>((a, b) => db.from('replay_scores_c').select('stop_id, t0, offs, v, h')
        .eq('build_id', buildId).order('stop_id').range(a, b))
        .then(rows => {
          const out = rows.flatMap(r => {
            const t0 = Date.parse(r.t0);
            return (r.offs as number[]).map((o, i) => {
              const src = r.v[i] as number[], m = src.length;
              const v = to51 && m !== 51 ? Uint8Array.from({ length: 51 }, (_, k) => src[Math.floor(k * m / 51)]) : Uint8Array.from(src);
              // E4 (v92): each member's hidden-peak chance per slot (x 250), builds with the runs switch only.
              const hs = r.h?.[i] as number[] | undefined;
              const h = hs ? (to51 && m !== 51 ? Uint8Array.from({ length: 51 }, (_, k) => hs[Math.floor(k * m / 51)]) : Uint8Array.from(hs)) : null;
              return { stop_id: r.stop_id, ms: t0 + o * SLOT * 60000, v, h };
            });
          });
          if (out.length) {
            if (SCORE_CACHE.size >= 24) SCORE_CACHE.clear();
            SCORE_CACHE.set(key, { at: Date.now(), rows: out });
          }
          return out;
        });
    };
    // far_hidden (run config, v78, worksheet E2, 6 Nov 2026): on light-only days (past the forecast) the
    // cloudiest share of the 51 sun scenarios has the peaks hidden, that share being the place's usual
    // hidden share for the time of year (replay_clim_hidden; the camera-vote counts with vfit). Before, a
    // light-only day assumed the peaks were out (a 6:30 AM barn showed 100% on a draft).
    const lightOf = async (date: string) => {
      const h = cfg.far_hidden && !cfg.light_plain
        ? Number((await db.rpc('replay_clim_hidden', { p_trip: tripId, p_date: date, p_vote: !!cfg.vfit })).data ?? 0) : 0;
      const nh = Math.round(h * 51);
      const key = `${tripId}|${date}|${nh}|${cfg.blue ? 'b' : ''}`, hit = LIGHT_CACHE.get(key);
      if (hit && Date.now() - hit.at < 600000) return hit.rows;
      return all<any>((a, b) => db.rpc('solver_light_terms', { p_trip_id: tripId, p_dates: [date] }).order('slot_at').order('stop_id').range(a, b))
        .then(rows => {
          const t = performance.now();
          const out = rows.map(r => {
            const v = new Uint8Array(51);
            for (let k = 0; k < 51; k++) {
              const s = SCENARIOS[k], hid = k < nh;
              const f = r.fog_wanted ? (hid ? 1 : 0.6) : (hid ? 0.1 : 1);
              // blue (v84): a clear blue hour counts as a good shot (0.6, 0.75 with soft light wanted; was 0.3 / 0.4).
              const bdir = r.blue && cfg.blue ? (r.dir >= 0.35 ? 0.75 : 0.6) : r.dir;
              v[k] = Math.round(250 * Math.max(0, Math.min(1, (r.blue ? bdir : s * r.dir + (1 - s) * r.soft) * f)));
            }
            return { stop_id: r.stop_id, ms: Date.parse(r.slot_at), v };
          });
          tLight += performance.now() - t;
          if (LIGHT_CACHE.size >= 60) LIGHT_CACHE.clear();
          LIGHT_CACHE.set(key, { at: Date.now(), rows: out });
          return out;
        });
    };

    const [inputs, fcSc, trSc, ltSc, stopsAll, accs, tripDays] = await Promise.all([
      all<any>((a, b) => db.from('solver_stop_inputs')
        .select('stop_id, name, tier, star_vantage_id, duration_minutes, time_locked, day_id, shot_status, shot_value')
        .eq('trip_id', tripId).range(a, b)),
      Promise.all(fcB.slice(0, nFc).map(b => scoresOf(b!.id, week))),Promise.all(trB.slice(0, nTr).map(b => b ? scoresOf(b.id) : Promise.resolve([] as any[]))),
      Promise.all(horizon.map((h, i) => needLt(i) ? lightOf(h.date) : Promise.resolve([] as any[]))),
      all<any>((a, b) => db.from('stops').select('id, name, lat, lng, time_label, duration_minutes, drive_override_minutes, day_id, position, time_locked').eq('trip_id', tripId).range(a, b)),
      db.from('accommodations').select('name, lat, lng, check_in, check_out, nights').eq('trip_id', tripId).then(r => r.data ?? []),
      db.from('days').select('id, date').eq('trip_id', tripId).then(r => r.data ?? []),
    ]);
    if (fcSc.some(x => !x.length) || trSc.some((x, i) => !x.length && !(live && !trB[i]))) return json({ ok: false, error: 'empty replay builds' }, 404);
    let mSc = mB ? await scoresOf(mB.id) : [];
    if (mB && !mSc.length) return json({ ok: false, error: 'empty morning build' }, 404);
    const dSc = dB ? await scoresOf(dB.id) : [];
    if (dB && !dSc.length) return json({ ok: false, error: 'empty midday build' }, 404);
    const eSc = eB ? await scoresOf(eB.id) : [];
    if (eB && !eSc.length) return json({ ok: false, error: 'empty early build' }, 404);
    // Re-plan now (v66): the build made for this request (look = when it was asked).
    const nowReq = !!body.now && live && !draft;
    const nB = nowReq ? (blds ?? []).find(b => b.id === body.build_id) : undefined;
    if (nowReq && !nB) throw new Error('now build missing');
    const nSc = nB ? await scoresOf(nB.id) : [];
    if (nB && !nSc.length) throw new Error('empty now build');
    if (week && ltSc.some((x, i) => needLt(i) && !x.length)) return json({ ok: false, error: 'no light geometry for a later day' }, 404);
    // A draft plans tomorrow on light only too.
    if (draftLight) fcSc[0] = ltSc[0];
    // A week mixes forecast days (one member per model) with light-only days
    // (51 scenarios): each model stands for an equal share of the 51.
    if (week) for (const day of fcSc) for (const r of day) {
      const m = r.v.length; if (m === 51) continue;
      const src = r.v; r.v = Uint8Array.from({ length: 51 }, (_, k) => src[Math.floor(k * m / 51)]);
      if (r.h) { const hs = r.h; r.h = Uint8Array.from({ length: 51 }, (_, k) => hs[Math.floor(k * m / 51)]); }
    }
    // Careful score (run config shrink, v60, Phil 3 Nov 2026: "test the more careful score idea";
    // Y showed that searching harder on the forecast lost points): each forecast value is blended
    // toward a climate value that knows the light but not the weather: shrink x forecast +
    // (1 - shrink) x (the light-only value at that slot, averaged over its sun scenarios) x
    // (1 - 0.9 x clim_hidden, the usual share of daylight with the peaks hidden). The light
    // stays exact; how much a forecast's weather can move a plan shrinks. Night forecasts only;
    // shrink_morning also blends the morning build (made after a look at the peaks). New rows,
    // the cached ones are never changed.
    if (cfg.shrink != null) {
      const a = Math.max(0, Math.min(1, Number(cfg.shrink))), ch = Number(cfg.clim_hidden ?? 0.6);
      const blend = async (rows: any[], date: string) => {
        const lt = await lightOf(date);
        const clim = new Map<string, number>();
        for (const r of lt) { let s = 0; for (const x of r.v) s += x; clim.set(r.stop_id + '|' + r.ms, (s / r.v.length) * (1 - 0.9 * ch)); }
        return rows.map(r => {
          const c = clim.get(r.stop_id + '|' + r.ms); if (c == null) return r;
          const src = r.v as Uint8Array, v = new Uint8Array(src.length);
          for (let k = 0; k < src.length; k++) v[k] = Math.round(a * src[k] + (1 - a) * c);
          return { ...r, v };
        });
      };
      for (let i = 0; i < fcSc.length; i++) if (!(draft && i === 0)) fcSc[i] = await blend(fcSc[i], horizon[i].date);
      if (cfg.shrink_morning && mSc.length) mSc = await blend(mSc, horizon[0].date);
    }
    // Shot status is about the real trip; a replay starts from nothing shot. v53 (Phil, 1 Nov
    // 2026): the plans the app shows (publish) go by Phil's ticks instead: nailed = done for the
    // rest of the trip, got = only a clearly better shot is worth going back for, not shot =
    // still wanted, even where T had planned it before.
    // Walk the trip (run config walk, v86, Phil 6 Nov 2026: "tests that mimic going through a
    // week, marking things off each evening"): a bench run that plans through the app's ticks
    // path. Its marks are not Phil's: each evening the day's visits are marked from the truth
    // (replay_run_state.sets.ticks: hidden = missed, a good shot = got at its value, >= walk_nail
    // = nailed) and the next night plans from those marks as the app would. Points are still
    // scored on what was really shot (the run's state), so they compare with the usual bench.
    // lab_set (lab runs only, 6 Dec 2026, photo_first test): {stop_id: {dur?, tier?, shot_status?, shot_value?}} = a
    // stop's length, rating or tick as the run should see it (replaying a past evening after Phil changed a stop; trying
    // a change without touching the trip). Nothing is written.
    if (lab && cfg.lab_set) for (const [id, o] of Object.entries(cfg.lab_set as Record<string, any>)) {
      for (const r of inputs) if (r.stop_id === id) {
        if (o.dur != null) r.duration_minutes = Number(o.dur);
        if ('tier' in o) r.tier = o.tier;
        if ('shot_status' in o) { r.shot_status = o.shot_status; r.shot_value = o.shot_value ?? null; }
      }
      for (const x of stopsAll) if (x.id === id && o.dur != null) x.duration_minutes = Number(o.dur);
    }
    const walk = !!cfg.walk && !cfg.publish;
    const ticks = !!cfg.publish || walk;
    let walkTicks: Record<string, { s: string; v: number }> = {};
    if (walk && runId != null) {
      const { data: wk } = await db.from('replay_run_state').select('sets').eq('run_id', runId).eq('kind', body.kind).maybeSingle();
      walkTicks = ((wk?.sets as any)?.ticks ?? {}) as Record<string, { s: string; v: number }>;
    }
    // walk_events (run config, 30 Nov 2026, Phil: test "changing a rating or setting a stop aside mid-trip"): what Phil
    // changes during a walked bench trip. Each event has `date` = the first trip day planned with it:
    //   tier {stops, tier}  a rating changed        aside {stops}  set aside (no rating from then on)
    //   add {stops}         on the trip only from then (no rating before)
    //   mark {stops, status: 'nailed' | 'got' | null, value?}  he corrects a tick the evening before `date` (null = Missed it)
    // Bench only (walk). The scores carry no tier, so a rating change needs no new build.
    const evDay = String(horizon[0]?.trip_date ?? horizon[0]?.date ?? '');
    const walkEvents = ((walk ? cfg.walk_events : null) ?? []) as { date: string; type: string; stops?: string[]; tier?: string; status?: string | null; value?: number }[];
    for (const ev of walkEvents) {
      const ids = new Set<string>(ev.stops ?? []), on = evDay >= String(ev.date);
      if (ev.type === 'tier' && on) for (const r of inputs) if (ids.has(r.stop_id)) r.tier = ev.tier;
      if (ev.type === 'aside' && on) for (const r of inputs) if (ids.has(r.stop_id)) r.tier = null;
      if (ev.type === 'add' && !on) for (const r of inputs) if (ids.has(r.stop_id)) r.tier = null;
      if (ev.type === 'mark' && evDay === String(ev.date)) for (const id of ids) {
        if (ev.status) walkTicks[id] = { s: ev.status, v: Number(ev.value ?? (ev.status === 'nailed' ? 1 : 0.6)) }; else delete walkTicks[id];
      }
    }
    if (walk) for (const r of inputs) { const t = walkTicks[r.stop_id]; r.shot_status = t?.s ?? null; r.shot_value = t?.v ?? null; }
    else if (!ticks) for (const r of inputs) { r.shot_status = null; r.shot_value = null; }
    const tickedIds = new Set<string>(inputs.filter((r: any) => r.shot_status === 'got' || r.shot_status === 'nailed').map((r: any) => r.stop_id));
    const specs = horizon.map(h => ({ date: h.date, trip_date: h.trip_date, light: false }));

    const stopById = new Map(stopsAll.map(s => [s.id, s]));
    // locked_add [stop_id] (28 Oct 2026, #9 Faroes): stops treated as stops.time_locked
    // (the flights, so arrival / departure days start and end at them).
    for (const id of (cfg.locked_add ?? []) as string[]) { const s = stopById.get(id); if (s) s.time_locked = true; }
    // A rated stop locked in the itinerary (stops.time_locked: Glacier View on the
    // way to the flight, Phil 27 Oct 2026) is a booking too, not a free stop.
    // Rated only (a tier): the JAC arrive / depart logistics stops are locked too and
    // are the day's start / end, not visits (as bookings they left the flight day with no route).
    for (const r of inputs) if (r.tier && stopById.get(r.stop_id)?.time_locked) r.time_locked = true;

    // Rated stops with a starred shot: the only ones that carry value.
    const rated = inputs.filter(r => (TIER_W[r.tier] ?? 0) > 0 && r.star_vantage_id)
      .sort((a, b) => (a.stop_id < b.stop_id ? -1 : 1));
    const tierOf = new Map<string, string>(rated.map(r => [r.stop_id, r.tier]));

    // Same-subject groups from the starred shots' aim points.
    const vIds = [...new Set(rated.map(c => c.star_vantage_id))];
    const { data: vants } = await db.from('scout_vantages').select('id, subject_id, lat, lng').in('id', vIds);
    const subjIds = [...new Set((vants ?? []).map(v => v.subject_id))];
    const { data: subjs } = await db.from('scout_subjects').select('id, lat, lng').in('id', subjIds);
    const aim = new Map<string, { lat: number; lng: number }>();
    const stand = new Map<string, { lat: number; lng: number }>();
    for (const v of vants ?? []) {
      const s = (subjs ?? []).find(x => x.id === v.subject_id); if (s?.lat != null) aim.set(v.id, s);
      if (v.lat != null) stand.set(v.id, v);
    }
    const near = (a?: { lat: number; lng: number }, b?: { lat: number; lng: number }, m = 0) => !!a && !!b && metersApart(a, b) <= m;
    const parent = rated.map((_, i) => i);
    const find = (i: number): number => parent[i] === i ? i : (parent[i] = find(parent[i]));
    for (let a = 0; a < rated.length; a++) for (let b = a + 1; b < rated.length; b++) {
      const pa = aim.get(rated[a].star_vantage_id), pb = aim.get(rated[b].star_vantage_id);
      const va = rated[a].star_vantage_id, vb = rated[b].star_vantage_id;
      if (va === vb || (near(pa, pb, SAME_SUBJECT_M) && near(stand.get(va), stand.get(vb), SAME_STAND_M))) parent[find(a)] = find(b);
    }
    const groupW = new Map<number, number>();
    rated.forEach((r, i) => groupW.set(find(i), Math.max(groupW.get(find(i)) ?? 0, TIER_W[r.tier])));
    // Keep together (stops that go on one day) and the trip's middle (done by dark).
    // v103 place day windows (read apart: before the migration the columns are missing and the read just fails = none).
    const [{ data: tg }, { data: wn, error: wnErr }] = await Promise.all([
      db.from('solver_stop_settings').select('stop_id, together, once')
        .in('stop_id', rated.map(r => r.stop_id)).or('together.not.is.null,once.eq.true'),
      db.from('solver_stop_settings').select('stop_id, window_from, window_to')
        .in('stop_id', rated.map(r => r.stop_id)).or('window_from.not.is.null,window_to.not.is.null'),
    ]);
    // clear_hold (run config, 30 Nov 2026): once-only outings that need the peaks wait for a clearer day (below).
    // The stops marked fine under cloud (needs_peaks false) are not held.
    const cloudOk = new Set<string>();
    if (cfg.clear_hold) {
      const { data: np } = await db.from('solver_stop_settings').select('stop_id').in('stop_id', rated.map(r => r.stop_id)).eq('needs_peaks', false);
      for (const r of (np ?? []) as any[]) cloudOk.add(r.stop_id);
    }
    const winById = new Map<string, [string | null, string | null]>(
      (wnErr ? [] : (wn ?? []) as any[]).map(r => [r.stop_id as string, [r.window_from ?? null, r.window_to ?? null] as [string | null, string | null]]));
    for (const [id, w] of Object.entries((cfg.windows ?? {}) as Record<string, [string | null, string | null]>))
      if (Array.isArray(w)) winById.set(id, [w[0] ?? null, w[1] ?? null]);
    tLoaded = performance.now();
    await mark('loaded');
    // Proof-step switches (run config, Phil 27 Oct 2026: how much each input matters):
    // no_together / no_once / no_dark turn a rule off; cap_frac / cap_minus move the
    // big-outing day size (80% of daylight less 45 min); miss_penalty the Monte Carlo
    // cost of a never-done ski outing (5). Absent = as before.
    // together_add {stop_id: key} / once_add [stop_id] (28 Oct 2026, #9 Faroes): guessed
    // rules for a trip Phil has not set yet, kept in the run config so the trip is untouched.
    const togetherOf = new Map([...(cfg.no_together ? [] : (tg ?? []).filter(r => r.together).map(r => [r.stop_id, r.together as string] as [string, string])),
      ...(cfg.no_together ? [] : Object.entries((cfg.together_add ?? {}) as Record<string, string>))]);
    const onceIds = new Set([...(cfg.no_once ? [] : (tg ?? []).filter(r => r.once).map(r => r.stop_id as string)),
      ...(cfg.no_once ? [] : (cfg.once_add ?? []) as string[])]);
    const placed = stopsAll.filter(s => s.lat != null && rated.some(r => r.stop_id === s.id));
    const mid = { lat: placed.reduce((t, s) => t + s.lat, 0) / (placed.length || 1), lng: placed.reduce((t, s) => t + s.lng, 0) / (placed.length || 1) };
    // Calibration for chance (solver_t_calib, refit by solver_t_fit_calib from bench + Phil's grades).
    const region = regionOf(mid.lat);
    const CAL = { ...CAL_FALLBACK[region] };
    { const { data: cr } = await db.from('solver_t_calib').select('a, b').eq('region', region).maybeSingle();
      if (cr && Number.isFinite(cr.a) && Number.isFinite(cr.b)) { CAL.a = cr.a; CAL.b = cr.b; } }
    // What a subject already has (x250): nailed = everything, got = shot_value.
    let groupBase = new Map<number, number>();
    rated.forEach((r, i) => {
      const b = r.shot_status === 'nailed' ? 250 : r.shot_status === 'got' ? Math.round(250 * (r.shot_value ?? 0.5)) : 0;
      if (b > 0) groupBase.set(find(i), Math.max(groupBase.get(find(i)) ?? 0, b));
    });
    const tickBase = new Map(groupBase);
    // A ticked place is done through every entry of it (v54: a nailed entry leaves the plannable
    // stops, so "every place once" saw the place's other entries as never visited and forced one
    // back in on the last day).
    const tickedGroups = new Set<number>(rated.map((r, i) => (tickedIds.has(r.stop_id) ? find(i) : -1)).filter(g => g >= 0));

    // Accommodation -> a stop named after it (else the nearest stop).
    const accStop = (acc: any): string | undefined => {
      if (acc?.lat == null) return undefined;
      const word = String(acc.name ?? '').split(/[ —,(]/)[0].toLowerCase();
      const near = stopsAll.filter(s => s.lat != null).sort((a, b) => metersApart(a, acc) - metersApart(b, acc));
      return (near.find(s => word.length > 2 && metersApart(s, acc) < 500 && s.name.toLowerCase().startsWith(word)) ?? near[0])?.id;
    };
    const accOn = (night: string) => accs.find(a => a.check_in <= night && night < a.check_out);
    const longest = [...accs].sort((a, b) => (b.nights ?? 0) - (a.nights ?? 0))[0];
    // Start: where Phil slept the night before. End: where Phil sleeps tonight
    // (last day: the last night's place). Unknown trip day: the longest stay.
    const hotelsFor = (tripDate: string | null) => {
      const before = tripDate ? accOn(dayBefore(tripDate)) : undefined;
      const tonight = (tripDate ? accOn(tripDate) : undefined) ?? before ?? longest;
      return { start: accStop(before ?? tonight), end: accStop(tonight) };
    };

    // Tell T: the rules in force (bench: run config notes; live: the trip's active notes, run config tell).
    const noteRules: NoteRule[] = [...(((cfg.notes ?? []) as NoteRule[]))];
    if (cfg.tell && cfg.publish) {
      const { data: tn, error: tnErr } = await db.from('t_notes').select('rules, from_date, to_date').eq('trip_id', tripId).eq('status', 'active');
      if (!tnErr) for (const r of tn ?? []) for (const x of ((r.rules ?? []) as NoteRule[]))
        noteRules.push(x.dates || x.from_date !== undefined || x.to_date !== undefined ? x : { ...x, from_date: r.from_date, to_date: r.to_date });
    }
    const noteOn = (td: string | null) => td == null ? [] : noteRules.filter(r => Array.isArray(r.dates) ? r.dates.includes(td)
      : (!r.from_date || td >= r.from_date) && (!r.to_date || td <= r.to_date));
    const noteMin = (t?: string) => (t && /^\d{1,2}:\d{2}$/.test(t) ? hhmm(t) : null);
    // gear_to / gear_from: the rental return / pickup moves to that day and time. The shop stop (the booking on the
    // old day, run config anchors_on) moves with it; the gear is usable from 30 min after pickup to 20 min before return.
    const clockOf = (m: number) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
    for (const r of noteRules) {
      if ((r.type !== 'gear_to' && r.type !== 'gear_from') || !cfg.gear || !r.dates?.[0] || noteMin(r.time) == null) continue;
      const side = r.type === 'gear_to' ? 'to' : 'from', old = cfg.gear[side]?.date, t = noteMin(r.time)!;
      cfg.gear = { ...cfg.gear, [side]: { date: r.dates[0], time: clockOf(Math.max(0, Math.min(1439, side === 'to' ? t - 20 : t + 30))) } };
      if (old) cfg.anchors_on = ((cfg.anchors_on ?? []) as any[]).map(a => (a.date === old && !a.moved ? { ...a, date: r.dates![0], time: r.time, moved: true } : a));
    }

    // Per-day setup: hotels, bookings, own stops.
    const lockedInputs = inputs.filter(r => r.time_locked);
    const days = specs.map(sp => {
      const tripDate = sp.trip_date ?? (tripDays.some(d => d.date === sp.date) ? sp.date : null);
      const h = hotelsFor(tripDate);
      const override: string | undefined = undefined;
      const dayIds = new Set(tripDays.filter(d => d.date === tripDate).map(d => d.id));
      const anchors = lockedInputs
        .map(r => ({ r, s: stopById.get(r.stop_id), min: labelMinutes(stopById.get(r.stop_id)?.time_label) }))
        .filter(a => a.s && dayIds.has(a.s.day_id) && a.min != null && a.s.lat != null)
        .map(a => ({ id: a.r.stop_id, startMs: zonedToUtc(sp.date, a.min!, tz), dur: a.s.duration_minutes ?? 15 }))
        .concat(((cfg.anchors_on ?? []) as any[]).filter(a => a.date === tripDate).map(a => ({ s: stopById.get(a.stop_id) as any, at: noteMin(a.time) }))
          .filter(({ s, at }) => s && s.lat != null && (at ?? labelMinutes(s.time_label)) != null)
          .map(({ s, at }) => ({ id: s.id, startMs: zonedToUtc(sp.date, (at ?? labelMinutes(s.time_label))!, tz), dur: s.duration_minutes ?? 15 })))
        .concat(noteOn(tripDate).filter(r => r.type === 'busy' && noteMin(r.from) != null && noteMin(r.to) != null && noteMin(r.to)! > noteMin(r.from)!)
          .map(r => ({ id: (r.at && stopById.get(r.at)?.lat != null ? r.at : h.end) as string, startMs: zonedToUtc(sp.date, noteMin(r.from)!, tz), dur: noteMin(r.to)! - noteMin(r.from)!, label: r.label ?? 'Busy (your note)' }))
          .filter(a => !!a.id) as any[])
        .sort((a, b) => a.startMs - b.startMs) as { id: string; startMs: number; dur: number; label?: string }[];
      const own = stopsAll.filter(s => dayIds.has(s.day_id)).sort((a, b) => a.position - b.position);
      // Travel days: a booked arrival opens the day, a booked departure at the
      // end closes it (the live planner only knows rated bookings).
      const lockedMin = (re: RegExp) => own.filter(s => s.time_locked && re.test(s.name)).map(s => labelMinutes(s.time_label)).filter(m => m != null) as number[];
      const lastOwn = dayLast(own);
      // A booked arrival opens the day when it ENDS (30 Nov 2026): "JAC — Arrive + Rental" is 12:00 PM + 50 min for bags
      // and the car, and T had the first stop at 12:30 PM. (The day's daylight for outings, winOn, already counted it.)
      const arriveEnd = own.filter(s => s.time_locked && /arriv/i.test(s.name) && labelMinutes(s.time_label) != null)
        .map(s => labelMinutes(s.time_label)! + Number(s.duration_minutes ?? 0));
      const arrive = arriveEnd, depart = lastOwn && lastOwn.time_locked && /depart/i.test(lastOwn.name) ? lockedMin(/depart/i) : [];
      const earliestMin = arrive.length ? Math.max(...arrive) : null, latestMin = depart.length ? Math.min(...depart) : null;
      // A day whose last stop is its last booking (the flight home, 30 Oct 2026: the Faroes
      // flight day had no route, every plan had to drive 85 min back to the hotel after it) ends there.
      const endAt = anchors.length && lastOwn && anchors[anchors.length - 1].id === lastOwn.id ? lastOwn.id : undefined;
      // arrive_start (run config, 30 Nov 2026, Phil: OK): a day that opens with a booked arrival (the landing at JAC, with
      // its pin) starts its drives there, not at the hotel of the night before (the airport is ~9 min nearer the park).
      const arriveStop = cfg.arrive_start === true
        ? own.find(s => s.time_locked && /arriv/i.test(s.name) && s.lat != null && labelMinutes(s.time_label) != null) : undefined;
      return { date: sp.date, light: sp.light, tripDate, startId: override ?? arriveStop?.id ?? h.start, endId: override ?? endAt ?? h.end, anchors, own, earliestMin, latestMin,
               notes: null as DayNotes | null };
    });
    if (days.some(d => !d.startId || !d.endId)) return json({ ok: false, error: 'no hotel: pass hotel_stop_id' }, 400);
    // Drive minutes between every stop any day can use.
    const ids = [...new Set([...rated.map(r => r.stop_id), ...days.flatMap(d => [d.startId!, d.endId!, ...d.anchors.map(a => a.id)])])];
    const tDm = performance.now();
    const dm = await all<any>((a, b) => db.from('solver_drive_matrix').select('from_stop_id, to_stop_id, minutes')
      .eq('trip_id', tripId).in('from_stop_id', ids).in('to_stop_id', ids).range(a, b));
    tWait += performance.now() - tDm;
    const pos = new Map(ids.map((id, i) => [id, i]));
    const D = Array.from({ length: ids.length }, () => new Float64Array(ids.length).fill(Infinity));
    for (let i = 0; i < ids.length; i++) D[i][i] = 0;
    for (const r of dm) if (r.minutes != null) D[pos.get(r.from_stop_id)!][pos.get(r.to_stop_id)!] = r.minutes;

    const ratedIdx = new Map(rated.map((r, i) => [r.stop_id, i]));
    const nodes: PlanNode[] = ids.map(id => {
      const ri = ratedIdx.get(id), r = ri != null ? rated[ri] : null, s = stopById.get(id);
      return {
        // w plans (run config tier_w can change it); ws scores against the truth (always the default weights).
        id, name: s?.name ?? id, w: r ? TIER_W[r.tier] : 0, ws: r ? (DEFAULTS.TIER_W[r.tier] ?? 0) : 0,
        dur: Math.max(r?.duration_minutes ?? s?.duration_minutes ?? 60, SLOT),
        group: ri != null ? find(ri) : -1 - (pos.get(id) ?? 0),
        free: !!r && !r.time_locked && r.shot_status !== 'nailed', together: togetherOf.get(id) ?? null, once: onceIds.has(id),
      };
    });
    const freeNodes = nodes.map((n, i) => (n.free ? i : -1)).filter(i => i >= 0);
    // v103 place day windows: may node n be planned on trip date td? (no window, or no date = yes)
    const winOf = new Map<number, [string | null, string | null]>(nodes.map((x, i) => [i, winById.get(x.id)] as [number, [string | null, string | null] | undefined])
      .filter((e): e is [number, [string | null, string | null]] => !!e[1]));
    const inWin = (n: number, td: string | null | undefined) => { const w = winOf.get(n);
      return !w || !td || ((!w[0] || td >= w[0]) && (!w[1] || td <= w[1])); };
    // A place (cover unit): a keep-together group needs every stop's window to hold the date, a subject any one stop's.
    const unitInWin = (u: number[], td: string) => (nodes[u[0]].together ? u.every(x => inWin(x, td)) : u.some(x => inWin(x, td)));
    // Held for a better day (set by the every-place planner): node -> the date it is kept off.
    const heldOn = new Map<number, string>();
    let clearDbg: { name: string; v0: number; why: string }[] | null = null;  // clear_hold: what each night decided (stats.clear_hold)
    let pfDbg: any = null;  // photo_first: what each night decided (stats.photo_first)
    let protDbg: { name: string; day: string | null }[] | null = null;  // protect_long_big: places protected this night (stats.protect_big)
    let mfDbg: any = null;  // missed_first: the missed GOD / S places this night and what the rule did (stats.missed_first)
    // Tell T: a trip day's rules on the plan's nodes (null = no note that day: nothing changes).
    const lockedIds = new Set<string>(lockedInputs.map(r => r.stop_id));
    const notesCache = new Map<string, DayNotes | null>();
    const notesFor = (td: string | null): DayNotes | null => {
      if (td == null || !noteRules.length) return null;
      if (notesCache.has(td)) return notesCache.get(td)!;
      const rs = noteOn(td);
      let out: DayNotes | null = null;
      if (rs.length) {
        const groupsOf = (stops?: string[]) => [...new Set((stops ?? []).map(id => pos.get(id)).filter((x): x is number => x != null && nodes[x].w > 0).map(x => nodes[x].group))];
        const mins = (a: (number | null)[], f: (...x: number[]) => number) => { const v = a.filter((x): x is number => x != null); return v.length ? f(...v) : null; };
        const o: DayNotes = { n: rs.length,
          backBy: mins(rs.filter(r => r.type === 'back_by').map(r => noteMin(r.time)), Math.min),
          leaveAfter: mins(rs.filter(r => r.type === 'leave_after').map(r => noteMin(r.time)), Math.max),
          busy: [], skipG: new Set(), must: [], mustG: new Set(), keepG: new Set(),
          maxVisit: mins(rs.filter(r => r.type === 'max_visit').map(r => (Number(r.minutes) > 0 ? Number(r.minutes) : null)), Math.min),
          maxLeg: mins(rs.filter(r => r.type === 'max_leg').map(r => (Number(r.minutes) > 0 ? Number(r.minutes) : null)), Math.min),
          stay: new Map(), off: rs.some(r => r.type === 'day_off'),
          maxStops: mins(rs.filter(r => r.type === 'max_stops').map(r => (Number(r.count) >= 1 ? Math.floor(Number(r.count)) : null)), Math.min),
          slow: mins(rs.filter(r => r.type === 'slow_roads').map(r => (Number(r.factor) > 1 ? Math.min(2, Number(r.factor)) : null)), Math.max),
          noGear: rs.some(r => r.type === 'no_gear'), first: null, last: null, before: [], optG: new Set(),
          minW: mins(rs.filter(r => r.type === 'only_top').map(r => DEFAULTS.TIER_W[String(r.tier)] ?? null), Math.max), byG: new Map() };
        // first / last: the place is wanted that day, and the day starts / ends there.
        const wantG = (r: NoteRule, lo: number | null, hi: number | null) => { for (const g of groupsOf(r.stops)) {
          if (o.mustG.has(g)) continue;
          o.mustG.add(g);
          o.must.push({ g, name: nodes.find(x => x.group === g && r.stops!.includes(x.id))?.name ?? nodes.find(x => x.group === g)!.name, lo, hi });
        } };
        for (const r of rs) {
          if (r.type === 'must') wantG(r, noteMin(r.from), noteMin(r.to));
          if (r.type === 'first' && o.first == null && groupsOf(r.stops).length) { wantG(r, null, null); o.first = groupsOf(r.stops)[0]; }
          if (r.type === 'last' && o.last == null && groupsOf(r.stops).length) { wantG(r, null, null); o.last = groupsOf(r.stops)[0]; }
          if (r.type === 'before') for (const a of groupsOf(r.stops)) for (const b of groupsOf(r.then)) if (a !== b) o.before.push([a, b]);
          if (r.type === 'optional') for (const g of groupsOf(r.stops)) o.optG.add(g);
          if (r.type === 'arrive_by' && noteMin(r.time) != null) for (const g of groupsOf(r.stops)) o.byG.set(g, Math.min(o.byG.get(g) ?? Infinity, noteMin(r.time)!));
          if (r.type === 'stay' && Number(r.minutes) >= SLOT) for (const g of groupsOf(r.stops)) nodes.forEach((x, i) => { if (x.group === g) o.stay.set(i, Number(r.minutes)); });
        }
        // A place both wanted and skipped that day: the want wins (the newer, more specific ask).
        for (const r of rs) if (r.type === 'skip') for (const g of groupsOf(r.stops)) if (!o.mustG.has(g)) o.skipG.add(g);
        // v99: a wanted place brings its keep-together partner (both Moulton barns): the partner is let through the
        // day's other notes as the wanted place is (day off, easy day, nothing long, top spots only), unless a note
        // skips the partner by name; then the wanted place goes alone.
        const wantKeys = new Set(nodes.filter(x => o.mustG.has(x.group) && x.together).map(x => x.together));
        for (const g of o.mustG) o.keepG.add(g);
        for (const x of nodes) if (x.together && wantKeys.has(x.together) && x.w > 0 && !o.skipG.has(x.group)) o.keepG.add(x.group);
        out = o;
      }
      notesCache.set(td, out);
      return out;
    };
    for (const d of days) {
      d.notes = notesFor(d.tripDate);
      if (d.notes) d.notes.busy = d.anchors.filter(a => a.label).map(a => ({ from: 0, to: 0, id: a.id, label: a.label! }));
    }
    const busyLabel = new Map<string, string>(days.flatMap(d => d.anchors.filter(a => a.label).map(a => [`${d.date}|${a.id}|${a.startMs}`, a.label!] as [string, string])));
    // Why a day has no route (30 Oct 2026, the Faroes bench's last two days): its ends, bookings and window.
    const whyNot = (d: typeof days[number]) => {
      const nm = (id?: string) => stopById.get(id ?? '')?.name ?? id;
      const hm = (ms: number) => new Date(ms).toISOString().slice(11, 16);
      return { start: nm(d.startId), end: nm(d.endId), earliest: d.earliestMin, latest: d.latestMin,
               bookings: d.anchors.map(a => `${nm(a.id)} ${hm(a.startMs)} ${a.dur}m`),
               legs: d.anchors.map((a, i) => { const f = pos.get(i ? d.anchors[i - 1].id : d.startId!), t = pos.get(a.id); return f != null && t != null ? D[f][t] : null; })
                 .concat([(() => { const f = pos.get(d.anchors.length ? d.anchors[d.anchors.length - 1].id : d.startId!), t = pos.get(d.endId!); return f != null && t != null ? D[f][t] : null; })()]) };
    };

    // Value of seeing subject g at w after prev, over what is already shot.
    const gain = (g: number, w: number, prev: number | undefined) => Math.max(0, w - Math.max(prev ?? 0, groupBase.get(g) ?? 0));

    // One day: beam over partial routes from the morning hotel to the night's.
    // search = false: only the day's values (W), no routes (scoring against the truth).
    // only: plan just these stops (the week plans), visiting all that fit.
    const gear = new Set<string>(cfg.gear?.stops ?? []);
    const D0 = D, slowCache = new Map<number, Float64Array[]>();
    const slowD = (f: number) => { let m = slowCache.get(f); if (!m) { m = D0.map(row => row.map(x => x * f)); slowCache.set(f, m); } return m; };
    // must: stops the route has to include (fm1); skip: stops left out (once-only, done).
    // from (mr1): the visits already under way at atMs stay; the route goes on from there, no earlier than atMs.
    // len (v100): a visit's own length in slots, where Phil said how long he is really staying (Re-plan now).
    type From = { visits: { n: number; startMs: number; drive: number; anchor: boolean; len?: number }[]; atMs: number };
    // exact (proof check, Phil's #8): plan only these stops with no beam cut, every
    // start slot, and every (stops, place) state kept unless another reached it no
    // later with a higher score: near-exhaustive (the score is not additive, so a
    // kept-best state can still hide a better one in rare cases).
    const EXACT_MAX_EXTENDS = 1_500_000;
    // Polish stops sooner (run config polish_cap, default 250k; 30 Oct 2026: on the Faroes one
    // polish could take ~6 s and every retry of that night died; the most a Teton polish has
    // needed is ~150k). A capped search keeps the best full day it found.
    let exactCap = EXACT_MAX_EXTENDS;
    type Brute = { inc?: State | null; budgetMs?: number; cap?: number };
    const planDay = (day: typeof days[number], scores: any[], search = true, only?: number[], must?: number[], skip?: Set<number>, from?: From, exact?: number[], brute?: Brute): DayPlan => {
      const td0 = performance.now();
      // Tell T: the day's note rules. A place the note wants is a candidate whatever the caller's lists say
      // (bookings and time-locked stops stay as they are); skipped places and too-long visits leave them.
      const R = day.notes;
      // slow_roads: the day's own drive table (every leg x the factor); everything below reads it as D.
      const D = R?.slow ? slowD(R.slow) : D0;
      const durN = (n: number) => R?.stay.get(n) ?? nodes[n].dur;
      const noteOut1 = (n: number) => !!R && !R.keepG.has(nodes[n].group) && (R.off || R.skipG.has(nodes[n].group) || (R.maxVisit != null && durN(n) > R.maxVisit)
        || (R.noGear && gear.has(nodes[n].id)) || (R.minW != null && nodes[n].w < R.minW));
      // v99: keep together holds under notes: when a general note (nothing long, no skis, top spots only) takes one
      // of a pair out, the other goes with it (the 56-week random-note run planned the 40-min John Moulton barn alone
      // on 3 "nothing over 60 min" days). A partner skipped by name still leaves the other one free to go alone.
      const outKeys = new Set<string>(R ? freeNodes.filter(n => nodes[n].together && nodes[n].w > 0 && !R.skipG.has(nodes[n].group) && noteOut1(n)).map(n => nodes[n].together!) : []);
      const noteOut = (n: number) => noteOut1(n) || (!!nodes[n].together && outKeys.has(nodes[n].together!) && !R!.keepG.has(nodes[n].group));
      const cand0 = (exact ?? only ?? freeNodes).filter(n => !skip?.has(n));
      // v99: a wanted place brings its keep-together partner (unless a note takes the partner out), in every mode:
      // the polish search once added one Moulton barn alone and the next step, which rebuilds the plan with both
      // barns as candidates, threw the day out as a split pair ('no route', random-note rerun 11 Nov 2026).
      const wantN = R && !only ? nodes.map((x, i) => (R.mustG.has(x.group) && x.w > 0 && !lockedIds.has(x.id) ? i : -1)).filter(i => i >= 0) : [];
      const wantKeys = new Set(wantN.map(n => nodes[n].together).filter(k => !!k));
      const wantPair = wantKeys.size ? freeNodes.filter(n => wantKeys.has(nodes[n].together) && !noteOut(n) && !lockedIds.has(nodes[n].id)) : [];
      const candN = !R ? cand0 : [...new Set([...cand0.filter(n => !noteOut(n)), ...wantN, ...wantPair])];
      // v103 place day windows: a stop is no candidate (nor required) on a date outside its window, whatever the
      // caller's lists or the day's notes say; a visit already begun (from) stays.
      // Keep together holds: a pair whose partner is outside its window that day goes neither.
      const winDate = day.tripDate ?? day.date;
      const winOutKeys = (winOf.size || heldOn.size) ? new Set(candN.filter(n => nodes[n].together && (!inWin(n, winDate) || heldOn.get(n) === winDate)).map(n => nodes[n].together!)) : null;
      const cand = winOutKeys ? candN.filter(n => inWin(n, winDate) && heldOn.get(n) !== winDate && !(nodes[n].together && winOutKeys.has(nodes[n].together!))) : candN;
      const candWin = winOutKeys ? new Set(cand) : null;
      let nExt = 0, capped = false;
      const mustSet = new Set((must ?? []).filter(n => !noteOut(n) && !R?.optG.has(nodes[n].group) && (!candWin || candWin.has(n))));
      const H0 = pos.get(day.startId!)!, H = pos.get(day.endId!)!;
      const anchors = day.anchors.map(a => ({ n: pos.get(a.id)!, startMs: a.startMs, dur: a.dur }));
      const slotMs = scores.map(r => r.ms);
      // From 90 min before the first light (else the window opens), to an
      // hour after the last (else it closes); bookings always fit.
      // Run config dawn_before_min (v57, Phil 3 Nov 2026: "no stop before 25 minutes to first light"): free
      // stops start no earlier than civil dawn less that many minutes, in place of the 05:00 window and the
      // 03:45 sunrise exception; a booked arrival later than that still opens the day.
      const dawnLo = cfg.dawn_before_min != null ? civilDawn(day.date, mid.lat, mid.lng, tz!) - Number(cfg.dawn_before_min) * 60000 : null;
      const winStart0 = zonedToUtc(day.date, day.earliestMin ?? hhmm(EARLIEST), tz!);
      const winEnd = zonedToUtc(day.date, Math.min(day.latestMin ?? hhmm(LATEST), R?.backBy ?? Infinity), tz!);
      const winStart = dawnLo == null ? winStart0 : day.earliestMin != null ? Math.max(winStart0, dawnLo) : dawnLo;
      const earlyStart = dawnLo != null || day.light || day.earliestMin != null ? winStart : zonedToUtc(day.date, hhmm(SUNRISE_EARLIEST), tz!);
      const first = Math.min(Math.max(Math.min(...slotMs) - 90 * 60000, earlyStart), ...anchors.map(a => a.startMs - 90 * 60000));
      const last = Math.max(Math.min(Math.max(...slotMs) + 60 * 60000, winEnd), ...anchors.map(a => a.startMs + (a.dur + 60) * 60000));
      const dayStart = Math.floor(first / (SLOT * 60000)) * SLOT * 60000;
      const dayEnd = last;
      const nSlots = Math.ceil((dayEnd - dayStart) / (SLOT * 60000));
      const dayMin = (dayEnd - dayStart) / 60000;
      // Free stops stay inside the window even when a booking stretches the day.
      const winLo = Math.max(0, Math.ceil((winStart - dayStart) / (SLOT * 60000)));
      const earlyLo = Math.max(0, Math.ceil((earlyStart - dayStart) / (SLOT * 60000)));
      const winMin = Math.min(dayMin, (winEnd - dayStart) / 60000);
      const winHi = Math.floor(winMin / SLOT);
      const M = scores[0]?.v.length ?? 51;
      // Rental gear: those stops only between pickup and return (trip dates).
      const gearDate = day.tripDate ?? day.date, gFrom = cfg.gear?.from, gTo = cfg.gear?.to;
      const gearLo = !gFrom ? 0 : gearDate < gFrom.date ? Infinity : gearDate > gFrom.date ? 0
        : Math.ceil((zonedToUtc(day.date, hhmm(gFrom.time), tz!) - dayStart) / (SLOT * 60000));
      const gearHiMin = !gTo ? Infinity : gearDate > gTo.date ? -Infinity : gearDate < gTo.date ? Infinity
        : (zonedToUtc(day.date, hhmm(gTo.time), tz!) - dayStart) / 60000;
      // Done by dark: free stops end by civil dusk.
      // Pace test D (v80, run config end_at 'sunset'): free stops end by sunset instead.
      // Lab (2 Dec 2026, Phil: "Yes test all three"): end_at 'glow' = free stops end by sunset, except a stop
      // whose drive home is at most glow_home minutes (default 35: "on your way home") may run glow_min
      // (default 25) past sunset for the glow on the peaks.
      const darkMin = placed.length && !cfg.no_dark
        ? (((cfg.end_at === 'sunset' || cfg.end_at === 'glow') ? sunsetAfterNoon(day.date, mid.lat, mid.lng, tz!) : civilDusk(day.date, mid.lat, mid.lng, tz!)) - dayStart) / 60000 : Infinity;
      const glowOn = cfg.end_at === 'glow' && Number.isFinite(darkMin);
      const glowHome = Number(cfg.glow_home ?? 35), glowMin = Number(cfg.glow_min ?? 25);
      const darkFor = (home: number) => (glowOn && home <= glowHome ? darkMin + glowMin : darkMin);
      // sunrise_start (run config, lab, 6 Dec 2026; Phil on Teton Live's Sun 6 Dec plan, Emily's Pond Levee 6:45-9:45 AM
      // with sunrise ~7:45: "645 is too early we aren't gonna start a stop before sunrise that's ridiculous"): no free stop
      // starts before sunrise (the first 15-min slot at or after it). The exception is a GOD / S photo place (not a
      // once-only outing: a ski or walk never starts in the dark), which may still arrive as early as the day's window
      // allows (dawn_before_min, else the old 05:00 / 03:45 rule) for the light before and at sunrise; sunrise_early_min
      // caps that at so many minutes before sunrise. A stop's value counts only its moments from its earliest allowed
      // start (W below), so nothing is credited for light it would see only by starting in the dark. Bookings, visits
      // already begun and a place a note gives a time band keep their times. Off = unchanged.
      const SUN_START = !!cfg.sunrise_start;
      const sunMs = SUN_START ? sunrise(day.date, mid.lat, mid.lng, tz!) : 0;
      const sunSlot = SUN_START ? Math.max(0, Math.ceil((sunMs - dayStart) / (SLOT * 60000))) : 0;
      const sunEarly = SUN_START && cfg.sunrise_early_min != null ? Math.max(0, Math.ceil((sunMs - Number(cfg.sunrise_early_min) * 60000 - dayStart) / (SLOT * 60000))) : 0;
      // sunrise_outing_min (off = unset): a GOD / S once-only outing (Jenny Lake) may start that many minutes before sunrise
      // (first light: the ski in comes before the shot). Bench pf1b_photo: without it Jenny Lake lost its 7:15 AM start on the
      // ski-return morning, where it had been got in 5 of 76 weeks.
      const sunOuting = SUN_START && cfg.sunrise_outing_min != null ? Math.max(0, Math.ceil((sunMs - Number(cfg.sunrise_outing_min) * 60000 - dayStart) / (SLOT * 60000))) : sunSlot;
      const loOf = (n: number) => !SUN_START || noteBand.has(nodes[n].group) ? 0 : nodes[n].w >= 5 ? (nodes[n].once ? sunOuting : sunEarly) : sunSlot;

      // V per node per slot, W = best V over the visit window starting there.
      const V: (Uint8Array | null)[][] = nodes.map(() => new Array(nSlots).fill(null));
      const HP: (Uint8Array | null)[][] = nodes.map(() => new Array(nSlots).fill(null));
      for (const r of scores) {
        const ni = pos.get(r.stop_id); if (ni == null) continue;
        const ti = Math.round((r.ms - dayStart) / (SLOT * 60000));
        if (ti >= 0 && ti < nSlots) { V[ni][ti] = r.v; HP[ni][ti] = (r as any).h ?? null; }  // read only (W copies before merging)
      }
      // E4 / E7 whole-day weather (v92, run config runs): a visit is worth its best moment, and hidden / clear
      // spells persist (Teton winter: a hidden hour stays hidden ~90%, a clear one turns hidden ~10%), so a long
      // visit that starts under cloud has a real chance of a clear spell. Per member, the peaks' state is
      // followed slot by slot (it stays put with chance rho per 15 min, else is drawn fresh from that slot's
      // hidden chance) and the visit's value is the expected best moment. Before: the best slot's expected value.
      const RUNS = !!cfg.runs && !cfg.draft;
      const RHO = Math.pow(Math.max(0, Math.min(0.99, Number(cfg.runs_rho ?? 0.8))), 0.25);
      const runBest = (ni: number, start: number, len: number): Uint8Array | null => {
        const ts: number[] = [];
        for (let t = Math.max(start, loOf(ni)); t < Math.min(start + len, nSlots); t++) if (V[ni][t]) { if (!HP[ni][t]) return null; ts.push(t); }
        if (!ts.length) return null;
        const out = new Uint8Array(M);
        // v93 (speed): slots with the same hidden chance (one hour of a member) are one step, and a member
        // identical to the one before it (week plans stretch ~9 models to 51) is copied, not recomputed.
        for (let k = 0; k < M; k++) {
          if (k > 0 && ts.every(t => V[ni][t]![k] === V[ni][t]![k - 1] && HP[ni][t]![k] === HP[ni][t]![k - 1])) { out[k] = out[k - 1]; continue; }
          let vis: number[] = [], vp: number[] = [], hid: number[] = [], hp: number[] = [];
          let j = 0, prevT = -1;
          while (j < ts.length) {
            const t0 = ts[j], h0 = HP[ni][t0]![k], p = h0 / 250;
            let bmax = 0;
            while (j < ts.length && HP[ni][ts[j]]![k] === h0) { const v = V[ni][ts[j]]![k]; const b = Math.min(250, Math.round(v / (1 - 0.9 * p))); if (b > bmax) bmax = b; j++; }
            const c = Math.round(bmax * 0.1);
            if (prevT < 0) { vis = [bmax]; vp = [1 - p]; hid = [c]; hp = [p]; prevT = t0; continue; }
            const rho = Math.pow(RHO, t0 - prevT); prevT = t0;
            const p11 = rho + (1 - rho) * p, p01 = (1 - rho) * p;
            const nv = new Map<number, number>(), nh = new Map<number, number>();
            for (let q = 0; q < hid.length; q++) { const val = hid[q], pr = hp[q];
              nh.set(Math.max(val, c), (nh.get(Math.max(val, c)) ?? 0) + pr * p11); nv.set(Math.max(val, bmax), (nv.get(Math.max(val, bmax)) ?? 0) + pr * (1 - p11)); }
            for (let q = 0; q < vis.length; q++) { const val = vis[q], pr = vp[q];
              nh.set(Math.max(val, c), (nh.get(Math.max(val, c)) ?? 0) + pr * p01); nv.set(Math.max(val, bmax), (nv.get(Math.max(val, bmax)) ?? 0) + pr * (1 - p01)); }
            vis = [...nv.keys()]; vp = [...nv.values()]; hid = [...nh.keys()]; hp = [...nh.values()];
          }
          let e = 0; for (let q = 0; q < vis.length; q++) e += vis[q] * vp[q]; for (let q = 0; q < hid.length; q++) e += hid[q] * hp[q];
          out[k] = Math.max(0, Math.min(250, Math.round(e)));
        }
        return out;
      };
      const wCache = new Map<number, Uint8Array | null>();
      const W = (ni: number, start: number): Uint8Array | null => {
        if (start < 0 || start >= nSlots) return null;
        const key = ni * 10000 + start;
        if (wCache.has(key)) return wCache.get(key)!;
        const len = Math.ceil(durN(ni) / SLOT);
        if (RUNS) { const rb = runBest(ni, start, len); if (rb) { wCache.set(key, rb); return rb; } }
        let best: Uint8Array | null = null;
        for (let t = Math.max(start, loOf(ni)); t < Math.min(start + len, nSlots); t++) {
          const v = V[ni][t]; if (!v) continue;
          if (!best) best = Uint8Array.from(v); else for (let k = 0; k < M; k++) if (v[k] > best[k]) best[k] = v[k];
        }
        wCache.set(key, best);
        return best;
      };
      const wMean = (ni: number, start: number) => { const w = W(ni, start); if (!w) return -1; let s = 0; for (const x of w) s += x; return s / M; };
      const pGood = (ni: number, start: number) => { const w = W(ni, start); if (!w) return 0; let g = 0; for (const x of w) if (x >= GOOD) g++; return g / M; };
      // Before the window only GOD/S stops, and only when the forecast is good.
      // Pace test C (v80, run config chance_floor): an optional rated stop only where at least that share of
      // weather versions is good; required places (every-place rule) and bookings are exempt.
      const FLOOR = Number(cfg.chance_floor ?? 0);
      const VISIT_PRICE = Number(cfg.visit_price ?? 0);
      const floorOk = (ni: number, i: number) => !FLOOR || nodes[ni].w <= 0 || mustSet.has(ni) || pGood(ni, i) >= FLOOR;
      const startOk = (ni: number, i: number) => (i >= winLo || (nodes[ni].w >= 5 && i >= earlyLo && pGood(ni, i) >= SUNRISE_MIN_P)) && floorOk(ni, i);
      // The slot in a visit window with the best mean V: when to shoot.
      const peak = (ni: number, start: number) => {
        let bt = start, bs = -1;
        for (let t = Math.max(start, 0, loOf(ni)); t < Math.min(start + Math.ceil(durN(ni) / SLOT), nSlots); t++) {
          const v = V[ni][t]; if (!v) continue;
          let s = 0; for (const x of v) s += x;
          if (s > bs) { bs = s; bt = t; }
        }
        return bt;
      };
      // Peaks-out chance (30 Nov 2026, Phil: the card shows it first): mean of 1 - hidden over the members,
      // from the h the build keeps (live days); null when the build has none (fog / fine-under-cloud stops).
      const pk = (ni: number, t: number) => {
        const h = t >= 0 && t < nSlots ? HP[ni][t] : null; if (!h || !h.length) return null;
        let s = 0; for (const x of h) s += x;
        return 1 - s / h.length / 250;
      };
      const anchorSlot = anchors.map(a => Math.round((a.startMs - dayStart) / (SLOT * 60000)));
      // Tell T: a free stop's start slots under the day's notes: [lo, hi] (hi < lo = not today).
      // leave_after: no free stop before that time plus the drive from the morning's place; max_leg: no drive
      // to it or home from it longer than that (a wanted place is exempt); must {from, to}: the wanted place's band.
      const noteLo = R?.leaveAfter != null ? (zonedToUtc(day.date, R.leaveAfter, tz!) - dayStart) / 60000 : null;
      const noteBand = new Map<number, [number, number]>((R?.must ?? []).filter(m => m.lo != null || m.hi != null).map(m => [m.g, [
        m.lo != null ? Math.ceil((zonedToUtc(day.date, m.lo, tz!) - dayStart) / (SLOT * 60000)) : -Infinity,
        m.hi != null ? Math.floor((zonedToUtc(day.date, m.hi, tz!) - dayStart) / (SLOT * 60000)) : Infinity] as [number, number]]));
      // arrive_by: a visit there starts no later than that (whether or not the place is wanted).
      for (const [g, by] of R?.byG ?? []) { const b = noteBand.get(g) ?? [-Infinity, Infinity], hi = Math.floor((zonedToUtc(day.date, by, tz!) - dayStart) / (SLOT * 60000));
        noteBand.set(g, [b[0], Math.min(b[1], hi)]); }
      // max_stops: the stops that are not wanted places fill what the wanted ones leave (a wanted place always fits).
      const noteRoom = R?.maxStops != null ? Math.max(0, R.maxStops - R.must.length) : null;
      // Order: nothing after the day's last place, nothing before its first, and "a before b" never the other way round.
      const noteFull = (st: State, s: number) => {
        if (!R) return false;
        const g = nodes[s].group, fr = st.route.filter(v => !v.anchor);
        if (R.last != null && fr.some(v => nodes[v.n].group === R.last)) return true;
        if (R.first != null && g !== R.first && !fr.length) return true;
        if (R.before.some(([a, b]) => g === a && fr.some(v => nodes[v.n].group === b))) return true;
        return noteRoom != null && !R.keepG.has(g) && fr.filter(v => !R.keepG.has(nodes[v.n].group)).length >= noteRoom;
      };
      // optional: only where at least half the weather versions give a good shot (light-only days: no forecast to ask).
      const optOk = (s: number, i: number) => !R || !R.optG.has(nodes[s].group) || R.keepG.has(nodes[s].group) || day.light || pGood(s, i) >= 0.5;
      const noteDawn = R ? Math.ceil((civilDawn(day.date, mid.lat, mid.lng, tz!) - dayStart) / (SLOT * 60000)) : 0;
      // A note is about its calendar day. Where a plan's day reaches back before midnight (far north in early summer:
      // no civil night, so "first light" falls on the evening before; found by the Faroes random-note run, 11 Nov 2026),
      // free stops start no earlier than local midnight when that day or the day before has a note: "by 11:00" is not
      // met the night before, and a day off or a back-by time is not undone by the next day's plan starting at 10:45 PM.
      const Rprev = day.tripDate ? notesFor(dayBefore(day.tripDate)) : null;
      const noteMid = R || Rprev ? Math.ceil((zonedToUtc(day.date, 0, tz!) - dayStart) / (SLOT * 60000)) : -Infinity;
      const noteSlots = (s: number, drive: number, home: number): [number, number] => {
        if (!R) return [noteMid, Infinity];
        const want = R.keepG.has(nodes[s].group);
        if (R.maxLeg != null && !want && (drive > R.maxLeg || home > R.maxLeg)) return [1, 0];
        const b = noteBand.get(nodes[s].group);
        const lo = Math.max(noteMid, noteLo != null && Number.isFinite(D[H0][s]) ? Math.ceil((noteLo + D[H0][s]) / SLOT) : -Infinity, b ? b[0] : -Infinity);
        return [lo, b ? b[1] : Infinity];
      };

      const noteLen = new Map<string, number>(day.anchors.filter(a => a.label).map(a => [`${pos.get(a.id)}|${Math.round((a.startMs - dayStart) / (SLOT * 60000))}`, Math.ceil(a.dur / SLOT)] as [string, number]));
      const extend = (st: State, n: number, i: number, drive: number, anchor: boolean, lenOv?: number): State => {
        nExt++;
        // A busy block from a note lasts as long as the note says, not as long as the place's own visit.
        const len = lenOv || (anchor && noteLen.get(`${n}|${i}`)) || Math.ceil(durN(n) / SLOT);
        const w = nodes[n].w > 0 ? W(n, i) : null;
        const total = Float32Array.from(st.total);
        const groupBest = new Map(st.groupBest);
        if (w) {
          const g = nodes[n].group, prev = st.groupBest.get(g);
          for (let k = 0; k < M; k++) total[k] += nodes[n].w * gain(g, w[k], prev?.[k]) / 250;
          if (prev) { const nb = Uint8Array.from(prev); for (let k = 0; k < M; k++) if (w[k] > nb[k]) nb[k] = w[k]; groupBest.set(g, nb); }
          else groupBest.set(g, w);
        }
        const visited = Uint8Array.from(st.visited); visited[n] = 1;
        // Visited set as a 64-bit mask (two ints) for the dedupe key.
        const m0 = n < 32 ? (st.m0 | (1 << n)) >>> 0 : st.m0, m1 = n >= 32 ? (st.m1 | (1 << (n - 32))) >>> 0 : st.m1;
        const m = metric(total);
        const d = st.drive + drive, o = st.over + over(drive), mc = st.mc + (mustSet.has(n) ? 1 : 0);
        // Pace test B (v80, run config visit_price): each optional rated visit costs that many tier points.
        const nopt = (st.nopt ?? 0) + (nodes[n].w > 0 && !mustSet.has(n) && !anchor ? 1 : 0);
        // Tell T: a place a note wants counts once, whichever of its stops is visited.
        const nm = (st.nm ?? 0) + (R && R.mustG.has(nodes[n].group) && !st.route.some(v => nodes[v.n].group === nodes[n].group) ? 1 : 0);
        return {
          t: (i + len) * SLOT, loc: n, next: st.next + (anchor ? 1 : 0), visited, m0, m1, groupBest, total, drive: d, over: o, mc,
          route: [...st.route, { n, arrive: st.t + drive, start: i * SLOT, end: (i + len) * SLOT, drive, anchor, ...(lenOv ? { len: lenOv } : {}) }], nopt, nm,
          mean: m.mean, cvar: m.cvar, j: m.j - DRIVE_PENALTY * (d + D[n][H]) - LONG_LEG_PENALTY * (o + over(D[n][H])) + MUST_BONUS * mc - VISIT_PRICE * nopt + (nm ? NOTE_BONUS * nm : 0),
        };
      };

      const root: State = { t: 0, loc: H0, next: 0, visited: new Uint8Array(nodes.length), m0: 0, m1: 0, groupBest: new Map(),
        total: new Float32Array(M), route: [], drive: 0, over: 0, mc: 0,
        j: -DRIVE_PENALTY * D[H0][H] - LONG_LEG_PENALTY * over(D[H0][H]), mean: 0, cvar: 0 };
      let start = root;
      if (from) {
        for (const v of from.visits) start = extend(start, v.n, Math.round((v.startMs - dayStart) / (SLOT * 60000)), v.drive, v.anchor, v.len);
        start = { ...start, t: Math.max(start.t, (from.atMs - dayStart) / 60000) };
      }
      if (brute && search) {
        // B1 brute force (Phil, 3 Nov 2026: "every stop, time, weather at that given time,
        // light"): every free place in every order, every 15-min start slot, scored on all
        // weather versions (each slot's V already holds that moment's light, sun / cloud,
        // hidden peaks, rain and wind). Depth first, exact for the day's score j:
        //  - a later start of a visit is skipped only when an earlier allowed start is at least
        //    as good in every weather version (finishing sooner never hurts: one can wait);
        //  - a branch stops when even its best case cannot beat the best day found so far:
        //    per version, today's value plus the top gains of the places still open that could
        //    still fit (j is monotone in every version's total, drive costs only grow);
        //  - the best day found starts as the incumbent (T's day), so the result is never worse.
        // Stops (keeps the best found, capped = true) at the node cap or the time budget.
        const tb = performance.now(), budget = brute.budgetMs ?? 1200, cap = brute.cap ?? 3_000_000;
        const tgm = new Map<string, number[]>();
        for (const n of cand) { const k = nodes[n].together; if (k) tgm.set(k, [...(tgm.get(k) ?? []), n]); }
        const tgs = [...tgm.values()].filter(g => g.length > 1);
        const ok = (st: State) => st.next === anchors.length && st.t + D[st.loc][H] <= dayMin
          && tgs.every(g => g.every(n => st.visited[n]) || g.every(n => !st.visited[n]))
          && (!mustSet.size || st.mc === mustSet.size);
        // The most each node can add today, per version (its best slot, nothing else shot today).
        const G: (Float32Array | null)[] = nodes.map((nd, n) => {
          if (nd.w <= 0) return null;
          let g: Float32Array | null = null;
          for (let t = 0; t < nSlots; t++) {
            const v = V[n][t]; if (!v) continue;
            g ??= new Float32Array(M);
            for (let k = 0; k < M; k++) { const x = nd.w * gain(nd.group, v[k], undefined) / 250; if (x > g[k]) g[k] = x; }
          }
          return g;
        });
        const minDur = Math.max(SLOT, Math.min(...cand.map(n => durN(n))));
        // Start slots of a visit from i0 on that no earlier allowed start beats in every version.
        const slotCache = new Map<number, number[]>();
        const slotsFrom = (s: number, i0: number) => {
          const key = s * 10000 + i0;
          let r = slotCache.get(key);
          if (!r) {
            r = []; const kept: Uint8Array[] = [];
            for (let i = Math.max(0, i0); i < nSlots; i++) {
              const w = W(s, i); if (!w || !startOk(s, i)) continue;
              if (kept.some(q => { for (let k = 0; k < M; k++) if (w[k] > q[k]) return false; return true; })) continue;
              kept.push(w); r.push(i);
            }
            slotCache.set(key, r);
          }
          return r;
        };
        const col = new Float32Array(cand.length + 1);
        const bound = (st: State) => {
          const u = Float32Array.from(st.total);
          for (let a = st.next; a < anchors.length; a++) { const g = G[anchors[a].n]; if (g) for (let k = 0; k < M; k++) u[k] += g[k]; }
          const open = cand.filter(n => !st.visited[n] && G[n]);
          const K = Math.min(open.length, Math.max(0, Math.floor((winMin - st.t) / minDur)));
          if (K > 0) for (let k = 0; k < M; k++) {
            const c = col.subarray(0, open.length);
            for (let q = 0; q < open.length; q++) c[q] = G[open[q]]![k];
            c.sort();
            for (let q = open.length - K; q < open.length; q++) u[k] += c[q];
          }
          return metric(u).j - DRIVE_PENALTY * st.drive - LONG_LEG_PENALTY * st.over + MUST_BONUS * mustSet.size;
        };
        const inc = brute.inc && ok(brute.inc) ? brute.inc : null;
        let bestSt: State | null = inc, bestJ = inc ? inc.j : -Infinity, tried = 0, stopped = false;
        const dfs = (st: State) => {
          if (stopped) return;
          tried++;
          if (tried > cap || ((tried & 1023) === 0 && performance.now() - tb > budget)) { stopped = true; return; }
          if (ok(st) && st.j > bestJ + 1e-9) { bestSt = st; bestJ = st.j; }
          if (bound(st) <= bestJ + 1e-9) return;
          const kids: State[] = [];
          const nextA = st.next < anchors.length ? anchors[st.next] : null;
          const nextSlot = nextA ? anchorSlot[st.next] : Infinity;
          if (nextA) {
            const drive = D[st.loc][nextA.n];
            const afterBooking = st.next > 0 && st.route.length > 0 && st.route[st.route.length - 1].anchor;
            if (Number.isFinite(drive) && (st.t + drive <= nextSlot * SLOT || afterBooking)) kids.push(extend(st, nextA.n, nextSlot, drive, true));
          }
          for (const s of cand) {
            if (st.visited[s]) continue;
            const drive = D[st.loc][s], home = D[s][H];
            if (!Number.isFinite(drive) || !Number.isFinite(home)) continue;
            const len = Math.ceil(durN(s) / SLOT);
            const isGear = gear.has(nodes[s].id);
            const nS = noteSlots(s, drive, home);
            if (noteFull(st, s)) continue;
            const i0 = Math.max(Math.ceil((st.t + drive) / SLOT), nodes[s].w >= 5 ? earlyLo : winLo, isGear ? gearLo : 0, nS[0], loOf(s));
            let iMax = Math.min(Math.min(Math.floor((winMin - home) / SLOT), Math.floor(darkFor(home) / SLOT)) - len, nS[1]);
            if (isGear) iMax = Math.min(iMax, Math.floor(gearHiMin / SLOT) - len);
            if (nextA) {
              const toA = D[s][nextA.n]; if (!Number.isFinite(toA)) continue;
              iMax = Math.min(iMax, Math.floor((nextSlot * SLOT - toA) / SLOT) - len);
            }
            if (i0 > iMax) continue;
            for (const i of slotsFrom(s, i0)) { if (i > iMax) break; kids.push(extend(st, s, i, drive, false)); }
          }
          kids.sort((a, b) => b.j - a.j);
          for (const c of kids) { if (stopped) return; dfs(c); }
        };
        dfs(start);
        const bs = bestSt as State | null;
        return { date: day.date, tripDate: day.tripDate, light: day.light, start: H0, end: H, dayStart, nSlots, routes: bs ? [bs] : [],
                 anchors: anchors.length, ms: Math.round(performance.now() - td0), winLo, winHi, W, peak, pk,
                 extends: nExt, capped: stopped, brute: { tried, capped: stopped, from_inc: !!bs && bs === inc } };
      }
      let pool: State[] = [];
      let beam: State[] = search ? [start] : [];
      while (beam.length) {
        const children = new Map<string, State>();
        const front = new Map<string, State[]>();  // exact: per key, states no other beats on both time and score
        const keep = (c: State, tag = '') => {
          const key = (nodes.length <= 64 ? `${c.m0},${c.m1},${c.loc}` : `${c.visited.join('')}|${c.loc}`) + tag;
          if (exact) {
            const f = front.get(key) ?? [];
            if (f.some(s => s.t <= c.t && s.j >= c.j)) return;
            front.set(key, [...f.filter(s => !(c.t <= s.t && c.j >= s.j)), c]);
            return;
          }
          const have = children.get(key);
          if (!have || have.j < c.j || (have.j === c.j && have.t > c.t)) children.set(key, c);
        };
        for (const st of beam) {
          if (exact && nExt > exactCap) { capped = true; break; }
          const nextA = st.next < anchors.length ? anchors[st.next] : null;
          const nextSlot = nextA ? anchorSlot[st.next] : Infinity;
          // The next booking, at its fixed time.
          if (nextA) {
            const drive = D[st.loc][nextA.n];
            // Back-to-back bookings keep the itinerary's times (30 Oct 2026: a ferry stop's length
            // already holds the crossing, which the drive table adds again).
            const afterBooking = st.next > 0 && st.route.length > 0 && st.route[st.route.length - 1].anchor;
            if (Number.isFinite(drive) && (st.t + drive <= nextSlot * SLOT || afterBooking)) keep(extend(st, nextA.n, nextSlot, drive, true));
          }
          // A free stop, if it still leaves time for the next booking (or the night's hotel).
          for (const s of cand) {
            if (st.visited[s]) continue;
            const drive = D[st.loc][s], home = D[s][H];
            if (!Number.isFinite(drive) || !Number.isFinite(home)) continue;
            const len = Math.ceil(durN(s) / SLOT);
            const isGear = gear.has(nodes[s].id);
            const nS = noteSlots(s, drive, home);
            if (noteFull(st, s)) continue;
            const i0 = Math.max(Math.ceil((st.t + drive) / SLOT), nodes[s].w >= 5 ? earlyLo : winLo, isGear ? gearLo : 0, nS[0], loOf(s));
            let iMax = Math.min(Math.min(Math.floor((winMin - home) / SLOT), Math.floor(darkFor(home) / SLOT)) - len, nS[1]);
            if (isGear) iMax = Math.min(iMax, Math.floor(gearHiMin / SLOT) - len);
            if (nextA) {
              const toA = D[s][nextA.n]; if (!Number.isFinite(toA)) continue;
              iMax = Math.min(iMax, Math.floor((nextSlot * SLOT - toA) / SLOT) - len);
            }
            if (i0 > iMax) continue;
            const opts = new Set<number>([i0]);
            if (exact) for (let i = i0 + 1; i <= Math.min(iMax, nSlots - 1); i++) opts.add(i);
            let bWait = -1, bWaitI = -1, bDay = -1, bDayI = -1;
            for (let i = i0; i <= Math.min(iMax, nSlots - 1); i++) {
              if (i < winLo && !startOk(s, i)) continue;
              const m = wMean(s, i);
              if (m > bDay) { bDay = m; bDayI = i; }
              if (i <= i0 + MAX_WAIT_SLOTS && m > bWait) { bWait = m; bWaitI = i; }
            }
            if (bWaitI >= 0) opts.add(bWaitI);
            if (bDayI >= 0) opts.add(bDayI);
            // Tell T: a place a note wants is planned even where the day has no score for it (worth nothing then).
            const wantS = !!R && R.keepG.has(nodes[s].group);
            // Its earliest start is kept beside its best one (one state per stops + place otherwise): a wanted pair
            // whose best moments clash still fits with one of them early.
            let firstS = true;
            for (const i of [...opts].sort((a, b) => a - b)) if ((W(s, i) ? startOk(s, i) : (wantS && i >= Math.max(winLo, noteDawn))) && optOk(s, i)) {
              keep(extend(st, s, i, drive, false), wantS && firstS ? '|e' : '');
              firstS = false;
            }
          }
        }
        beam = exact ? [...front.values()].flat() : [...children.values()].sort((a, b) => b.j - a.j).slice(0, BEAM);
        // Only routes that made every booking are plans.
        pool.push(...beam.filter(st => st.next === anchors.length && st.t + D[st.loc][H] <= dayMin));
      }
      if (start.next === anchors.length) pool.push(start);
      // Keep together: all of a group or none of it.
      const groups = new Map<string, number[]>();
      for (const n of cand) { const k = nodes[n].together; if (k) groups.set(k, [...(groups.get(k) ?? []), n]); }
      const split = [...groups.values()].filter(g => g.length > 1);
      // Tell T: when the beam did not fit every wanted place, the exact search over just them (with their
      // keep-together partners and the caller's required places) is tried; a day with more of them joins the pool.
      if (R?.must.length && search && !exact && !only) {
        const whole = (st: State) => split.every(g => g.every(n => st.visited[n]) || g.every(n => !st.visited[n]));
        const top = Math.max(-1, ...pool.filter(whole).map(st => st.nm ?? 0));
        if (top < R.must.length) {
          const wantN = cand.filter(n => R.mustG.has(nodes[n].group));
          const keys = new Set(wantN.map(n => nodes[n].together).filter(k => !!k));
          const E = [...new Set([...wantN, ...cand.filter(n => keys.has(nodes[n].together)), ...cand.filter(n => mustSet.has(n))])];
          if (E.length && E.length <= 10) {
            const cap0 = exactCap; exactCap = Math.min(exactCap, 60_000);
            const pe = planDay(day, scores, true, undefined, must, skip, from, E);
            exactCap = cap0;
            if (pe.routes.length && (pe.routes[0].nm ?? 0) > top) pool.push(...pe.routes.slice(0, 20));
          }
        }
      }
      if (split.length) pool = pool.filter(st => split.every(g => g.every(n => st.visited[n]) || g.every(n => !st.visited[n])));
      // Week plans: the routes that visit the most of the day's stops.
      if (only) {
        const seen = (st: State) => cand.filter(n => st.visited[n]).length;
        const most = Math.max(0, ...pool.map(seen));
        pool = pool.filter(st => seen(st) === most);
      }
      // first: when no day starts at that place, the day is planned without that rule (the check says so).
      if (R?.first != null && search && !exact && !only && !(from?.visits ?? []).some(v => !v.anchor)
          && !pool.some(st => { const f = st.route.find(v => !v.anchor); return !!f && nodes[f.n].group === R.first; }))
        return planDay({ ...day, notes: { ...R, first: null } }, scores, search, only, must, skip, from, exact, brute);
      // Tell T: the routes with the most places the notes want (all of them when they fit).
      if (R?.must.length && pool.length) { const top = Math.max(...pool.map(st => st.nm ?? 0)); pool = pool.filter(st => (st.nm ?? 0) === top); }
      // fm1: only routes with every required stop count.
      if (mustSet.size) pool = pool.filter(st => st.mc === mustSet.size);
      pool.sort((a, b) => b.j - a.j);
      return { date: day.date, tripDate: day.tripDate, light: day.light, start: H0, end: H, dayStart, nSlots, routes: pool,
               anchors: anchors.length, ms: Math.round(performance.now() - td0), winLo, winHi, W, peak, pk,
               ...(exact ? { extends: nExt, capped } : {}) };
    };

    const iso = (p: DayPlan, min: number) => new Date(p.dayStart + min * 60000).toISOString();
    // Chance for a visit starting at a slot: mean V and share of members
    // with a good shot (best moment of the visit), and when that moment is.
    // chance (T2, 3 Nov 2026, Phil: "make sure 70% means 70%"): p_good is the share of the
    // 6-8 forecasts with a good shot, so it moves in steps of 17% and said 0% for visits that came
    // good 7-23% of the time. chance = the calibrated odds of a good shot (truth V >= 0.6) from
    // the visit's mean value: logistic fit on T's bench visits (solver_t_calib, refit by
    // solver_t_fit_calib(); held-out Brier Teton 0.094 vs 0.128 for p_good, Faroes 0.158 vs 0.218).
    const calOf = (v: number) => calChance(CAL, v);
    const chance = (p: DayPlan, n: number, slot: number) => {
      if (nodes[n].w <= 0) return null;
      const w = p.W(n, slot); if (!w) return null;
      let s = 0, g = 0;
      for (const x of w) { s += x; if (x >= GOOD) g++; }
      const value = s / w.length / 250;
      return { value: r2(value), p_good: r2(g / w.length), chance: r2(calOf(value)),
               n_fc: p.light ? null : w.length, n_good: p.light ? null : g, peak_at: iso(p, p.peak(n, slot) * SLOT),
               ...(() => { const q = p.light ? null : p.pk?.(n, p.peak(n, slot)); return q == null ? {} : { peaks: r2(q) }; })() };
    };
    // reason (T2): one short line per visit for the app, in plain words, from what the plan used.
    const localMin = (ms: number, date: string) => (ms - zonedToUtc(date, 0, tz)) / 60000;
    const reasonOf = (p: DayPlan, v: Visit, c: ReturnType<typeof chance>) => {
      const peakMs = c ? Date.parse(c.peak_at) : 0;
      return reasonText({ anchor: v.anchor, rated: !!c, lightOnly: p.light, nGood: c?.n_good ?? null, nFc: c?.n_fc ?? null,
        peakMinutes: c ? localMin(peakMs, p.date) : 0, peakAlt: c ? sunAlt(mid.lat, mid.lng, peakMs) : 0,
        waitMin: v.start - v.arrive, once: nodes[v.n].once });
    };
    const visitsOf = (p: DayPlan, st: State) => st.route.map(v => {
      const c = chance(p, v.n, Math.round(v.start / SLOT));
      return {
        date: p.date, trip_date: p.tripDate, stop_id: nodes[v.n].id, name: nodes[v.n].name, booked: v.anchor,
        ...(v.anchor && busyLabel.has(`${p.date}|${nodes[v.n].id}|${p.dayStart + v.start * 60000}`) ? { name: busyLabel.get(`${p.date}|${nodes[v.n].id}|${p.dayStart + v.start * 60000}`), note: true } : {}),
        arrive: iso(p, v.arrive), start: iso(p, v.start), end: iso(p, v.end),
        wait_min: Math.round(v.start - v.arrive), drive_min: Math.round(v.drive),
        ...c, why: reasonOf(p, v, c),
      };
    });
    // Expected good shots (T2): the sum of the calibrated chances, a subject counted once (its best
    // visit), for every rated place and for the top tiers (S and GOD) alone.
    const goodShots = (vs: any[]) => goodShotsOf(vs.map(x => {
      const n0 = pos.get(x.stop_id), t = tierOf.get(x.stop_id);
      return { chance: x.chance, key: n0 == null ? null : String(nodes[n0].group), top: t === 'S' || t === 'GOD' };
    }));

    // Tell T: did a day's plan follow its notes? Read from the plan's visits as stored (what the app shows), so the
    // same check proves the bench runs and reports on live plans: stats.notes = { rules, broken: [plain words] }.
    let lastChance: { name: string; ids: string[] }[] = [];  // set by the every-place planner: places whose last day is tomorrow
    const noteCheck = (d: typeof days[number], vs: any[]) => {
      const R = d.notes; if (!R) return null;
      const broken: string[] = [];
      const loc = (iso: string) => localMin(Date.parse(iso), d.date);
      const clock = (m: number) => `${Math.floor(m / 60)}:${String(Math.round(m % 60)).padStart(2, '0')}`;
      const H0 = pos.get(d.startId!)!, H = pos.get(d.endId!)!;
      const D = R.slow ? slowD(R.slow) : D0;
      const free = vs.filter(v => !v.booked), nOf = (v: any) => pos.get(v.stop_id)!;
      const gOf = (v: any) => nodes[nOf(v)].group, at = (g: number) => free.findIndex(v => gOf(v) === g);
      if (R.first != null && free.length && gOf(free[0]) !== R.first) broken.push(`the day does not start at ${R.must.find(m => m.g === R.first)?.name ?? 'the place asked'}`);
      if (R.last != null && at(R.last) >= 0 && gOf(free[free.length - 1]) !== R.last) broken.push(`the day does not end at ${R.must.find(m => m.g === R.last)?.name ?? 'the place asked'}`);
      for (const [a, b] of R.before) if (at(a) >= 0 && at(b) >= 0 && at(a) > at(b)) broken.push(`${free[at(b)].name} comes before ${free[at(a)].name}`);
      const wanted = (v: any) => R.keepG.has(nodes[nOf(v)].group);
      for (const v of free) {
        const n = nOf(v), home = D[n][H], len = (Date.parse(v.end) - Date.parse(v.start)) / 60000;
        if (R.backBy != null && loc(v.end) + home > R.backBy + 0.5) broken.push(`${v.name} gets back at ${clock(loc(v.end) + home)}, after ${clock(R.backBy)}`);
        if (R.leaveAfter != null && loc(v.start) - D[H0][n] < R.leaveAfter - 0.5) broken.push(`${v.name} at ${clock(loc(v.start))} means leaving before ${clock(R.leaveAfter)}`);
        if (R.off && !wanted(v)) broken.push(`${v.name} is planned on a day off`);
        if (R.noGear && gear.has(v.stop_id) && !wanted(v)) broken.push(`${v.name} needs the rental gear`);
        if (R.minW != null && nodes[n].w < R.minW && !wanted(v)) broken.push(`${v.name} is not one of the top spots`);
        if (R.byG.has(nodes[n].group) && loc(v.start) > R.byG.get(nodes[n].group)! + 0.5) broken.push(`${v.name} starts at ${clock(loc(v.start))}, after ${clock(R.byG.get(nodes[n].group)!)}`);
        if (R.skipG.has(nodes[n].group)) broken.push(`${v.name} is planned but the note skips it`);
        if (R.maxVisit != null && len > R.maxVisit + 0.5 && !wanted(v)) broken.push(`${v.name} is ${Math.round(len)} min, over ${R.maxVisit}`);
        if (R.maxLeg != null && !wanted(v) && (v.drive_min > R.maxLeg + 0.5 || home > R.maxLeg + 0.5)) broken.push(`${v.name} is a ${Math.round(Math.max(v.drive_min, home))} min drive, over ${R.maxLeg}`);
        if (R.stay.has(n) && Math.abs(len - Math.ceil(R.stay.get(n)! / SLOT) * SLOT) > 0.5) broken.push(`${v.name} is ${Math.round(len)} min, not ${R.stay.get(n)}`);
      }
      if (R.maxStops != null && free.filter(v => !wanted(v)).length > Math.max(0, R.maxStops - R.must.length)) broken.push(`${free.length} stops, over ${R.maxStops}`);
      for (const m of R.must) {
        const hit = vs.filter(v => nodes[nOf(v)].group === m.g);
        if (!hit.length) {
          // Say why where the reason is plain: the place needs the rental gear and the day has it only part of the time.
          const gF = cfg.gear?.from as { date: string; time: string } | undefined, gT = cfg.gear?.to as { date: string; time: string } | undefined;
          const gd = d.tripDate ?? d.date, needs = nodes.some(x => x.group === m.g && gear.has(x.id)) && !nodes.some(x => x.group === m.g && x.w > 0 && !gear.has(x.id));
          const c12 = (t: string) => { const [h, mi] = t.split(':').map(Number); return `${((h + 11) % 12) + 1}:${String(mi).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`; };
          const why = !needs ? '' : gF && gd < gF.date ? ' (it needs the rental gear, which you do not have yet that day)' : gT && gd > gT.date ? ' (it needs the rental gear, which is back at the shop by then)'
            : gF && gd === gF.date ? ` (it needs the rental gear, which you only have from ${c12(gF.time)} that day)` : gT && gd === gT.date ? ` (it needs the rental gear, which goes back by ${c12(gT.time)} that day)` : '';
          broken.push(`${m.name} did not fit${why}`);
        }
        else if (!hit.some(v => v.booked || ((m.lo == null || loc(v.start) >= m.lo - 0.5) && (m.hi == null || loc(v.start) <= m.hi + 0.5)))) broken.push(`${m.name} is not at the time asked`);
      }
      for (const a of d.anchors.filter(a => a.label)) {
        const hit = vs.find(v => v.booked && v.stop_id === a.id && Math.abs(Date.parse(v.start) - a.startMs) < 60000);
        if (!hit) broken.push(`${a.label} is not on the plan`);
        else if (Math.abs((Date.parse(hit.end) - Date.parse(hit.start)) / 60000 - Math.ceil(a.dur / SLOT) * SLOT) > 0.5) broken.push(`${a.label} is not the length asked`);
      }
      // Places with no day left after this one that the plan leaves out (the cost of the day's notes, or of the day).
      const lost = lastChance.filter(u => !vs.some(v => u.ids.includes(v.stop_id))).map(u => u.name);
      return { rules: R.n, broken, ...(lost.length ? { lost } : {}) };
    };

    // Value of a route against the truth (plan `tp`, one member): tier x truth
    // V at the visit, a subject counted once (only its improvement over what
    // is already shot), as the planner counts.
    const truthAt = (tp: DayPlan, v: { n: number; startMs: number }) =>
      tp.W(v.n, Math.round((v.startMs - tp.dayStart) / (SLOT * 60000)))?.[0] ?? 0;
    const evalVisits = (tp: DayPlan, visits: { n: number; startMs: number }[]) => {
      const best = new Map<number, number>();
      let total = 0;
      for (const v of visits) {
        if (nodes[v.n].ws <= 0) continue;
        const w = truthAt(tp, v);
        const g = nodes[v.n].group, prev = best.get(g);
        total += nodes[v.n].ws * gain(g, w, prev) / 250;
        best.set(g, Math.max(prev ?? 0, w));
      }
      return total;
    };
    const routeOf = (p: DayPlan, st: State) => st.route.map(v => ({ n: v.n, startMs: p.dayStart + v.start * 60000 }));
    const r3 = (x: number) => Math.round(x * 1000) / 1000;
    // The trip day's own rated stops at their time_labels.
    const ownOf = (d: typeof days[number]) => d.own.map(s => ({ s, n: pos.get(s.id), min: labelMinutes(s.time_label) }))
      .filter(o => o.n != null && o.min != null);

    // Several days together (copied from solver-plan): each day's top routes,
    // a subject counted once at its best day per member, >= 6 h rest between
    // back at the hotel and leaving again, at most 3 combos per backbone.
    const combineBest = (planned: DayPlan[]): State[] | null => {
      if (planned.some(p => !p.routes.length)) return null;
      if (planned.length === 1) return [planned[0].routes[0]];
      const M = planned[0].routes[0].total.length;
      const totalOf = (groups: Map<number, Uint8Array>) => {
        const t = new Float32Array(M);
        for (const [g, w] of groups) { const wt = groupW.get(g) ?? 0; for (let k = 0; k < M; k++) t[k] += wt * gain(g, w[k], undefined) / 250; }
        return t;
      };
      const mergeInto = (groups: Map<number, Uint8Array>, add: Map<number, Uint8Array>) => {
        for (const [g, w] of add) {
          const prev = groups.get(g);
          if (!prev) groups.set(g, w);
          else { const nb = Uint8Array.from(prev); for (let k = 0; k < M; k++) if (w[k] > nb[k]) nb[k] = w[k]; groups.set(g, nb); }
        }
      };
      type Combo = { picks: State[]; groups: Map<number, Uint8Array>; drive: number; over: number; j: number; back: number | null; date: string | null };
      const homeLeg = (st: State, p: DayPlan) => D[st.loc][p.end];
      const departMs = (p: DayPlan, st: State) => st.route.length ? p.dayStart + (st.route[0].start - st.route[0].drive) * 60000 : null;
      const backMs = (p: DayPlan, st: State) => st.route.length ? p.dayStart + (st.t + homeLeg(st, p)) * 60000 : null;
      const backbone = (st: State) => [...st.groupBest.keys()].filter(g => (groupW.get(g) ?? 0) >= 5).sort((a, b) => a - b).join('.');
      const dayPool = (routes: State[]) => {
        const seen = new Map<string, number>(), out: State[] = [];
        for (const st of routes) {
          const key = backbone(st), n = seen.get(key) ?? 0;
          if (n >= 4) continue;
          seen.set(key, n + 1); out.push(st);
          if (out.length >= DAY_POOL) break;
        }
        return out;
      };
      let combos: Combo[] = [{ picks: [], groups: new Map(), drive: 0, over: 0, j: 0, back: null, date: null }];
      for (const p of planned) {
        const pool = dayPool(p.routes);
        const day = p.tripDate ?? p.date;
        const combine = (rest: boolean) => {
          const out: Combo[] = [];
          for (const c of combos) for (const st of pool) {
            const dep = departMs(p, st);
            if (rest && c.back != null && dep != null && c.date === dayBefore(day) && dep - c.back < REST_HOURS * 3600000) continue;
            const groups = new Map(c.groups);
            mergeInto(groups, st.groupBest);
            const m = metric(totalOf(groups));
            const drive = c.drive + st.drive + homeLeg(st, p), o = c.over + st.over + over(homeLeg(st, p));
            out.push({ picks: [...c.picks, st], groups, drive, over: o, j: m.j - DRIVE_PENALTY * drive - LONG_LEG_PENALTY * o, back: backMs(p, st), date: day });
          }
          return out;
        };
        let next = combine(true);
        if (!next.length) next = combine(false);
        next.sort((a, b) => b.j - a.j);
        const perBackbone = new Map<string, number>();
        combos = [];
        for (const c of next) {
          const key = c.picks.map(backbone).join('|'), n = perBackbone.get(key) ?? 0;
          if (n >= 3) continue;
          perBackbone.set(key, n + 1);
          combos.push(c);
          if (combos.length >= MULTI_BEAM) break;
        }
      }
      return combos.length ? combos[0].picks : null;
    };

    if (run) {
      // ---- One plan's night of a whole-trip run ----
      const kind: string = body.kind;
      const tKs = performance.now();
      const { data: ks } = await db.from('replay_run_state').select('night, state, sets, note').eq('run_id', runId).eq('kind', kind).single();
      tWait += performance.now() - tKs;
      if (!ks) return json({ ok: false, error: 'no state for this plan' }, 404);
      const n: number = body.rescore || body.now || body.tool ? Number(body.night) : run.night;
      if (body.rescore) {
        // Live: score a night already planned against the truth that has come in since.
        if (!trSc[0].length) return json({ ok: false, error: 'no truth yet' }, 404);
        const tN = planDay({ ...days[0], light: false }, trSc[0], false);
        const { data: rd } = await db.from('replay_run_days').select('visits').eq('run_id', runId).eq('night', n).eq('kind', kind).single();
        if (!rd) return json({ ok: false, error: 'night not planned' }, 404);
        const vs = ((rd.visits ?? []) as any[]).filter(v => pos.has(v.stop_id) && v.start);
        const visits = vs.map(v => ({ n: pos.get(v.stop_id)!, startMs: Date.parse(v.start) }));
        const realized = r3(evalVisits(tN, visits));
        const scored = ((rd.visits ?? []) as any[]).map(v => pos.has(v.stop_id) && v.start ? { ...v, truth: r2(truthAt(tN, { n: pos.get(v.stop_id)!, startMs: Date.parse(v.start) }) / 250) } : v);
        await db.from('replay_run_days').update({ realized, visits: scored }).eq('run_id', runId).eq('night', n).eq('kind', kind);
        return json({ ok: true, rescored: true, run_id: runId, kind, night: n, realized });
      }
      if (body.tool) {
        // Tool mode (v81, worksheet G1, 6 Nov 2026): Claude plans one past night with the solver as a tool.
        // Read only, never saves. Nothing shot before (groupBase empty), so Claude's plan and T's are
        // graded on the same footing. ops: context | solve {must, skip} | score {visits} | grade {visits}.
        groupBase = new Map();
        const op = String(body.tool), fc = fcSc[0];
        if (!fc.length) return json({ ok: false, error: 'no forecast build for this night' }, 404);
        const p = planDay({ ...days[0], light: false }, fc, false);
        const slotOf = (ms: number) => Math.round((ms - p.dayStart) / (SLOT * 60000));
        const clock = (ms: number) => new Date(ms).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: tz });
        const ratedN = nodes.map((_, i) => i).filter(i => nodes[i].w > 0);
        const nOf = (id: string) => pos.get(id);
        const visitsIn = (vs: any[]) => (vs ?? []).map(v => ({ n: nOf(String(v.stop_id)), startMs: Date.parse(String(v.start)) }))
          .filter(v => v.n != null && Number.isFinite(v.startMs)).sort((a, b) => a.startMs - b.startMs) as { n: number; startMs: number }[];
        const valueOf = (vs: { n: number; startMs: number }[]) => {
          const M = fc[0].v.length, total = new Float32Array(M), best = new Map<number, Uint8Array>();
          const per = vs.map(v => {
            const slot = slotOf(v.startMs), w = nodes[v.n].w > 0 ? p.W(v.n, slot) : null;
            if (w) {
              const g = nodes[v.n].group, prev = best.get(g);
              for (let k = 0; k < M; k++) total[k] += nodes[v.n].w * gain(g, w[k], prev?.[k]) / 250;
              best.set(g, prev ? Uint8Array.from(prev, (x, k) => Math.max(x, w[k])) : w);
            }
            const c = chance(p, v.n, slot);
            return { stop_id: nodes[v.n].id, name: nodes[v.n].name, start: clock(v.startMs), p_good: c?.p_good ?? null, value: c?.value ?? null };
          });
          const m = metric(total);
          return { mean: r3(m.mean), bad_day: r3(m.cvar), score: r3(m.j), visits: per };
        };
        if (op === 'context') {
          const hours: number[] = [];
          for (let sl = p.winLo; sl <= p.winHi; sl += 4) hours.push(sl);
          return json({ ok: true, date: days[0].date, trip_date: days[0].tripDate, tz,
            start_place: nodes[p.start].name, end_place: nodes[p.end].name,
            window: { from: clock(p.dayStart + p.winLo * SLOT * 60000), to: clock(p.dayStart + p.winHi * SLOT * 60000),
                      sunrise: clock(sunrise(days[0].date, mid.lat, mid.lng, tz)), dark: clock(civilDusk(days[0].date, mid.lat, mid.lng, tz)) },
            tier_points: TIER_W,
            stops: ratedN.map(n => ({ stop_id: nodes[n].id, name: nodes[n].name, tier: tierOf.get(nodes[n].id) ?? null, minutes: nodes[n].dur,
              once_only: nodes[n].once, together: nodes[n].together,
              drive_from_start: Math.round(D[p.start][n]), drive_to_end: Math.round(D[n][p.end]),
              hourly: hours.map(sl => { const c = chance(p, n, sl); return [clock(p.dayStart + sl * SLOT * 60000), c ? Math.round(c.p_good * 100) : null]; }) })),
            drive_minutes: Object.fromEntries(ratedN.map(a => [nodes[a].id, Object.fromEntries(ratedN.filter(b => b !== a).map(b => [nodes[b].id, Math.round(D[a][b])]))])) });
        }
        if (op === 'solve') {
          const must = (body.must ?? []).map((id: string) => nOf(id)).filter((x: any) => x != null) as number[];
          const skipS = new Set<number>((body.skip ?? []).map((id: string) => nOf(id)).filter((x: any) => x != null));
          let r = planDay({ ...days[0], light: false }, fc, true, undefined, must, skipS);
          // polish (v85, grading only): the exact search T runs on its night plan, over the plan's places, the
          // required ones and the next best by forecast up to 7, kept when it scores higher.
          if (body.polish && r.routes[0]) {
            const E = new Set<number>([...r.routes[0].route.filter(v => nodes[v.n].free).map(v => v.n), ...must]);
            const mean = (x: number) => { let b = 0; for (let sl = p.winLo; sl <= p.winHi; sl++) { const w = p.W(x, sl); if (w) { let t = 0; for (const y of w) t += y; b = Math.max(b, t / w.length); } } return b * nodes[x].w; };
            for (const x of freeNodes.filter(x => !E.has(x) && !skipS.has(x)).sort((a, b) => mean(b) - mean(a))) { if (E.size >= 7) break; E.add(x); }
            if (E.size <= 9) {
              exactCap = 250_000;
              const pe = planDay({ ...days[0], light: false }, fc, true, undefined, must, skipS, undefined, [...E]);
              exactCap = EXACT_MAX_EXTENDS;
              if (pe.routes[0] && pe.routes[0].j > r.routes[0].j + 1e-6) r = pe;
            }
          }
          return json({ ok: true, plans: r.routes.slice(0, 3).map(st => ({
            ...valueOf(st.route.map(v => ({ n: v.n, startMs: p.dayStart + v.start * 60000 }))),
            stops: st.route.map(v => ({ stop_id: nodes[v.n].id, name: nodes[v.n].name, start_iso: new Date(p.dayStart + v.start * 60000).toISOString(),
              start: clock(p.dayStart + v.start * 60000), end: clock(p.dayStart + v.end * 60000), drive_min: Math.round(v.drive) })),
            back: clock(p.dayStart + (st.t + D[st.loc][p.end]) * 60000) })) });
        }
        if (op === 'score') {
          const vs = visitsIn(body.visits);
          const problems: string[] = [];
          let loc = p.start, free = p.dayStart + p.winLo * SLOT * 60000, last = 0;
          for (const v of vs) {
            const arrive = free + D[loc][v.n] * 60000;
            if (v.startMs + 60000 < arrive) problems.push(`${nodes[v.n].name}: arrives ${Math.round((arrive - v.startMs) / 60000)} min after its start time`);
            const end = v.startMs + nodes[v.n].dur * 60000;
            if (end > civilDusk(days[0].date, mid.lat, mid.lng, tz) && nodes[v.n].w > 0) problems.push(`${nodes[v.n].name}: runs past dark`);
            free = Math.max(end, arrive + nodes[v.n].dur * 60000); loc = v.n; last = free;
          }
          const back = (last || free) + D[loc][p.end] * 60000;
          return json({ ok: true, ...valueOf(vs), back: clock(back), problems });
        }
        if (op === 'stop_detail') {
          // Every weather version's value for one place in 15-min steps (0-100), with the light and sun height.
          const n0 = nOf(String(body.stop_id));
          if (n0 == null) return json({ ok: false, error: 'unknown stop_id' }, 400);
          const vid = (rated.find(r => r.stop_id === nodes[n0].id) as any)?.star_vantage_id;
          const { data: lc } = vid ? await db.from('solver_light_cache').select('slot_at, light, sun_alt')
            .eq('vantage_id', vid).eq('local_date', days[0].date).order('slot_at') : { data: [] as any[] };
          const lightAt = new Map((lc ?? []).map((r: any) => [Date.parse(r.slot_at), r]));
          const raw: any[] = fcB[0] ? await scoresOf(fcB[0].id) : fc;  // the models' own values, not stretched to 51
          const rows = raw.filter((r: any) => r.stop_id === nodes[n0].id).sort((a: any, b: any) => a.ms - b.ms);
          return json({ ok: true, name: nodes[n0].name, minutes: nodes[n0].dur, versions: raw[0]?.v.length ?? 0,
            note: 'Each number is one weather model\'s value for a shot at that time (100 = peaks out in the light wanted, 0 = hidden or rained out); a visit counts its best moment.',
            slots: rows.map((r: any) => { const l: any = lightAt.get(r.ms);
              return { t: clock(r.ms), light: l?.light ?? null, sun: l ? Math.round(l.sun_alt) : null, v: Array.from(r.v as Uint8Array, x => Math.round(x / 2.5)) }; }) });
        }
        if (op === 'weather_detail') {
          // Each weather model's cloud cover (%) and direct sun (W/m2) by hour at the trip's forecast point.
          const { data: pl } = await db.from('replay_places').select('fc_point').eq('trip_id', tripId).maybeSingle();
          const { data: wx } = pl ? await db.from('replay_wx_day').select('model, cloud, dr').eq('point_key', pl.fc_point).eq('day', days[0].date) : { data: [] as any[] };
          const hrs = Array.from({ length: 24 }, (_, h) => h);
          return json({ ok: true, point: pl?.fc_point ?? null, hours_utc: hrs,
            models: (wx ?? []).filter((m: any) => !/@[0-9]/.test(m.model)).map((m: any) => ({ model: m.model, cloud: m.cloud, sun: m.dr })) });
        }
        if (op === 'audit') {
          // Full rule check (v85): can these places be scheduled together under every solver rule (window, early
          // start, gear window, keep-together, dark, bookings)? The exact search must fit them all.
          const E = [...new Set(visitsIn(body.visits).map(v => v.n))].filter(n => nodes[n].free);
          if (E.length > 10) return json({ ok: true, checked: false, reason: 'too many places to check exactly' });
          exactCap = 400_000;
          const pe = planDay({ ...days[0], light: false }, fc, true, undefined, E, new Set<number>(), undefined, E);
          exactCap = EXACT_MAX_EXTENDS;
          const st = pe.routes.find(r => E.every(n => r.visited[n])) ?? null;
          return json({ ok: true, checked: true, feasible: !!st, capped: !!pe.capped,
            missing: st ? [] : E.filter(n => !(pe.routes[0]?.visited[n])).map(n => nodes[n].name) });
        }
        if (op === 'grade') {
          if (!trSc[0].length) return json({ ok: false, error: 'no truth for this night' }, 404);
          const tN = planDay({ ...days[0], light: false }, trSc[0], false);
          const vs = visitsIn(body.visits);
          return json({ ok: true, realized: r3(evalVisits(tN, vs)), visits: vs.map(v => ({ name: nodes[v.n].name, truth: r2(truthAt(tN, v) / 250) })) });
        }
        return json({ ok: false, error: `unknown tool ${op}` }, 400);
      }
      if (ks.night !== n && !body.now) {
        await db.from('replay_run_state').update({ status: 'idle', updated_at: new Date().toISOString() }).eq('run_id', runId).eq('kind', kind);
        return json({ ok: true, skipped: 'already planned', run_id: runId, kind, night: ks.night });
      }
      await mark('state');
      // What a plan has shot, by group (key: the group's first stop id). The app's plans (ticks):
      // the days already done count only through Phil's ticks, not through what T planned for
      // them; a week draft still counts its own earlier draft days (its state from night 0 on).
      const shotBefore: Record<string, number> = ticks && !draft && !walk ? {} : (ks.state ?? {});
      const keyOf = (g: number) => rated[g].stop_id;
      const groupOfKey = new Map(rated.map((r, i) => [r.stop_id, find(i)]));
      groupBase = new Map<number, number>(ticks ? tickBase : []);
      // walk: plans see only the marks; the truth of what was shot scores the points (truthBase).
      const truthBase = new Map<number, number>();
      for (const [k, v] of Object.entries(shotBefore)) {
        const g = groupOfKey.get(k); if (g == null) continue;
        if (walk) truthBase.set(g, Math.max(truthBase.get(g) ?? 0, v));
        else groupBase.set(g, Math.max(groupBase.get(g) ?? 0, v));
      }
      let walkStats: any = null;
      // What happened on the day being done (live: not known yet, scored later; what a
      // visit got is counted as the forecast's mean until then).
      const truthN = trSc[0].length ? planDay({ ...days[0], light: false }, trSc[0], false) : null;
      // sim_mean (v102, bench only): the one-pass test grades a draft's visits on the truth, but what it planned still
      // counts as shot at its expected value, as on a live draft (no truth then).
      const simMean = !!cfg.sim_mean && !cfg.publish;
      const fcN = truthN && !simMean ? null : planDay({ ...days[0], light: draftLight }, fcSc[0], false);
      const meanAt = (tp: DayPlan, v: { n: number; startMs: number }) => {
        const w = tp.W(v.n, Math.round((v.startMs - tp.dayStart) / (SLOT * 60000))); if (!w) return 0;
        let t = 0; for (const x of w) t += x; return t / w.length;
      };
      await mark('truth');
      let row: any;
      // Missed-stop test (run config miss_seed, v61, Phil 3 Nov 2026): on one night per week
      // (picked from the week's start date and the seed) the first planned S or GOD visit is
      // missed: it earns nothing and is not counted as shot or seen, so the planner has to fit
      // it in again later in the week. Bench only (needs the truth; never on published runs).
      let missNight = -1, missedNode: number | null = null;
      if (cfg.miss_seed != null && trSc[0].length && !cfg.publish) {
        let h = 0; for (const ch of `${run.start_date}|${cfg.miss_seed}`) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
        missNight = h % Math.max(1, run.nights);
      }
      const pickMissed = (route: { n: number }[]) => (missNight === n ? (route.find(v => nodes[v.n].w >= 5)?.n ?? null) : null);
      // Slow-drive test (run config slow_drive, v61): the day's route replayed with every drive
      // that much longer (1.25 = winter roads); each visit starts when it really could (never
      // before its plan) and is scored against the truth then. Stats only: the plan is unchanged.
      const slowOf = (vs: { n: number; startMs: number }[]) => {
        const mult = Number(cfg.slow_drive), H0 = pos.get(days[0].startId!);
        let prevEnd: number | null = null, prevN: number | null = H0 ?? null, late = 0, delay = 0;
        const out = [...vs].sort((a, b) => a.startMs - b.startMs).map(v => {
          const leg = prevN != null ? D[prevN][v.n] : 0, ok = Number.isFinite(leg);
          const earliest = prevEnd == null ? v.startMs + (ok ? leg * (mult - 1) * 60000 : 0) : prevEnd + (ok ? leg * mult * 60000 : 0);
          const s = Math.max(v.startMs, earliest);
          if (s > v.startMs + 60000) { late++; delay += (s - v.startMs) / 60000; }
          prevEnd = s + nodes[v.n].dur * 60000; prevN = v.n;
          return { n: v.n, startMs: s };
        });
        return { out, late, delay: Math.round(delay) };
      };
      const record = (visits0: { n: number; startMs: number }[], extra: any) => {
        const visits = missedNode == null ? visits0 : visits0.filter(v => v.n !== missedNode);
        const planBase = groupBase;
        if (walk) groupBase = truthBase;
        const realized = truthN ? evalVisits(truthN, visits) : null;
        groupBase = planBase;
        const shot = { ...shotBefore };
        for (const v of visits) {
          if (nodes[v.n].w <= 0) continue;
          const k = keyOf(nodes[v.n].group);
          shot[k] = Math.max(shot[k] ?? 0, truthN && !simMean ? truthAt(truthN, v) : meanAt(fcN!, v));
        }
        row = { run_id: runId, night: n, kind, replay_date: days[0].date, trip_date: days[0].tripDate, realized: realized == null ? null : r3(realized), ...extra };
        if (Array.isArray(row.visits) && row.stats) row.stats = { ...row.stats, ...goodShots(row.visits) };
        if (row.stats && missedNode != null) row.stats = { ...row.stats, missed: nodes[missedNode].name };
        if (row.stats && cfg.miss_good) { const mi = (nextSets as any)?.miss; if (mi) row.stats = { ...row.stats, miss_good: mi }; }
        if (row.stats && days[0].notes && Array.isArray(row.visits)) row.stats = { ...row.stats, notes: noteCheck(days[0], row.visits) };
        if (row.stats && walkStats) row.stats = { ...row.stats, walk: walkStats };
        // sim_info (v102, bench only): what the one-pass checks need to know about every rated stop.
        if (row.stats && cfg.sim_info && !cfg.publish && n === 0) row.stats = { ...row.stats, sim: Object.fromEntries(nodes.filter(x => x.w > 0).map(x => [x.id, {
          g: rated[x.group]?.stop_id ?? null, u: x.together ? 't:' + x.together : 'g:' + x.group, w: x.ws, once: x.once, tog: x.together, free: x.free, dur: x.dur, name: x.name }])) };
        if (row.stats && cfg.slow_drive && truthN && visits.length) {
          const sl = slowOf(visits);
          row.stats = { ...row.stats, slow: { realized: r3(evalVisits(truthN, sl.out)), late: sl.late, delay_min: sl.delay } };
        }
        // What each visit got against what happened.
        if (truthN && row.visits?.length === visits.length) row.visits = row.visits.map((v: any, i: number) => ({ ...v, truth: r2(truthAt(truthN, visits[i]) / 250) }));
        return shot;
      };
      const plan = (nDays: number, scoresFor: (h: number) => any[], light: boolean, members: number) => {
        const planned = days.slice(0, nDays).map((d, h) => planDay({ ...d, light }, scoresFor(h)));
        // A later day with no route (a booking out of reach) still leaves tomorrow's best.
        const st = (combineBest(planned) ?? (planned[0].routes.length ? [planned[0].routes[0]] : null))?.[0] ?? null, p0 = planned[0];
        return record(st ? routeOf(p0, st) : [], {
          predicted: st ? r3(st.mean) : null, drive_minutes: st ? Math.round(st.drive) : null, visits: st ? visitsOf(p0, st) : [],
          stats: { members, horizon: nDays, ms: planned.reduce((t, p) => t + p.ms, 0), ...(st ? {} : { error: 'no route' }) },
        });
      };
      // Improve my week (blk / imp): the remaining days' stop sets, carried
      // night to night; the search starts from them and keeps what scores better.
      let nextSets: Record<string, string[]> | null = null;  // blk / imp: day sets; fm1: {seen}
      const improveWeek = (mode: 'blocks' | 'free') => {
        const M = 51, light = (i: number) => i >= nFc;
        const scoresAt = (i: number) => light(i) ? ltSc[i] : fcSc[i];
        const keyDay = (i: number) => days[i].tripDate ?? days[i].date;
        const fixed = new Set<string>(cfg.fixed_days ?? []);
        const saved: Record<string, string[]> | null = ks.sets ?? null;
        let sets: number[][] = days.map((d, i) => (saved ? (saved[keyDay(i)] ?? []).map(id => pos.get(id)) : d.own.map((x: any) => pos.get(x.id)))
          .filter((x): x is number => x != null && nodes[x].free));
        const totalOf = (groups: Map<number, Uint8Array>) => {
          const t = new Float32Array(M);
          for (const [g, w] of groups) { const wt = groupW.get(g) ?? 0; for (let k = 0; k < M; k++) t[k] += wt * gain(g, w[k], undefined) / 250; }
          return t;
        };
        const mergeInto = (groups: Map<number, Uint8Array>, add: Map<number, Uint8Array>) => {
          for (const [g, w] of add) {
            const prev = groups.get(g);
            if (!prev) groups.set(g, w);
            else { const nb = Uint8Array.from(prev); for (let k = 0; k < M; k++) if (w[k] > nb[k]) nb[k] = w[k]; groups.set(g, nb); }
          }
        };
        // Only each day's best route is kept: whole day plans (scores per slot)
        // for ~200 tries ran the worker out of memory.
        const cache = new Map<string, { routes: State[]; end: number }>();
        const evalDay = (i: number, set: number[]) => {
          const k = i + '|' + [...set].sort((a, b) => a - b).join(',');
          let p = cache.get(k);
          if (!p) { const full = planDay({ ...days[i], light: light(i) }, scoresAt(i), true, set); p = { routes: full.routes.slice(0, 1), end: full.end }; cache.set(k, p); }
          return p;
        };
        const weekScore = (ss: number[][]) => {
          const groups = new Map<number, Uint8Array>();
          let drive = 0, o = 0, lost = 0;
          ss.forEach((set, i) => {
            const p = evalDay(i, set), st = p.routes[0];
            if (!st) { for (const x of set) lost += nodes[x].w; return; }
            mergeInto(groups, st.groupBest);
            drive += st.drive + D[st.loc][p.end]; o += st.over + over(D[st.loc][p.end]);
            for (const x of set) if (!st.visited[x]) lost += nodes[x].w;
          });
          return metric(totalOf(groups)).j - DRIVE_PENALTY * drive - LONG_LEG_PENALTY * o - COVER_PENALTY * lost;
        };
        const tS = performance.now(), budget = Math.min(Number(cfg.budget_ms ?? 700), 1200);
        const startScore = weekScore(sets);
        let best = startScore, moves = 0, improved = true;
        const tryIt = (ss: number[][]) => { const v = weekScore(ss); if (v > best + 1e-6) { sets = ss; best = v; moves++; return true; } return false; };
        search: while (improved) {
          improved = false;
          for (let a = 0; a < days.length; a++) for (let b = a + 1; b < days.length; b++) {
            if (performance.now() - tS > budget) break search;
            if (fixed.has(keyDay(a)) || fixed.has(keyDay(b))) continue;
            const ss = sets.slice(); [ss[a], ss[b]] = [ss[b], ss[a]];
            if (tryIt(ss)) { improved = true; continue search; }
          }
          if (mode === 'blocks') break;
          for (let a = 0; a < days.length; a++) for (const x of sets[a]) for (let b = 0; b < days.length; b++) {
            if (a === b || fixed.has(keyDay(a)) || fixed.has(keyDay(b))) continue;
            const k = nodes[x].together, unit = k ? sets[a].filter(y => nodes[y].together === k) : [x];
            if (unit[0] !== x) continue;
            if (performance.now() - tS > budget) break search;
            const ss = sets.map(y => y.slice()); ss[a] = ss[a].filter(y => !unit.includes(y)); ss[b].push(...unit);
            if (tryIt(ss)) { improved = true; continue search; }
          }
        }
        nextSets = Object.fromEntries(sets.slice(1).map((set, j) => [keyDay(j + 1), set.map(x => nodes[x].id)]));
        const p0 = planDay({ ...days[0], light: light(0) }, scoresAt(0), true, sets[0]), st = p0.routes[0] ?? null;
        return record(st ? routeOf(p0, st) : [], {
          predicted: st ? r3(st.mean) : null, drive_minutes: st ? Math.round(st.drive) : null, visits: st ? visitsOf(p0, st) : [],
          stats: { horizon: days.length, forecast_days: nFc, moves, start: r3(startScore), end: r3(best), day_plans: cache.size,
                   ms: Math.round(performance.now() - tS), finished: performance.now() - tS <= budget,
                   planned: sets[0].length, unplanned: st ? sets[0].filter(x => !st.visited[x]).map(x => nodes[x].name) : sets[0].map(x => nodes[x].name),
                   ...(st ? {} : { error: 'no route' }) },
        });
      };
      // fm1: tomorrow only, every rated place at least once over the trip.
      // publish (run config, Phil 31 Oct 2026: T in the TEST app): a live run on a real
      // (or training) trip also writes its evening plan and its morning re-plan to
      // solver_runs / solver_plans (stats.planner 'T', variant 'T', rank 1), which the
      // app reads; the backtest scores them like any plan.
      // v51 (Phil, 1 Nov 2026: one score scale in the app): rank 0 = Phil's own day (the trip
      // day's own stops at their time_labels) on the same weather versions and already-shot
      // values as T's plan, and stats.ceiling = the most the day could add (every rated place
      // in either plan seen perfectly, over what is already shot). The app shows each plan's
      // mean as a % of that ceiling. v52: a week draft counts its own earlier days as shot (to
      // plan the week), which made "your day" worth ~0 wherever T went earlier: drafts score
      // both plans and the ceiling on the day's own merit (live nights keep the real shots).
      // early_rest (with one_pass): the dawn and camera re-plans, once published, start a rest-of-trip draft seeded from
      // them (planner_t_rest), as a Re-plan now does. Live publish runs only; an error never fails the day step.
      const chainRest = async (): Promise<any> => {
        if (!cfg.early_rest || cfg.one_pass !== true || lab || !cfg.publish || !live || draft || cfg.whatif) return null;
        const { data: rest, error: rErr } = await db.rpc('planner_t_rest', { p_trip: tripId, p_at: new Date().toISOString(), p_req: null });
        return rErr ? { error: String(rErr.message ?? rErr).slice(0, 200) } : rest;
      };
      const publish = async (step: 'night' | 'morning' | 'early' | 'now' | 'week', p: DayPlan, s: State, extra: any = {}, atMsPub?: number) => {
        // v91 (Phil, 8 Nov 2026: "add the version label"): every published plan carries the planner
        // version it ran as = the winner in planner_versions (what the live planner runs); the app shows it.
        // 29 Nov 2026 (Phil: "For each trip or live trip we need to know what version of T is running"): a trip set to
        // another model by planner_t_model carries its letter in run config version; else the winner.
        const { data: pvw } = cfg.version ? { data: null } : await db.from('planner_versions').select('letter').eq('status', 'winner').maybeSingle();
        const version: string | null = cfg.version ? String(cfg.version) : pvw?.letter ?? null;
        // whatif (v97, Tell T): a what-if run plans like a week draft but never publishes anything.
        if (lab || !cfg.publish || !live || cfg.whatif) return;
        const d0 = days[0];
        const visits = visitsOf(p, s);
        const slotOf = (ms: number) => Math.round((ms - p.dayStart) / (SLOT * 60000));
        const M = s.total.length;
        const base = draft ? new Map<number, number>() : groupBase;
        const gainB = (g: number, w: number, prev: number | undefined) => Math.max(0, w - Math.max(prev ?? 0, base.get(g) ?? 0));
        const scoreRoute = (route: { n: number; ms: number }[]) => {
          const tot = new Float32Array(M), seen = new Map<number, Uint8Array>();
          for (const { n: n0, ms } of route) {
            if (nodes[n0].w <= 0) continue;
            const w = p.W(n0, slotOf(ms));
            if (!w || w.length !== M) continue;
            const g = nodes[n0].group, prev = seen.get(g);
            for (let k = 0; k < M; k++) tot[k] += nodes[n0].w * gainB(g, w[k], prev?.[k]) / 250;
            seen.set(g, prev ? Uint8Array.from(prev, (x, k) => Math.max(x, w[k])) : w);
          }
          return metric(tot);
        };
        const own = ownOf(d0);
        const mine = own.map(o => {
          const n0 = o.n!, ms = zonedToUtc(d0.date, o.min!, tz), rated = nodes[n0].w > 0;
          return { date: p.date, trip_date: p.tripDate, stop_id: o.s.id, name: o.s.name, booked: !!o.s.time_locked,
                   start: new Date(ms).toISOString(), rated, ...((rated && chance(p, n0, slotOf(ms))) || {}) };
        });
        // For the app (T2, the planner-screens thread): the light at each planned time, and for T's
        // plan why a stop moved off Phil's own time or day.
        const vOf = new Map(rated.map(r => [r.stop_id, r.star_vantage_id as string]));
        const want = [...new Set([...visits, ...mine].map(x => vOf.get(x.stop_id)).filter(Boolean))] as string[];
        const lc = want.length ? await all<any>((a, b) => db.from('solver_light_cache').select('vantage_id, slot_at, light')
          .eq('local_date', p.date).in('vantage_id', want).order('slot_at').range(a, b)) : [];
        const lightBy = new Map<string, { ms: number; l: string }[]>();
        for (const r of lc) { const k = r.vantage_id; if (!lightBy.has(k)) lightBy.set(k, []); lightBy.get(k)!.push({ ms: Date.parse(r.slot_at), l: r.light }); }
        const lightAt = (stopId: string, at: string | undefined) => {
          const rows = lightBy.get(vOf.get(stopId) ?? ''); if (!rows || !at) return null;
          const ms = Date.parse(at); let best = rows[0];
          for (const r of rows) if (Math.abs(r.ms - ms) < Math.abs(best.ms - ms)) best = r;
          return Math.abs(best.ms - ms) <= 20 * 60000 ? (LIGHT_WORD[best.l] ?? best.l) : null;
        };
        for (const x of visits as any[]) {
          x.light = lightAt(x.stop_id, x.start);
          if (x.why && x.light && x.light !== 'no sun' && !x.booked) x.why += `, ${x.light} light`;
          const st0 = stopById.get(x.stop_id), ownDay = st0 ? tripDays.find(d => d.id === st0.day_id)?.date : undefined;
          const o = own.find(m => m.s.id === x.stop_id);
          const oms = o ? zonedToUtc(d0.date, o.min!, tz) : 0, c0 = o ? chance(p, o.n!, slotOf(oms)) : null;
          const mw = moveWhyText({ booked: !!x.booked, nGood: x.n_good ?? null, nFc: x.n_fc ?? null,
            own: o ? { minutes: o.min!, nGood: c0?.n_good ?? null, nFc: c0?.n_fc ?? null } : null,
            startMinutes: localMin(Date.parse(x.start), p.date),
            ownDayLabel: ownDay ? new Date(ownDay + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }) : null,
            sameDay: ownDay === d0.tripDate });
          if (mw) x.move_why = mw;
        }
        for (const x of mine as any[]) x.light = x.rated ? lightAt(x.stop_id, x.start) : null;
        // Done stops (v75, worksheet B2, 6 Nov 2026: a 3:16 PM re-plan showed 85% for a stop shot at
        // 6:15 AM): a live day step publishes in real time, so a visit already over is marked done and
        // the app shows it as done, not as a chance. Night plans and drafts are all ahead: unchanged.
        const doneBy = atMsPub ?? Date.now();
        if (step !== 'night' && step !== 'week') {
          for (const x of visits as any[]) if (Date.parse(x.end) <= doneBy) x.done = true;
          for (const x of mine as any[]) {
            const n0 = pos.get(x.stop_id);
            if (n0 != null && Date.parse(x.start) + nodes[n0].dur * 60000 <= doneBy) x.done = true;
          }
        }
        const mm = scoreRoute(own.map(o => ({ n: o.n!, ms: zonedToUtc(d0.date, o.min!, tz) })));
        const bm = draft ? scoreRoute(s.route.map(v => ({ n: v.n, ms: p.dayStart + v.start * 60000 }))) : { mean: s.mean, cvar: s.cvar };
        const placeW = new Map<number, number>();
        for (const n0 of [...s.route.map(v => v.n), ...own.map(o => o.n!)]) {
          if (nodes[n0].w > 0) placeW.set(nodes[n0].group, Math.max(placeW.get(nodes[n0].group) ?? 0, nodes[n0].w));
        }
        let ceiling = 0;
        for (const [g, w] of placeW) ceiling += w * gainB(g, 250, undefined) / 250;
        const { data: sr, error: e1 } = await db.from('solver_runs').insert({
          trip_id: tripId, plan_date: d0.date, params: { planner: 'T', version, replay_run: runId, night: n, step, tz },
          stats: { kind: 'day', planner: 'T', variant: 'T', version, step, ceiling: r3(ceiling), ...extra, ...(d0.notes ? { notes: noteCheck(d0, visits) } : {}),
                   n_fc: draftLight ? null : M, exp_big: goodShots(visits).exp_big, exp_big_mine: goodShots(mine).exp_big,
                   exp_all: goodShots(visits).exp_all, exp_all_mine: goodShots(mine).exp_all,
                   days: [{ date: d0.date, trip_date: d0.tripDate, light_only: draftLight,
                            start_hotel: stopById.get(d0.startId ?? '')?.name ?? null, end_hotel: stopById.get(d0.endId ?? '')?.name ?? null }] },
        }).select('id').single();
        if (e1) throw e1;
        const { error: e2 } = await db.from('solver_plans').insert([{
          run_id: sr.id, rank: 0, objective: r3(mm.j), mean: r3(mm.mean), cvar11: r3(mm.cvar),
          drive_minutes: d0.own.reduce((t: number, x: any) => t + (x.drive_override_minutes ?? 0), 0),
          visits: mine, note: 'T: your day',
        }, {
          run_id: sr.id, rank: 1, objective: r3(s.j), mean: r3(bm.mean), cvar11: r3(bm.cvar), drive_minutes: Math.round(s.drive),
          visits, note: step === 'night' ? 'T: evening plan' : step === 'week' ? 'T: week draft' : step === 'early' ? 'T: morning re-plan (cameras)' : step === 'now' ? 'T: re-plan now' : 'T: morning re-plan',
        }]);
        if (e2) throw e2;
      };
      const coverPlan = async () => {
        // Places done: the app's plans go by Phil's ticks (got / nailed) for the days already
        // done, plus a draft's own earlier draft days; the bench by what its plans visited.
        const seenIds = new Set<string>([...(ticks && !draft ? [] : ((ks.sets as any)?.seen ?? [])), ...(ticks ? tickedIds : [])]);
        const done = (x: number) => seenIds.has(nodes[x].id) || (ticks && tickedGroups.has(nodes[x].group));
        // A place: a keep-together group (all of it), else a subject (any of its stops).
        const unitKey = (x: number) => nodes[x].together ? 't:' + nodes[x].together : 'g:' + nodes[x].group;
        const unitsAll = new Map<string, number[]>();
        for (const x of freeNodes) unitsAll.set(unitKey(x), [...(unitsAll.get(unitKey(x)) ?? []), x]);
        const covered = (u: number[]) => nodes[u[0]].together ? u.every(done) : u.some(done);
        const open = [...unitsAll.values()].filter(u => !covered(u));
        // tickfix (v87, 7 Nov 2026, from the walk-the-trip test): a once-only place that is done stays
        // off the plan, unless its keep-together partner is still wanted (Bradley is reached through
        // Taggart: the pair goes again as a pair); and on the ticks path every entry of a nailed place
        // stays off (nothing left to gain there).
        const tickfix = !!cfg.tickfix;
        const openTog = new Set<string>(tickfix ? [...unitsAll.entries()].filter(([k, u]) => k.startsWith('t:') && !covered(u)).map(([k]) => k) : []);
        const nailedGroups = new Set<number>(tickfix && ticks ? rated.map((r, i) => (r.shot_status === 'nailed' ? find(i) : -1)).filter(g => g >= 0) : []);
        const skip = new Set(freeNodes.filter(x => (nodes[x].once && done(x) && !openTog.has(unitKey(x))) || nailedGroups.has(nodes[x].group)));
        // photo_first: the places tomorrow's own searches leave out (skip, plus on a good photo day the lower-tier outings
        // that are not on the plan); skip itself still serves the later days. Without photo_first skip0 is skip.
        let skip0: Set<number> = skip;
        const remaining: string[] = (run.trip_dates as string[]).slice(n);
        const gFrom = cfg.gear?.from?.date, gTo = cfg.gear?.to?.date;
        // Tell T: a place is not for a day whose notes skip it or allow no visit that long (a wanted place is).
        // (max_leg too, 11 Nov 2026: a stay-close day was still counted as a day for the far ski outings, which then
        // slid to the last gear day and were lost.)
        const farOn = (x: number, td: string, leg: number) => { const h = hotelsFor(td), a = pos.get(h.start ?? ''), b = pos.get(h.end ?? '');
          return a != null && b != null && (D[a][x] > leg || D[x][b] > leg); };
        // A keep-together unit needs every one of its stops that day; another place needs any one of its stops.
        const allOf = (u: number[]) => (f: (x: number) => boolean) => (nodes[u[0]].together ? u.some(f) : u.every(f));
        const noteOk = (u: number[], td: string) => { const R = notesFor(td); return !R || u.some(x => R.mustG.has(nodes[x].group))
          || !(R.off || u.some(x => R.skipG.has(nodes[x].group)) || (R.noGear && u.some(x => gear.has(nodes[x].id))) || (R.minW != null && allOf(u)(x => nodes[x].w < R.minW!)) || (R.maxVisit != null && allOf(u)(x => (R.stay.get(x) ?? nodes[x].dur) > R.maxVisit!))
               || (R.maxLeg != null && u.some(x => farOn(x, td, R.maxLeg!)))); };
        // v103: and only on its window's dates (a window in the future is not forced earlier; its last date is its last
        // chance; a window that has passed leaves the place with no day, so it is no longer required).
        const okOn = (u: number[], td: string) => noteOk(u, td) && (!winOf.size || unitInWin(u, td)) && (!u.some(x => gear.has(nodes[x].id)) || ((!gFrom || td >= gFrom) && (!gTo || td <= gTo)));
        const lastDay = (u: number[]) => { for (let i = remaining.length - 1; i >= 0; i--) if (okOn(u, remaining[i])) return i; return -1; };
        const durOf = (u: number[]) => nodes[u[0]].together ? u.reduce((t, x) => t + nodes[x].dur, 0) : Math.min(...u.map(x => nodes[x].dur));
        // Daylight minutes on a remaining trip day, after landing / before the flight; 70% of it for stops (drives).
        // Minutes a place could use on a remaining trip day: daylight (civil dawn
        // to dusk), after landing / before the flight, ski places only between
        // gear pickup and return; 80% of it, less 45 min, for the place itself
        // (a day packed to the minute does not survive drives and parking).
        const winOn = (i: number, u: number[]) => {
          const td = remaining[i], rd = addDays(run.start_date, n + i);
          if (!okOn(u, td)) return 0;
          const ids = new Set(tripDays.filter(d => d.date === td).map(d => d.id));
          const own = stopsAll.filter(x => ids.has(x.day_id)).sort((a, b) => a.position - b.position);
          let lo = civilDawn(rd, mid.lat, mid.lng, tz), hi = civilDusk(rd, mid.lat, mid.lng, tz);
          const a = own[0], z = own.length > 1 ? (dayLast(own) ?? null) : null;
          if (a?.time_locked && labelMinutes(a.time_label) != null) lo = Math.max(lo, zonedToUtc(rd, labelMinutes(a.time_label)! + (a.duration_minutes ?? 0), tz));
          if (z?.time_locked && labelMinutes(z.time_label) != null) hi = Math.min(hi, zonedToUtc(rd, labelMinutes(z.time_label)!, tz));
          if (u.some(x => gear.has(nodes[x].id))) {
            if (cfg.gear?.from && td === gFrom) lo = Math.max(lo, zonedToUtc(rd, hhmm(cfg.gear.from.time), tz));
            if (cfg.gear?.to && td === gTo) hi = Math.min(hi, zonedToUtc(rd, hhmm(cfg.gear.to.time), tz));
          }
          // Tell T: the day's notes shorten it (leave after, back by, busy blocks).
          const R = notesFor(td);
          let busyMin = 0;
          if (R) {
            if (R.leaveAfter != null) lo = Math.max(lo, zonedToUtc(rd, R.leaveAfter, tz));
            if (R.backBy != null) hi = Math.min(hi, zonedToUtc(rd, R.backBy, tz));
            for (const r of noteOn(td)) if (r.type === 'busy' && noteMin(r.from) != null && noteMin(r.to) != null)
              busyMin += Math.max(0, Math.min(hi, zonedToUtc(rd, noteMin(r.to)!, tz)) - Math.max(lo, zonedToUtc(rd, noteMin(r.from)!, tz))) / 60000;
          }
          return Math.max(0, Number(cfg.cap_frac ?? 0.8) * ((hi - lo) / 60000 - busyMin) - Number(cfg.cap_minus ?? 45));
        };
        // How good each place looks on each of the next 3 days (best moment, forecast mean).
        const atH = (h: number) => (h < nFc ? fcSc[h] : ltSc[h]);
        const looks = days.map((d, h) => planDay({ ...d, light: h >= nFc }, atH(h), false));
        // far_w / later_w (lab, off = 1; 6 Dec 2026): the days ahead read rosier than tomorrow, so 'save the GOD place for
        // later' beat 'go tomorrow' (bench pf3_now week 2024-12-09: the barns candidate lost to Jenny Lake on a clear day, GOD
        // 7.1 vs 8.7, and the barns were never got). Two causes: (1) a forecast made 4+ days ahead has no rain / wind
        // markdown (no such data at those leads), so its values average ~25% above the day-ahead ones (76 weeks: 0.49 / 0.51 /
        // 0.54 at leads 1-3, 0.63 / 0.59 / 0.64 at 4-6): far_w scales those days; (2) the Monte Carlo stand-in gives every
        // place its best moment of a later day, while tomorrow's plan is a real route: later_w scales the stand-in's later days.
        const FAR_W = Number(cfg.far_w ?? 1), LATER_W = Number(cfg.later_w ?? 1);
        // hedge (lab; Phil, 6 Dec 2026: "T should hedge and make sure the weather that's closest to the current day take
        // priority"): a weight per day ahead, [tomorrow, +1, +2, ...] (the last one repeats), on that day's values wherever
        // days are compared (outing-day search, Monte Carlo later days). With it far_w / later_w are not used.
        const HEDGE: number[] | null = Array.isArray(cfg.hedge) && cfg.hedge.length ? (cfg.hedge as any[]).map(Number) : null;
        const hedgeOf = (h: number) => (HEDGE ? HEDGE[Math.min(h, HEDGE.length - 1)] : 1);
        const farOf = (h: number) => (HEDGE ? hedgeOf(h) : h >= 3 && h < nFc ? FAR_W : 1);
        const best = (x: number, h: number) => {
          const p = looks[h]; let b = 0;
          for (let i = p.winLo; i <= p.winHi; i++) { const w = p.W(x, i); if (!w) continue; let t = 0; for (const v of w) t += v; b = Math.max(b, t / w.length / 250); }
          return b * farOf(h);
        };
        const val = (u: number[], h: number) => h < days.length && okOn(u, remaining[h]) ? Math.max(...u.map(x => best(x, h))) : -1;
        // Long places (>= 90 min) are spread over the days left: each on a day it
        // fits, as many as each day holds, on the forecast days where they look
        // best (beyond the forecast: the place's average over the forecast days).
        // Tomorrow's share of that is required tomorrow; so is any place whose
        // last chance is tomorrow.
        // fm_version (run config, default 3) keeps the older versions runnable
        // for the proof step: 1 = cover1 (best of the next 3 days, capacity
        // check without the gear window), 2 = cover2 (every long place gets a
        // day), 3 = cover3 (only once-only outings, most urgent kept).
        const fmv = Number(cfg.fm_version ?? 3);
        // tier_first (run config, 28 Nov 2026, planner version BL; Phil: "it should always prioritize getting God and s
        // before making sure all the spots are filled ... The first things that get dropped are by lowest tier"):
        // (1) a required list is ordered highest tier first, so what a day cannot hold goes lowest tier first;
        // (2) only GOD / S once-only outings keep a protected day whatever the weather (fitsLater); a lower-tier
        //     outing is still offered as a candidate day, and a missed one still costs its miss penalty;
        // (3) Monte Carlo picks among the candidates that keep the most GOD / S value over the rest of the trip
        //     (within tier_tol points, default 0.5), and only among those by the usual score.
        // Off = plans unchanged.
        // tier_ladder (same day, Phil: "I'd prefer a 20 point day with 2 gods than a 20 point day with 10 A's. How are
        // we making sure God's are always coming first?"): with tier_first, the pick goes tier by tier instead of GOD
        // and S together: most GOD value first, then among those (within tier_tol) most S value, then A, then B / C,
        // then the usual score. So no number of lower-tier shots outweighs a higher-tier one.
        const tierFirst = !!cfg.tier_first, TIER_TOL = Number(cfg.tier_tol ?? 0.5), ladder = tierFirst && !!cfg.tier_ladder;
        // photo_first (run config, lab, 6 Dec 2026; needs tier_first; Phil on Teton Live's Sun 6 Dec plan, the week's
        // clearest day spent on Emily's Pond Levee (C) from 6:45 AM, the Moulton barns (GOD) on Tue, Jenny Lake (S) in no
        // day: "it doesn't need a slot, not if there's a place for photos, like Mormon Row"; "If there's an 8 like this it
        // should be all about the photos and if not it should be at least a higher ranked ski than C"; "we did GOD and S
        // first for a reason and this isn't doing that"; "Don't build around the ski outing, build around the photos"):
        //  (1) a long GOD / S photo place (>= 90 min, not once-only: the barns) joins the outing-day search from the start
        //      (not only on its last day), every gain there is weighted by tier, any place may be left out at its cost
        //      (lowest tier first; B before C no longer ties) and a day with no forecast counts as the place's average
        //      forecast day, not as perfect light. A long photo place gets no forecast day where a good shot is under
        //      photo_hopeless (0.25) of the versions.
        //  (2) a good photo day = the tier-weighted chance of a good new shot at the open GOD / S photo places tomorrow is
        //      at least photo_min (0.5; never a light-only day). On it tomorrow is built from the photo places: required
        //      are the long photo places and GOD / S outings the search gives tomorrow; candidates are the day with no
        //      long place, with each long photo place, and with each GOD / S outing (the tier ladder picks); a lower-tier
        //      outing is no candidate and no free choice of the day search, the polish or a re-plan (a re-plan whose own
        //      look says the day turned poor lets them back in). On a poor day the candidates are as before.
        //  (3) candidates are polished before they are compared (they were compared as the beam left them).
        //  (4) the later-days stand-in of the Monte Carlo counts a place once (mc_dedupe), takes the highest tier first and
        //      gives a long place its own length (no extra 30 min, the day size already allows for getting there).
        //  (5) a candidate must leave room later for every long place of a higher tier than its own lowest outing.
        //  (6) the polish's shortlist of extra places is ranked by tier x what a visit could still add, one entry a place.
        //  (7) fill: on a good photo day, after the plan is final, each open lower outing (highest tier first) is added
        //      only if the day still holds every stop it had, the outing starts at or after sunrise, and no higher tier's
        //      value drops by more than a quarter point. It is not made a required place.
        // mc_dedupe (run config, lab; photo_first includes it): the stand-in worked out each option's gain before it
        // filled the day, so every stop entry of one place (Snake River Overlook has four) was credited in full on the
        // first later day: a candidate that skipped the GOD places tomorrow scored more GOD value than the three GOD
        // places can give (52.9 of 30 on Teton Live, 6 Dec). The gain is now taken when the option is placed.
        // Off = plans unchanged.
        const PF = !!cfg.photo_first && tierFirst && fmv >= 3, MCD = PF || !!cfg.mc_dedupe;
        // long_cands (lab, off = unchanged; Phil, 6 Dec 2026: "why aren't we treating the ski ones as photos, just the
        // assumption that we wouldn't do them more than once?"): a long GOD / S place that is not once-only (the Moulton
        // barns) is handled like a ski outing: it is in the outing-day search from the start and is a Monte Carlo option
        // for tomorrow ("photo <name>"), judged GOD first like the others. Nothing else of photo_first (no fill-only rule,
        // no candidate polish, no hopeless-day rule). Once-only still only means: not again once done.
        const LC = !PF && !!cfg.long_cands && tierFirst && fmv >= 3;
        const PF_MIN = Number(cfg.photo_min ?? 0.5), PF_HOPE = Number(cfg.photo_hopeless ?? 0.25);
        const RANK5: Record<string, number> = { GOD: 5, S: 4, A: 3, B: 2, C: 1 };
        const rankN = (x: number) => RANK5[tierOf.get(nodes[x].id) ?? ''] ?? 0;
        const rankU = (u: number[]) => Math.max(...u.map(rankN));
        const LADDER = PF ? [DEFAULTS.TIER_W.GOD, DEFAULTS.TIER_W.S, DEFAULTS.TIER_W.A, DEFAULTS.TIER_W.B, DEFAULTS.TIER_W.C]
                          : [DEFAULTS.TIER_W.GOD, DEFAULTS.TIER_W.S, DEFAULTS.TIER_W.A, DEFAULTS.TIER_W.B];
        const levelOf = (x: number) => { const w = nodes[x].ws; if (!ladder) return w >= DEFAULTS.TIER_W.S ? 0 : -1;
          if (PF && rankN(x) > 0) return 5 - rankN(x); return LADDER.findIndex(v => w >= v); };
        const nLv = ladder ? LADDER.length : 1;
        // Candidates kept by the tier rule: level by level, those within tier_tol of the best at that level.
        // tier_tol_shot (run config, 29 Nov 2026): the margin at each level is that share of ONE shot of the level's tier
        // (0.15 = 1.5 points at GOD, 0.75 at S, 0.3 at A) instead of a flat tier_tol. With the flat 0.5, a Jenny Lake day
        // that cost 6% of one GOD shot (Monte Carlo noise size) never got past the GOD level, every evening of the week.
        const TOL_SHOT = cfg.tier_tol_shot != null ? Number(cfg.tier_tol_shot) : null;
        // photo_first: the margin at a level is never more than 15% of one shot of that tier (0.3 at A, 0.15 at B / C); with
        // the flat 0.5 a whole B outing (1 point at most) was inside the margin and B and C could not be told apart.
        const tolAt = (i: number) => TOL_SHOT == null ? (PF && ladder ? Math.min(TIER_TOL, 0.15 * LADDER[i]) : TIER_TOL) : TOL_SHOT * (ladder ? LADDER[i] : DEFAULTS.TIER_W.S);
        // god_now (run config, Phil 6 Dec 2026: "on a clear day take the GOD; don't hold it back on a guess that a later day
        // is clear too"): before the ladder, options are kept by the GOD value they get TOMORROW itself (stored after the
        // ladder levels in lv[nLv]); the rest of the trip only decides among those within god_now_tol of the best.
        const GOD_NOW = !!cfg.god_now && ladder;
        const GOD_NOW_TOL = cfg.god_now_tol != null ? Number(cfg.god_now_tol) : null;
        // god_now_min (run config, lab, 7 Dec 2026; off = unchanged): god_now filters only when the best option's GOD value
        // tomorrow (mx, in godNow units: sum over tomorrow's GOD visits of w x value / 250, w = 10, averaged over the weather
        // versions; one GOD shot ~ 10 x light x (0.1 + 0.9 x peaks-out chance), so ~3.5 at 30%, ~5.2 at 50%, ~7.8 at 80%) is at
        // least god_now_min; below it the ladder decides as without god_now. Why: on the Faroes bench god_now put long GOD
        // outings (Mýlingur 510 min, Trælanípa 300 min) on days the peaks stayed hidden. stats.mc.god_now = {mx, fired}.
        const GOD_NOW_MIN = GOD_NOW && cfg.god_now_min != null ? Number(cfg.god_now_min) : null;
        let godNowStat: { mx: number; min: number; fired: boolean } | null = null;
        const tierKeep = <T,>(xs: T[], lvOf: (x: T) => number[]) => { let p = xs;
          if (GOD_NOW) { const t = GOD_NOW_TOL ?? tolAt(0), mx = Math.max(...p.map(x => lvOf(x)[nLv] ?? 0));
            const fire = GOD_NOW_MIN == null || mx >= GOD_NOW_MIN;
            if (GOD_NOW_MIN != null) godNowStat = { mx: Math.round(mx * 1000) / 1000, min: GOD_NOW_MIN, fired: fire };
            if (fire) p = p.filter(x => (lvOf(x)[nLv] ?? 0) >= mx - t); }
          for (let i = 0; i < nLv; i++) { const mx = Math.max(...p.map(x => lvOf(x)[i] ?? 0)); p = p.filter(x => (lvOf(x)[i] ?? 0) >= mx - tolAt(i)); }
          return p; };
        const hiN = (x: number) => nodes[x].ws >= DEFAULTS.TIER_W.S;
        const hiU = (u: number[]) => u.some(hiN);
        // last_outing_first (run config, lab, 8 Dec 2026; Phil: "Yes test both"; off = unchanged). Teton Live draft 18142,
        // Thu 10 Dec (last day): Jenny Lake (S, once-only ski outing, never shot) was on the outing-day search's list for the
        // day, but planList sorted it after the short last-chance places of its tier, cut from the end and spent its 2 exact
        // rescues on lists that truly could not fit, so Jenny went although Jenny + a short stop fit. With the switch a GOD / S
        // once-only outing (>= 90 min) on its last chance (no later remaining day it fits: okOn and winOn >= its length) is
        // (1) first within its tier in every required list (byTier), (2) the last place of its tier to be cut: cuts keep the
        // tier order (lowest tier first, then shortest, then the later one), so every higher-tier place (any GOD place for
        // an S outing) outlives it; the outing goes only before the higher tiers (cutOne; 8 Dec correction, Phil: "GOD and
        // S first"), and (3) before a cut, once per outing a request, the exact search is run on a
        // list still holding it even when rescue_tries / rescue_ms are spent (loRescue; capped at rescue_cap, only on a list
        // whose stops' minutes fit the day and only when the usual rescue did not just run on that list). stats.last_outing.
        const LOF = !!cfg.last_outing_first && fmv >= 3;
        const loMemo = new Map<number[], boolean>();
        const isLO = (u: number[]) => {
          if (!LOF) return false;
          let r = loMemo.get(u);
          if (r == null) { const d = durOf(u);
            r = hiU(u) && u.some(x => nodes[x].once) && d >= 90 && !remaining.some((_, i) => i >= 1 && winOn(i, u) >= d);
            loMemo.set(u, r); }
          return r; };
        const byTier = (l: number[][]) => {
          if (!tierFirst) return LOF && l.some(isLO) ? [...l.filter(isLO), ...l.filter(u => !isLO(u))] : l;
          const wOf = (u: number[]) => Math.max(...u.map(x => nodes[x].ws));
          if (LOF) return l.map((u, i) => ({ u, i, lo: isLO(u) ? 1 : 0 })).sort((a, b) => wOf(b.u) - wOf(a.u) || b.lo - a.lo || a.i - b.i).map(o => o.u);
          return l.map((u, i) => ({ u, i })).sort((a, b) => wOf(b.u) - wOf(a.u) || a.i - b.i).map(o => o.u);
        };
        // The place a failing required list loses next: the last one (as before); with last_outing_first and a last-chance
        // outing on the list, the lowest tier first; within a tier the other places before the outing, the shortest first,
        // then the later one. So the outing is cut only after every other place of its tier and of the tiers below.
        const cutOne = (l: number[][]) => {
          if (!LOF || !l.some(isLO)) return l.slice(0, -1);
          const tw = (u: number[]) => Math.max(...u.map(x => nodes[x].ws));
          const os = l.map((u, i) => ({ u, i, lo: isLO(u) ? 1 : 0 }));
          const c = os.reduce((a, b) => {
            const d = tw(a.u) - tw(b.u) || a.lo - b.lo || durOf(a.u) - durOf(b.u) || b.i - a.i;  // > 0: b is cut before a
            return d > 0 ? b : a; });
          return l.filter((_, i) => i !== c.i);
        };
        // Only once-only outings (skis) need a protected day: repeatable places get many chances.
        const longs0 = open.filter(u => durOf(u) >= 90 && (fmv < 3 || u.some(x => nodes[x].once)));
        // protect_long_big (run config, 1 Dec 2026, lab only; gauntlet g2 sleep_in: with "leave after 9 AM" the Moulton barns
        // (GOD, 245 min) fit only the 3-4 full days and were planned in 5 of 12 weeks, because a repeatable place "can go
        // later" while a once-only outing took its last day): a long GOD / S place (>= 90 min, not once-only) whose days
        // left that can hold it (winOn: daylight, landing / flight, notes, windows, day size) are down to ONE joins the
        // protected outings: the outing-day search gives it that day and a candidate that leaves no room for it is dropped
        // (fitsLater). It is not offered as an extra outing candidate. protect_big_days (default 1) protects it from that
        // many days left instead (2 = the search picks the better of its last two days). Off = plans unchanged.
        const protBig: number[][] = [];
        if (cfg.protect_long_big && fmv >= 3) {
          const kDays = Number(cfg.protect_big_days ?? 1);
          for (const u of open) {
            if (longs0.includes(u) || durOf(u) < 90 || !hiU(u)) continue;
            let nf = 0;
            for (let i = 0; i < remaining.length; i++) if (winOn(i, u) >= durOf(u)) nf++;
            if (nf >= 1 && nf <= kDays) protBig.push(u);
          }
        }
        // missed_first (run config, 2 Dec 2026, lab only; Phil, 1 Dec: "Go."; bench miss_good1 week 2025-12-21: Jenny Lake
        // (S, once-only, 390 min) was missed on Tue, and on Wed evening the outing-day search put Teton Park Road (A) +
        // Swan Lake (B) on Thursday, the one day the forecast gave Jenny Lake a fair chance (3 of 6 models good; Friday 0
        // of 5), and gave Jenny Lake no day at all: a place is only left out when no day has room for it, and Taggart &
        // Bradley (B, 400 min), earlier in the list, always had room on the other full day): a GOD / S place that was
        // VISITED and MISSED (still open after a visit:
        // walk marks it Missed it; on the bench also the miss_good miss) and is long (>= 90 min; shorter ones are
        // retried the next day anyway: 46 of 50 weeks in miss_good1) gets a day ahead of every lower-tier outing on the
        // days it has a fair chance: the best moment of a visit there is a good shot in at least missed_min of the weather
        // versions (default 0.3: in the winter bench, GOD / S visits planned at 0.33-0.4 came out good 41-45% of the time,
        // at 0.17-0.2 only 12-27%; light-only days and days past the plan's horizon count as fair: no weather known).
        // (1) The outing-day search refuses any assignment that keeps it off a fair day that could hold it once the
        //     lower-tier outings there are taken off (places of its tier or higher stay: GOD first; outingSearch);
        //     lower-tier outings may then be left out at their cost. A missed long place that is not a once-only outing
        //     (the Moulton barns) joins the search like a protected one.
        // (2) Monte Carlo drops a candidate that spends tomorrow on a lower-tier outing when tomorrow is a fair day for
        //     the missed place, the candidate does not visit it, and it would fit tomorrow without the lower outings
        //     (fitsLater below). Candidates without an outing are left to the tier ladder.
        // On a day where it would likely miss again (grey) the lower outing may keep it. Needs a run that knows what was
        // visited (the bench's sets.seen; not live publish runs). Off = plans unchanged (outing_search.ts test).
        const MF = !!cfg.missed_first && fmv >= 3, MF_MIN = Number(cfg.missed_min ?? 0.3);
        const twU = (u: number[]) => Math.max(...u.map(x => nodes[x].ws));
        const pgBest = (x: number, h: number) => {
          const p = looks[h]; let b = 0;
          for (let i = p.winLo; i <= p.winHi; i++) { const w = p.W(x, i); if (!w) continue; let g = 0; for (const v of w) if (v >= GOOD) g++; b = Math.max(b, g / w.length); }
          return b;
        };
        const mfPg = (u: number[], h: number) => (h < days.length ? Math.max(...u.map(x => pgBest(x, h))) : 1);
        const mfFair = (u: number[], h: number) => mfPg(u, h) >= MF_MIN;
        const mfSeen = new Set<string>(MF ? [...(((ks.sets as any)?.visited ?? []) as string[]), ...(((ks.sets as any)?.seen ?? []) as string[]),
                                             ...((ks.sets as any)?.miss?.id ? [String((ks.sets as any).miss.id)] : [])] : []);
        const mfUnits = MF ? open.filter(u => hiU(u) && durOf(u) >= 90 && u.some(x => mfSeen.has(nodes[x].id))) : [];
        // long_cands keeps protect_long_big's last-day guarantee (bench pfL_long, 6 Dec 2026: clearing it lost a missed
        // barns visit's retry on the ski-return morning in 4 weeks); a protected place is required, not an option.
        const pfBig = PF || LC ? open.filter(u => !longs0.includes(u) && durOf(u) >= 90 && hiU(u) && !(LC && protBig.includes(u))) : [];
        if (PF) protBig.length = 0;  // photo_first: such a place is on the list from the start
        const mfAdd = mfUnits.filter(u => !longs0.includes(u) && !protBig.includes(u) && !pfBig.includes(u));
        const longs = protBig.length || mfAdd.length || pfBig.length ? [...longs0, ...pfBig, ...protBig, ...mfAdd] : longs0;
        const prior = (u: number[]) => { const vs = days.map((_, h) => val(u, h)).filter(v => v >= 0); return vs.length ? vs.reduce((t, v) => t + v, 0) / vs.length : 0.4; };
        const nFcD = Math.min(nFc, days.length);
        const priorFc = (u: number[]) => { const vs: number[] = []; for (let h = 0; h < nFcD; h++) { const v = val(u, h); if (v >= 0) vs.push(v); } return vs.length ? vs.reduce((t, v) => t + v, 0) / vs.length : 0.4; };
        const score = (u: number[], i: number) => (PF ? (i < nFcD ? val(u, i) : priorFc(u)) : (i < days.length ? val(u, i) : prior(u))) - 0.001 * i;
        // photo_first: B outranks C in the search (both weigh 1).
        const twS = (u: number[]) => twU(u) + (PF && rankU(u) === 2 ? 0.5 : 0);
        const winRaw = longs.map(u => remaining.map((_, i) => winOn(i, u)));
        // A long photo place is kept off a forecast day that is hopeless for it, unless no other day can hold it: then a
        // hopeless day is still better than none (protect_long_big's last-day guarantee stays; review 6 Dec 2026).
        const win = PF && PF_HOPE > 0 && pfBig.length
          ? winRaw.map((row, k) => {
              if (!pfBig.includes(longs[k])) return row;
              const z = row.map((w, i) => (i < nFcD && val(longs[k], i) >= 0 && mfPg(longs[k], i) < PF_HOPE ? 0 : w));
              return z.some(w => w >= durOf(longs[k])) ? z : row;
            })
          : winRaw;
        // photo_now (with photo_first; off = 0): a long photo place takes the FIRST good day. It can go again after a miss, so
        // waiting for a later day that reads as good only risks it (bench pf1b_photo, 6 Dec 2026: the barns were given one
        // planned day like a ski outing, a later one in 3 weeks that then turned grey, while Jenny Lake and Taggart & Bradley
        // took the clear days). Tomorrow good for it (photo_min) = its tier weight x photo_now on top of tomorrow's gain.
        const PF_NOW = PF ? Number(cfg.photo_now ?? 0) : 0;
        const gainT = longs.map((u, k) => remaining.map((_, i) => (PF ? twS(u) : 1) * score(u, i)
          + (PF_NOW > 0 && i === 0 && nFcD > 0 && pfBig.includes(u) && win[k][0] >= durOf(u) && mfPg(u, 0) >= PF_MIN ? twS(u) * PF_NOW : 0)));
        // photo_first (2): how good tomorrow is for the photo places still open.
        const pfPhoto = PF ? open.filter(u => hiU(u) && !u.some(x => nodes[x].once)) : [];
        const pgNew = (p: DayPlan, x: number, lo: number) => {
          const base = groupBase.get(nodes[x].group) ?? 0; let b = 0;
          for (let i = Math.max(p.winLo, lo); i <= p.winHi; i++) { const w = p.W(x, i); if (!w) continue; let g = 0; for (const v of w) if (v >= GOOD && v > base) g++; b = Math.max(b, g / w.length); }
          return b;
        };
        const photoOdds = (p: DayPlan, lo = 0) => {
          let sm = 0, t = 0;
          for (const u of pfPhoto) { if (!okOn(u, remaining[0])) continue; const w = twU(u); sm += w * Math.max(...u.map(x => pgNew(p, x, lo))); t += w; }
          return t ? sm / t : 0;
        };
        const pfOdds0 = PF && !draftLight ? photoOdds(looks[0]) : 0, pfGood0 = PF && !draftLight && pfOdds0 >= PF_MIN;
        // A long outing left out costs 10; with tier_first a higher tier costs more to leave out (29 Nov 2026: with no
        // weather in either, Taggart & Bradley (B) kept the last ski day and Jenny Lake (A) was left out of the week).
        // protect_long_big (1 Dec 2026, round 2): with a protected place on the list, any outing may also be left out at its
        // penalty, so a GOD place outranks lower-tier outings for its last day (round 1: Teton Park Road + Emily's Pond
        // filled the barns' last full day, because a place was only left out when no day had room for it).
        const mfIdx = mfUnits.map(u => longs.indexOf(u));
        const os = outingSearch({ nDays: remaining.length, dur: longs.map(durOf), tw: longs.map(PF ? twS : twU), win, gain: gainT, tierFirst, leaveAny: PF || LC || protBig.length > 0,
                                  mf: mfUnits.length ? { units: mfIdx, fair: longs.map(u => remaining.map((_, i) => mfUnits.includes(u) && mfFair(u, i))) } : null });
        const bestA = os.assign;
        mfDbg = !mfUnits.length ? null : {
          min: MF_MIN, rejected: os.rejected, ...(os.fallback ? { fallback: true } : {}), mc_dropped: [] as string[],
          missed: mfUnits.map(u => ({ name: u.map(x => nodes[x].name).filter((x, i, a) => a.indexOf(x) === i).join(' + '), tier_w: twU(u),
                                      day: remaining[bestA[longs.indexOf(u)]] ?? null,
                                      chance: Object.fromEntries(remaining.map((td, i) => [td, win[longs.indexOf(u)][i] < durOf(u) ? null : Math.round(mfPg(u, i) * 100) / 100])) })),
        };
        protDbg = !protBig.length ? null : protBig.map(u => ({ name: u.map(x => nodes[x].name).filter((x, i, a) => a.indexOf(x) === i).join(' + '),
                                                            day: remaining[bestA[longs.indexOf(u)]] ?? null }));
        await mark('dfs');
        let req: number[][], want: number[][];
        if (fmv >= 3) {
          req = open.filter(u => !longs.includes(u) && lastDay(u) === 0);
          // When a day cannot hold them all, the most urgent stays: fewest days left that fit it, then the longest.
          const daysLeft = (u: number[]) => { const k = longs.indexOf(u); return win[k].filter(w => w >= durOf(u)).length; };
          // tier_first: highest tier first, then the most urgent.
          const tw = (u: number[]) => tierFirst ? Math.max(...u.map(x => nodes[x].ws)) : 0;
          want = longs.filter((_, k) => bestA[k] === 0).sort((a, b) => tw(b) - tw(a) || daysLeft(a) - daysLeft(b) || durOf(b) - durOf(a));
          // long_cands: a long photo place (barns) on its last day that the day search could not seat (a short day, e.g. the
          // ski-return morning) is still required tomorrow, as it is when it is not a long place (bench pfL2_long, 6 Dec 2026:
          // 4 weeks lost the barns on exactly that morning).
          if (LC) for (const u of pfBig) if (!want.includes(u) && lastDay(u) === 0 && !req.includes(u)) req.push(u);
        } else if (fmv === 2) {
          req = open.filter(u => durOf(u) < 90 && lastDay(u) === 0);
          want = longs.filter((_, k) => bestA[k] === 0).sort((a, b) => durOf(b) - durOf(a));
        } else {
          // v1: 70% of plain daylight (no gear window), forced only when the days after tomorrow cannot hold what is left.
          const capOn = (i: number) => {
            const td = remaining[i], rd = addDays(run.start_date, n + i);
            const ids = new Set(tripDays.filter(d => d.date === td).map(d => d.id));
            const own = stopsAll.filter(x => ids.has(x.day_id)).sort((a, b) => a.position - b.position);
            let lo = civilDawn(rd, mid.lat, mid.lng, tz), hi = civilDusk(rd, mid.lat, mid.lng, tz);
            const a0 = own[0], z = own.length > 1 ? (dayLast(own) ?? null) : null;
            if (a0?.time_locked && labelMinutes(a0.time_label) != null) lo = Math.max(lo, zonedToUtc(rd, labelMinutes(a0.time_label)! + (a0.duration_minutes ?? 0), tz));
            if (z?.time_locked && labelMinutes(z.time_label) != null) hi = Math.min(hi, zonedToUtc(rd, labelMinutes(z.time_label)!, tz));
            return Math.max(0, (hi - lo) / 60000) * 0.7;
          };
          req = open.filter(u => lastDay(u) === 0);
          const rest = () => open.filter(u => !req.includes(u) && lastDay(u) >= 1);
          for (let guard = 0; guard < open.length; guard++) {
            const left = rest().sort((a, b) => lastDay(a) - lastDay(b));
            let short = false, cap = 0, need = 0;
            for (let D = 1; D < remaining.length && !short; D++) {
              cap += capOn(D);
              need = left.filter(u => lastDay(u) <= D).reduce((t, u) => t + durOf(u), 0);
              if (need > cap) short = true;
            }
            const pick = left.find(u => okOn(u, remaining[0]));
            if (!short || !pick || req.reduce((t, u) => t + durOf(u), 0) + durOf(pick) > capOn(0)) break;
            req.push(pick);
          }
          want = open.filter(u => !req.includes(u) && okOn(u, remaining[0]) && durOf(u) >= 90 && val(u, 0) > 0 && val(u, 0) >= Math.max(val(u, 1), val(u, 2)))
            .sort((a, b) => (val(b, 0) - Math.max(val(b, 1), val(b, 2))) - (val(a, 0) - Math.max(val(a, 1), val(a, 2))));
        }
        // photo_first (2): on a good photo day a lower-tier outing is not required tomorrow (fill only), unless a note wants it.
        const pfLow = PF && pfGood0 ? longs0.filter(u => !hiU(u) && !(days[0].notes && u.some(x => days[0].notes!.mustG.has(nodes[x].group)))) : [];
        const pfLowN = pfLow.flat();
        if (pfLow.length) want = want.filter(u => !pfLow.includes(u));
        // photo_strict (with photo_first, off by default; Phil's call): on a good photo day no ski outing at all is required
        // or offered as a candidate, a GOD / S one included, unless tomorrow is the last day that can hold it.
        const pfNoOut = PF && !!cfg.photo_strict && pfGood0
          ? longs0.filter(u => hiU(u) && winRaw[longs.indexOf(u)].filter((w, i) => i > 0 && w >= durOf(u)).length > 0 && !(days[0].notes && u.some(x => days[0].notes!.mustG.has(nodes[x].group)))) : [];
        if (pfNoOut.length) want = want.filter(u => !pfNoOut.includes(u));
        const uName = (u: number[]) => u.map(x => nodes[x].name).filter((x, i, a) => a.indexOf(x) === i).join(' + ');
        // Tomorrow hopeless for a long photo place that has another day: the night plan's day search leaves it out too
        // (it was only kept out of the outing-day search before, and the polish could still add it). A re-plan step
        // (pfStep) judges afresh on its own look, so a surprise clear morning can bring it in.
        const pfHopeN = PF ? longs.filter((u, k) => pfBig.includes(u) && winRaw[k][0] >= durOf(u) && win[k][0] === 0
          && !(days[0].notes && u.some(x => days[0].notes!.mustG.has(nodes[x].group)))).flat() : [];
        const pfUse = (good: boolean, keep: number[]) => {
          const out = PF ? [...(good ? pfLowN : []), ...pfHopeN].filter(x => !keep.includes(x)) : [];
          skip0 = out.length ? new Set([...skip, ...out]) : skip;
        };
        pfDbg = !PF ? null : { odds: Math.round(pfOdds0 * 1000) / 1000, min: PF_MIN, good: pfGood0,
          long: longs.map((u, k) => ({ name: uName(u), tier: tierOf.get(nodes[u[0]].id) ?? null, photo: pfBig.includes(u), day: remaining[bestA[k]] ?? null })),
          ...(pfLow.length ? { fill_only: pfLow.map(uName) } : {}) };
        // v103: a subject's stop for tomorrow is picked among those whose window holds tomorrow.
        // v103 hold: a once-only place with a window waits for a better day inside it. When one of the next forecast days
        // in its window looks clearly better (run config window_hold, default 0.05 of a perfect shot) and the place fits
        // that day, it is kept off tomorrow (not on its last day; never for light-only days: no weather known yet).
        heldOn.clear();
        const held: number[][] = [];
        if (winOf.size) {
          const mg = Number(cfg.window_hold ?? 0.05);
          for (const u of open) {
            if (!u.some(x => winOf.has(x)) || !u.some(x => nodes[x].once) || !okOn(u, remaining[0]) || lastDay(u) <= 0) continue;
            if (days[0].notes && u.some(x => days[0].notes!.mustG.has(nodes[x].group))) continue;  // a note wants it tomorrow
            const v0 = val(u, 0);
            let better = false;
            for (let h = 1; h < Math.min(nFc, days.length, remaining.length); h++) if (val(u, h) > v0 + mg && winOn(h, u) >= durOf(u)) better = true;
            if (better) { held.push(u); for (const x of u) heldOn.set(x, remaining[0]); }
          }
          if (held.length) { req = req.filter(u => !held.includes(u)); want = want.filter(u => !held.includes(u)); }
        }
        // clear_hold (run config, 30 Nov 2026, Phil: Jenny Lake, Taggart & Bradley and Teton Park Road are for clear days,
        // but "I'd rather do them than not do them"): a once-only outing that needs the peaks is kept off tomorrow when
        // tomorrow looks poor for it (best moment below clear_min, default 0.3 of a perfect shot), it is not its last
        // chance, and every outing still open fits on the days after tomorrow with it held. Otherwise it goes as before
        // (so on its last chance it is done in cloud rather than not at all). Off = unchanged.
        const clearHeld: number[][] = [];
        if (cfg.clear_hold) {
          const cmin = Number(cfg.clear_min ?? 0.3);
          const fitsAfter = (L: number[][]) => {
            const usedA = remaining.map(() => 0); let steps = 0;
            const place = (k: number): boolean => {
              if (k === L.length || ++steps > 200000) return true;
              const u = L[k], d = durOf(u), wk = win[longs.indexOf(u)];
              for (let i = 1; i < remaining.length; i++) {
                if (usedA[i] + d > wk[i]) continue;
                usedA[i] += d; const ok = place(k + 1); usedA[i] -= d;
                if (ok) return true;
              }
              return false;
            };
            return place(0);
          };
          const later = longs.filter((u, k) => bestA[k] > 0 && !covered(u));
          clearDbg = [];
          for (const u of [...req, ...want].filter(u => longs.includes(u))) {
            if (held.includes(u) || clearHeld.includes(u) || !u.some(x => nodes[x].once) || u.some(x => cloudOk.has(nodes[x].id))) continue;
            const nm = u.map(x => nodes[x].name).filter((x, i, a) => a.indexOf(x) === i).join(' + '), v0 = Math.round(val(u, 0) * 1000) / 1000;
            const say = (why: string) => clearDbg!.push({ name: nm, v0, why });
            if (lastDay(u) <= 0) { say('last chance'); continue; }
            if (days[0].notes && u.some(x => days[0].notes!.mustG.has(nodes[x].group))) { say('note'); continue; }  // a note wants it tomorrow
            if (val(u, 0) >= cmin) { say('good enough'); continue; }
            if (!fitsAfter([...later, ...clearHeld, u])) { say('no room later'); continue; }
            clearHeld.push(u); held.push(u); for (const x of u) heldOn.set(x, remaining[0]); say('held');
          }
          if (clearHeld.length) { req = req.filter(u => !clearHeld.includes(u)); want = want.filter(u => !clearHeld.includes(u)); }
        }
        const inWin0 = (u: number[]) => { if (!winOf.size) return u; const w = u.filter(x => inWin(x, remaining[0])); return w.length ? w : u; };
        const mustOf = (u: number[]) => nodes[u[0]].together ? u : [inWin0(u).reduce((a, b) => (best(b, 0) > best(a, 0) ? b : a))];
        // v103: each windowed place on this night (stats.windows, only when a window is set): its window, where it stands
        // (done / no day left / not tomorrow / last day / open), whether tomorrow's plan requires it and visits it.
        const winStatsOf = (l: number[][], s: State | null) => [...unitsAll.values()].filter(u => u.some(x => winOf.has(x))).map(u => {
          const w = winOf.get(u.find(x => winOf.has(x))!)!, ld = lastDay(u);
          return { name: u.map(x => nodes[x].name).filter((x, i, a) => a.indexOf(x) === i).join(' + '), from: w[0], to: w[1], date: remaining[0],
                   state: covered(u) ? 'done' : ld < 0 ? 'no day left' : !okOn(u, remaining[0]) ? 'not tomorrow' : ld === 0 ? 'last day' : held.includes(u) ? 'held for a better day' : 'open',
                   required: l.some(k => k.some(x => u.includes(x))), planned: !!s && s.route.some(v => u.includes(v.n)),
                   // how good it looks on each day ahead (best moment, forecast days then light only; null = not that day)
                   look: Object.fromEntries(days.map((_, h) => [remaining[h], val(u, h) >= 0 ? Math.round(val(u, h) * 100) / 100 : null])) };
        });
        lastChance = days[0].notes ? open.filter(u => lastDay(u) === 0 && !u.some(x => days[0].notes!.optG.has(nodes[x].group))).map(u => ({ name: u.map(x => nodes[x].name).filter((x, i, a) => a.indexOf(x) === i).join(' + '), ids: u.map(x => nodes[x].id) })) : [];
        // mustfix (v87, worksheet b6, 7 Nov 2026): when the beam finds no day with every required place,
        // try the exact search over just those places (as the audit tool does) before dropping one. On 2 of
        // 20 test nights Claude found such a day where the beam found none.
        let mustRescued = 0, rescueTries = 0, dynTries = 0, dynSkipped = 0;
        let rescueRan = false;  // last_outing_first: the usual rescue really searched the list just tried
        const rescue = (scores: any[], light: boolean, mustN: number[], from?: From, force = false): { p: DayPlan; st: State } | null => {
          // v88: at most rescue_tries (2) exact searches per request, capped at rescue_cap (150k): v87 retried after
          // every dropped place at 400k and 16 of 112 test weeks ran out of time on the gear-pickup and flight days.
          if (!cfg.mustfix || !mustN.length || (!force && rescueTries >= Number(cfg.rescue_tries ?? 2))) return null;
          // v89: skip when the request has used most of its CPU already (the gear-pickup and flight days sat
          // near the 2 s limit before the rescue and timed out on 12 of 168 test weeks): the plan then does
          // what it did before the fix.
          if (!force && performance.now() - tReq - tWait > Number(cfg.rescue_ms ?? 1000)) return null;
          // dyn_cands guard (6 Dec 2026, before live): a forced rescue (an every-GOD option) has its own counter
          // (dyn_rescue_tries, 2 a request) and is skipped once the request has used dyn_rescue_ms (1400) of its
          // 2 s CPU: the option is then simply not offered that night.
          if (force) {
            if (dynTries >= Number(cfg.dyn_rescue_tries ?? 2) || performance.now() - tReq - tWait > Number(cfg.dyn_rescue_ms ?? 1400)) { dynSkipped++; return null; }
            dynTries++;
          } else rescueTries++;
          const E = [...new Set(mustN)].filter(n => nodes[n].free && !skip0.has(n));
          if (!E.length || E.length > 10) return null;
          exactCap = Number(cfg.rescue_cap ?? 150_000);
          const pe = planDay({ ...days[0], light }, scores, true, undefined, mustN, skip0, from, E);
          exactCap = EXACT_MAX_EXTENDS;
          rescueRan = true;
          const st = pe.routes.find(r => E.every(x => r.visited[x])) ?? null;
          if (st) mustRescued++;
          return st ? { p: pe, st } : null;
        };
        // last_outing_first (3): the one extra exact search per last-chance outing a request (see byTier above).
        let loStat: { outing: string[]; kept: boolean | null; tries: number; rescued: number } | null = null;
        const loTried = new Set<string>();
        const loRescue = (scores: any[], light: boolean, l: number[][]): { p: DayPlan; st: State } | null => {
          if (!LOF || rescueRan || !cfg.mustfix) return null;
          const lo = l.find(u => isLO(u) && !loTried.has(uName(u)));
          if (!lo) return null;
          const dayRaw = (winOn(0, lo) + Number(cfg.cap_minus ?? 45)) / Number(cfg.cap_frac ?? 0.8);
          if (l.reduce((t, u) => t + durOf(u), 0) > dayRaw) return null;
          const mustN = l.flatMap(mustOf), E = [...new Set(mustN)].filter(n => nodes[n].free && !skip0.has(n));
          if (!E.length || E.length > 10) return null;
          loTried.add(uName(lo));
          loStat = loStat ?? { outing: [], kept: null, tries: 0, rescued: 0 };
          loStat.tries++;
          exactCap = Number(cfg.rescue_cap ?? 150_000);
          const pe = planDay({ ...days[0], light }, scores, true, undefined, mustN, skip0, undefined, E);
          exactCap = EXACT_MAX_EXTENDS;
          const st = pe.routes.find(r => E.every(x => r.visited[x])) ?? null;
          if (st) { mustRescued++; loStat.rescued++; }
          return st ? { p: pe, st } : null;
        };
        let loMain = true;  // stats.last_outing.kept is about the night's own list (the first planList of a request)
        // Plan tomorrow with these places required, dropping from the end when a day cannot hold them all.
        const planList = (l0: number[][], force = false) => {
          let l = byTier(l0), pp: DayPlan, ss: State | null;
          const los = LOF ? l.filter(isLO) : [];
          for (;;) {
            pp = planDay({ ...days[0], light: draftLight }, fcSc[0], true, undefined, l.flatMap(mustOf), skip0);
            ss = pp.routes[0] ?? null;
            if (ss || !l.length) break;
            rescueRan = false;
            { const r = rescue(fcSc[0], draftLight, l.flatMap(mustOf), undefined, force); if (r) { pp = r.p; ss = r.st; break; } }
            if (LOF) { const r = loRescue(fcSc[0], draftLight, l); if (r) { pp = r.p; ss = r.st; break; } }
            if (cfg.lab_dbg && LOF) console.log('LODBG fail', l.map(u => uName(u) + '/' + Math.max(...u.map(x => nodes[x].ws)) + '/' + durOf(u) + (isLO(u) ? '/LO' : '')).join(' | '));
            l = cutOne(l);
          }
          if (los.length && loMain) {
            loMain = false;
            loStat = loStat ?? { outing: [], kept: null, tries: 0, rescued: 0 };
            loStat.outing = los.map(uName);
            loStat.kept = !!ss && los.every(u => ss!.route.some(v => u.includes(v.n)));
          }
          return { p: pp, st: ss, list: l };
        };
        // keep_god_replan (run config, lab, 7 Dec 2026; off = unchanged). The re-plans of the day (dawn look, camera look,
        // look before you leave, midday, hourly, Re-plan now) re-plan the rest of today by the route search's points and
        // could drop a GOD place the plan had for several lower stops (bench pfDAg_dyn, 1 Jan 2026: the camera look, peaks
        // clear, dropped the Moulton barns for 8 lower stops; the barns were never good again that week; 11 times in 76
        // weeks). With the switch, a GOD place on the plan being replaced that is not begun and not yet got (got / nailed
        // ticks; on the bench without ticks, not yet visited) stays required today, added after the step's own required
        // places so it is the first to go when the day can no longer hold them all (the usual drop-from-the-end + mustfix
        // rescue). Not when that step's look says the peaks are hidden (the same truth the step records in stats.mr), nor
        // when a note / window / gear rule rules it out today, nor when clear_hold held it for a clearer day.
        const KEEP_GOD = !!cfg.keep_god_replan;
        const isHid = (h: any) => h === true || Number(h) >= 0.5;
        const truthHid = async (atMs: number) => {
          const { data } = await db.from('replay_hidden_truth').select('hr, hidden').eq('trip_id', tripId)
            .gte('hr', new Date(atMs - 3600000).toISOString()).lte('hr', new Date(atMs).toISOString()).order('hr', { ascending: false }).limit(1);
          return isHid(data?.[0]?.hidden);
        };
        const voteHid = async (atMs: number) => {
          const { data: tt } = await db.rpc('t_truth', { p_trip: tripId, p_hr: new Date(Math.floor(atMs / 3600000) * 3600000).toISOString(), p_lat: mid.lat, p_lng: mid.lng });
          return isHid((tt as any)?.a ?? (tt as any)?.old ?? null);
        };
        type GodHold = { add: number[][]; hidden: boolean; names: string[] };
        const godHold = (l: number[][], s: State, before: { n: number }[], hidden: boolean): GodHold | null => {
          if (!KEEP_GOD) return null;
          const begun = new Set(before.map(v => v.n)), add: number[][] = [], names: string[] = [];
          for (const v of s.route) {
            const x = v.n;
            if (!nodes[x].free || tierOf.get(nodes[x].id) !== 'GOD') continue;
            const u = unitsAll.get(unitKey(x));
            if (!u || add.includes(u) || covered(u) || u.some(y => begun.has(y)) || l.some(k => k.some(y => u.includes(y)))) continue;
            if (u.some(y => skip0.has(y) || heldOn.get(y) === remaining[0]) || !okOn(u, remaining[0])) continue;
            add.push(u); names.push(uName(u));
          }
          if (!names.length) return null;
          return { add: hidden ? [] : add, hidden, names };
        };
        // What became of the held places (stats.mr ... kept_god): held = required today; kept = still required after the
        // drop-from-the-end (the rest did not fit); planned = on the new plan.
        const godInfo = (g: GodHold | null, lFin: number[][], s: State | null) => !g ? null : g.hidden ? { hidden: true, not_held: g.names }
          : { held: g.names, kept: g.add.filter(u => lFin.includes(u)).map(uName), planned: g.add.filter(u => !!s && s.route.some(v => u.includes(v.n))).map(uName) };
        // split_morning (run config, 28 Oct 2026): the heaviest nights (Monte Carlo
        // + polish + morning re-plan, mostly the gear-pickup day) ran out of the
        // worker's CPU time. With it, the night plan is one request and the morning
        // re-plan the next: the night plan is saved in sets.pending and rebuilt
        // exactly (same visits, same scores) before the morning step. Same results.
        // With polish on, the night plan is split once more (28 Oct: one night died
        // in the night half): stage 'mc' = Monte Carlo done, 'night' = polish done.
        // split_mc (run config, 28 Oct 2026, the Faroes Monte Carlo nights ran out of
        // CPU): Monte Carlo too is spread over requests (stage 'cands', see below).
        const split = (!!cfg.split_morning && (kind === 'mr1' || kind === 'mrmc')) || (!!cfg.split_mc && (kind === 'mc1' || kind === 'mrmc'));
        // req_budget_ms (run config, 30 Oct 2026: a Teton night took 4-5 requests 20 s
        // apart): a request goes on to the next step while its work so far (wall time
        // after loading, less DB waits) is under the budget. Steps give the same results
        // however they are grouped (each split point saves what the next one rebuilds
        // exactly). A retry after a request that never answered goes one step at a time.
        const reqBudget = ks.note === 'retry' ? 0 : Number(cfg.req_budget_ms ?? 0);
        const goOn = () => reqBudget > 0 && performance.now() - tLoaded - tWait < reqBudget;
        const pend = (ks.sets as any)?.pending;
        const stage: string | null = split && pend?.night === n ? (pend.stage ?? 'night') : null;
        const phase2 = stage != null && stage !== 'cands';
        let p0: DayPlan, st: State | null, list: number[][];
        if (stage != null && pend?.lo) { loStat = pend.lo; loMain = false; }
        // photo_first: a re-plan step judges the day afresh on its own look (from the look's time on): still a good photo
        // day = the lower outings that are not on the plan stay out; turned poor = they may come in.
        const pfStep = (sc: any[], atMs: number) => {
          if (!PF || draftLight || !longs0.some(u => !hiU(u))) return;
          const p = planDay({ ...days[0], light: false }, sc, false);
          const odds = photoOdds(p, Math.ceil((atMs - p.dayStart) / (SLOT * 60000))), good = odds >= PF_MIN;
          const low = longs0.filter(u => !hiU(u) && !(days[0].notes && u.some(x => days[0].notes!.mustG.has(nodes[x].group)))).flat();
          const keep = st ? st.route.map(v => v.n) : [];
          skip0 = good && low.length ? new Set([...skip, ...low.filter(x => !keep.includes(x))]) : skip;
          (pfDbg.steps ??= []).push({ at: new Date(atMs).toISOString(), odds: Math.round(odds * 1000) / 1000, good });
        };
        // Today's plan as it stands (v66), for Re-plan now: every live day step saves it.
        const saveToday = async (p: DayPlan, s: State, l: number[][], step: string, mr: any) => {
          if (!live || draft || !cfg.publish) return;
          const { error } = await db.from('replay_live_today').upsert({
            run_id: runId, kind, replay_date: days[0].date, step, mr: mr ?? null, updated_at: new Date().toISOString(),
            visits: s.route.map(v => ({ id: nodes[v.n].id, startMs: p.dayStart + v.start * 60000, drive: v.drive, anchor: v.anchor, ...(v.len ? { len: v.len } : {}) })),
            units: l.map(u => mustOf(u).map(x => nodes[x].id)),
          }, { onConflict: 'run_id,kind,replay_date' });
          if (error) throw error;
        };
        let today: any = null;
        if (nowReq) {
          today = (await db.from('replay_live_today').select('visits, units, mr').eq('run_id', runId).eq('kind', kind).eq('replay_date', days[0].date).maybeSingle()).data;
          if (!today) throw new Error('T has not re-planned today yet (the morning re-plan comes first)');
          const vis = (today.visits as any[]).filter(v => pos.has(v.id)).map(v => ({ n: pos.get(v.id)!, startMs: v.startMs, drive: v.drive, anchor: v.anchor, ...(v.len ? { len: Number(v.len) } : {}) }));
          pfUse(pfGood0, vis.map(v => v.n));
          list = (today.units as string[][]).map(ids => ids.filter(id => pos.has(id)).map(id => pos.get(id)!)).filter(u => u.length);
          p0 = planDay({ ...days[0], light: false }, nSc, false, undefined, list.flatMap(u => u), skip0, { visits: vis, atMs: 0 });
          st = p0.routes[0] ?? null;
          if (!st) throw new Error("today's plan could not be rebuilt");
        } else if (stage != null) {
          // 2 Dec 2026: a stop set aside after the evening plan (an Accept's set-aside, a stop taken off its day) is no
          // longer a node: skip it, as the Re-plan now path does, instead of failing the dawn step ('dur' of undefined:
          // the robot trip's live run stopped for good on 1 Dec this way).
          const vis = (pend.visits as any[]).filter(v => pos.has(v.id)).map(v => ({ n: pos.get(v.id)!, startMs: v.startMs, drive: v.drive, anchor: v.anchor }));
          pfUse(pfGood0, vis.map(v => v.n));
          list = (pend.units as string[][]).map(ids => ids.filter(id => pos.has(id)).map(id => pos.get(id)!)).filter(u => u.length);
          // Rebuilt with the same required places, so its score (j) is the original's.
          // skip too (30 Oct 2026): without it a keep-together pair whose once-only half was
          // done earlier failed the all-or-none check and the night came back 'no route'.
          // stage 'morning' (v62, midday on): the morning re-plan, rebuilt on the morning build.
          p0 = stage === 'morning'
            ? planDay({ ...days[0], light: false }, mSc, false, undefined, list.flatMap(u => u), skip0, { visits: vis, atMs: 0 })
            : planDay({ ...days[0], light: draftLight }, fcSc[0], false, undefined, list.flatMap(u => u), skip0, { visits: vis, atMs: 0 });
          st = p0.routes[0] ?? null;
        } else { pfUse(pfGood0, []); ({ p: p0, st, list } = planList([...req, ...want])); }
        await mark('plan0');
        let mcStats: any = phase2 ? pend.mc : null, mrStats: any = stage === 'morning' ? pend.mr : null, exStats: any = phase2 ? pend.ex : null, polStats: any = phase2 ? pend.pol : null;
        // The near-exhaustive search (planDay exact) over a plan's own stops, the
        // required ones and the next best places up to k (keep-together partners
        // added whole); more than 9 stops is not tried.
        const exactOver = (scores: any[], s: State, mustN: number[], k: number, from?: From, cap = EXACT_MAX_EXTENDS) => {
          const E = new Set<number>([...s.route.filter(v => nodes[v.n].free).map(v => v.n), ...mustN]);
          const addUnit = (x: number) => { for (const y of freeNodes) if (y === x || (nodes[x].together && nodes[y].together === nodes[x].together)) E.add(y); };
          [...E].forEach(addUnit);
          // Run config polish_fresh (lab, 2 Dec 2026, Phil: "Yes"): the shortlist of extra places
          // skips more entries of a place (subject group) the day already holds, so places not yet
          // in the day get the free slots (Teton Live Wed 2 Dec: repeat Cunningham / Snake River /
          // Teton Point entries filled them and Shane Cabins / North of Kelly were never tried while
          // T waited 110 min at Teton Point). Off = unchanged.
          const inGroups = new Set<number>([...E].map(x => nodes[x].group));
          // photo_first (6): ranked by tier x what a visit could still add, one entry a place.
          const pot = (x: number) => nodes[x].w * Math.max(0, best(x, 0) - (groupBase.get(nodes[x].group) ?? 0) / 250);
          const others0 = freeNodes.filter(x => !E.has(x) && !skip0.has(x) && !((cfg.polish_fresh || PF) && inGroups.has(nodes[x].group)))
            .sort((a, b) => (PF ? pot(b) - pot(a) : 0) || best(b, 0) - best(a, 0));
          const seenG = new Set<number>();
          const others = PF ? others0.filter(x => (seenG.has(nodes[x].group) ? false : (seenG.add(nodes[x].group), true))) : others0;
          for (const x of others) { if (E.size >= k) break; addUnit(x); }
          // Run config polish_max (v74, worksheet B1, 6 Nov 2026): the search gave up silently above
          // 9 stops, so polish_k 10 (Y) never polished. Default 9 keeps every earlier result; the
          // node cap (polish_cap) keeps a bigger search inside the CPU limit.
          if (E.size > Number(cfg.polish_max ?? 9)) return { E, pe: null, se: null };
          exactCap = cap;
          const pe = planDay({ ...days[0], light: draftLight }, scores, true, undefined, mustN, skip0, from, [...E]);
          exactCap = EXACT_MAX_EXTENDS;
          return { E, pe, se: pe.routes[0] ?? null };
        };
        // Polish (run config polish_k, 27 Oct 2026: the exact7 check found a better
        // day than the beam on 78% of days): keep the exact search's day when it
        // scores higher with the same required places.
        const polish = (scores: any[], p: DayPlan, s: State, mustN: number[], from?: From) => {
          const r = exactOver(scores, s, mustN, Number(cfg.polish_k), from, Number(cfg.polish_cap ?? 250_000));
          const short = cfg.lab_dbg ? [...r.E].map(x => nodes[x].name) : undefined;
          return r.se && r.pe && r.se.j > s.j + 1e-6 ? { p: r.pe, st: r.se, gain: r3(r.se.j - s.j), capped: !!r.pe.capped, short } : { p, st: s, gain: 0, capped: !!r.pe?.capped, short };
        };
        // B1 brute force (run config brute, v58, Phil 3 Nov 2026): every free place, every start
        // slot, the day's exact best for its score, starting from the plan in hand; used in
        // place of (or after) polish, same required places. brute_ms / brute_cap: per-search
        // time budget (default 1200 ms) and node cap; a stopped search keeps the best it found.
        const bruteOver = (scores: any[], p: DayPlan, s: State, mustN: number[], from?: From) => {
          const pb = planDay({ ...days[0], light: draftLight }, scores, true, undefined, mustN, skip0, from, undefined,
                             { inc: s, budgetMs: Number(cfg.brute_ms ?? 1200), cap: Number(cfg.brute_cap ?? 3_000_000) });
          const sb = pb.routes[0];
          const info = { tried: pb.brute?.tried ?? 0, ms: pb.ms, ...(pb.brute?.capped ? { capped: true } : {}) };
          return sb && sb !== s && sb.j > s.j + 1e-6 ? { p: pb, st: sb, gain: r3(sb.j - s.j), info } : { p, st: s, gain: 0, info };
        };
        if (nowReq && st) {
          // Re-plan now (v66): what is begun (or left for, mr_commit 'departure') by now stays; the
          // rest of today is re-planned on the now build (the cameras' majority and the airport
          // re-condition the odds from now), same required places (dropped from the end only if
          // they no longer fit).
          const askMs = Date.parse(body.at ?? new Date().toISOString());
          // Where Phil really is (v100, Tell T: "I'm at Oxbow", "running an hour late", "staying 30 more minutes"),
          // sent with the request as here {stop_id? | hotel?, late_min?, stay_min?}. Without it the plan's own clock stands.
          //  late_min: the plan is that far behind: what was begun or left for that long ago is where he is now; a
          //    visit still under way then ends that much later (bookings keep their times).
          //  stop_id: he is at that place now (begun visits elsewhere that had not ended are let go); stay_min: he
          //    leaves it (or the place the plan has him at) that many minutes from now.
          // v101: when the request does not carry it, it is read from the request's own row (planner_t_now.here, set by
          // planner_t_now_here), so the shared scheduler function does not have to pass it on.
          let hereIn: any = body.here && typeof body.here === 'object' ? body.here : null;
          if (!hereIn && !body.dry && body.req_id) hereIn = (await db.from('planner_t_now').select('here').eq('id', body.req_id).maybeSingle()).data?.here ?? null;
          const here = (hereIn && typeof hereIn === 'object' ? hereIn : null) as { stop_id?: string; hotel?: boolean; late_min?: number; stay_min?: number } | null;
          const lateMs = Math.max(0, Math.min(360, Number(here?.late_min ?? 0) || 0)) * 60000;
          const stayMin = Math.max(0, Math.min(600, Number(here?.stay_min ?? 0) || 0));
          const hereN = here?.hotel ? pos.get(days[0].endId!) : here?.stop_id != null ? pos.get(here.stop_id) : undefined;
          if (here?.stop_id != null && hereN == null) throw new Error('T does not know that place');
          const seenMs = askMs - lateMs;  // the plan's clock, as Phil is living it
          const leftBy = (v: { start: number; arrive: number; drive: number }) =>
            cfg.mr_commit === 'departure' ? p0.dayStart + (v.arrive - v.drive) * 60000 < seenMs : false;
          const slotMsN = SLOT * 60000, nowSlotMs = Math.round(askMs / slotMsN) * slotMsN;
          let before: From['visits'] = st.route.filter(v => p0.dayStart + v.start * 60000 < seenMs || leftBy(v))
            .map(v => ({ n: v.n, startMs: p0.dayStart + v.start * 60000, drive: v.drive, anchor: v.anchor, ...(v.len ? { len: v.len } : {}) }));
          let atMs = askMs, hereInfo: any = null;
          if (here && (lateMs || hereN != null || stayMin)) {
            const endOf = (v: From['visits'][number]) => v.startMs + (v.len ?? Math.ceil(nodes[v.n].dur / SLOT)) * slotMsN;
            if (hereN != null) {
              // At a named place: visits that had ended by now stay; one under way or left for elsewhere is let go.
              before = before.filter(v => v.anchor || v.n === hereN || endOf(v) <= askMs);
              // The plan's own visit there counts as this one only if it is under way or ended within the last 45 min
              // (back at a place he left hours ago = a new visit).
              const lastB = before.length ? before[before.length - 1] : null;
              const cur = lastB && lastB.n === hereN && !lastB.anchor && endOf(lastB) >= askMs - 45 * 60000 ? lastB : null;
              const leaveMs = nowSlotMs + Math.max(stayMin, cur ? 0 : SLOT) * 60000;
              if (cur) { if (stayMin || endOf(cur) < leaveMs) cur.len = Math.max(1, Math.round((Math.max(leaveMs, stayMin ? 0 : endOf(cur)) - cur.startMs) / slotMsN)); }
              else before.push({ n: hereN, startMs: nowSlotMs, drive: 0, anchor: false, len: Math.max(1, Math.round((leaveMs - nowSlotMs) / slotMsN)) });
              atMs = Math.max(askMs, endOf(before[before.length - 1]));
            } else {
              const last = before.length ? before[before.length - 1] : null;
              if (last && !last.anchor && endOf(last) > seenMs) {
                // Under way (or left for) on the plan's clock: it ends late by that much, or when he says he leaves.
                const endMs = stayMin ? nowSlotMs + stayMin * 60000 : endOf(last) + lateMs;
                const startMs = Math.max(last.startMs, Math.min(last.startMs + lateMs, endMs - slotMsN));
                last.len = Math.max(1, Math.round((endMs - startMs) / slotMsN)); last.startMs = startMs;
                atMs = Math.max(askMs, endMs);
              } else if (stayMin) atMs = nowSlotMs + stayMin * 60000;  // between stops: free that many minutes from now
            }
            hereInfo = { ...(hereN != null ? { at: nodes[hereN].name } : {}), ...(lateMs ? { late_min: lateMs / 60000 } : {}), ...(stayMin ? { stay_min: stayMin } : {}), free_at: new Date(atMs).toISOString() };
          }
          let l = list, pn: DayPlan | null = null, sn: State | null = null;
          const ghN = KEEP_GOD ? godHold(l, st, before, await voteHid(atMs)) : null;
          if (ghN) l = [...l, ...ghN.add];
          pfStep(nSc, atMs);
          for (;;) {
            pn = planDay({ ...days[0], light: false }, nSc, true, undefined, l.flatMap(mustOf), skip0, { visits: before, atMs });
            sn = pn.routes[0] ?? null;
            if (sn || !l.length) break;
            { const r = rescue(nSc, false, l.flatMap(mustOf), { visits: before, atMs }); if (r) { pn = r.p; sn = r.st; break; } }
            l = l.slice(0, -1);
          }
          let gain: number | null = null;
          if (cfg.polish_k && sn && pn) {
            const r = polish(nSc, pn, sn, l.flatMap(mustOf), { visits: before, atMs });
            gain = r.gain; pn = r.p; sn = r.st;
          }
          const kgN = godInfo(ghN, l, sn);
          if (ghN) l = l.filter(u => !ghN.add.includes(u));
          await mark('now');
          const { data: tt } = await db.rpc('t_truth', { p_trip: tripId, p_hr: new Date(Math.floor(atMs / 3600000) * 3600000).toISOString(), p_lat: mid.lat, p_lng: mid.lng });
          const show = (p: DayPlan, s: State) => s.route.filter(v => nodes[v.n].w > 0)
            .map(v => nodes[v.n].name + ' ' + new Date(p.dayStart + v.start * 60000).toISOString().slice(11, 16));
          const was = show(p0, st);
          // (tt.phil: Phil's own word on the peaks this hour, which t_truth puts above the cameras.)
          const nd: any = { asked_at: new Date(askMs).toISOString(), hidden: (tt as any)?.a ?? (tt as any)?.old ?? null, majority: (tt as any)?.a ?? null,
                            cams: (tt as any)?.cams ?? null, cams_hidden: (tt as any)?.cams_hidden ?? null, airport: (tt as any)?.airport ?? null,
                            ...((tt as any)?.phil != null ? { phil: (tt as any).phil } : {}), ...(hereInfo ? { here: hereInfo } : {}),
                            kept: before.length, was, ...(gain != null ? { polish: gain } : {}), ...(kgN ? { kept_god: kgN } : {}) };
          if (sn && pn) {
            const now = show(pn, sn);
            Object.assign(nd, { plan: now, changed: now.join('|') !== was.join('|'), dropped: list.length - l.length });
            p0 = pn; st = sn; list = l;
          } else nd.error = 'no route from now: the plan stands';
          const mr = { ...(today?.mr ?? {}), now: nd };
          // dry (v100, tests): the answer only; nothing is published or saved.
          if (body.dry) { nowOut = { ...nd, dry: true, visits: visitsOf(p0, st).map((v: any) => ({ name: v.name, stop_id: v.stop_id, booked: v.booked, start: v.start, end: v.end, drive_min: v.drive_min })) }; return null; }
          await publish('now', p0, st, { mr }, askMs);
          await saveToday(p0, st, list, 'now', mr);
          // One-pass Re-plan (v102, run config one_pass): the rest of the trip at once, planned around today's NEW plan
          // (planner_t_rest reads the plan just published: its visits still ahead start the week draft as done). An
          // error there never fails today's re-plan; the nightly draft still comes.
          if (cfg.one_pass && !lab) {
            const { data: rest, error: rErr } = await db.rpc('planner_t_rest', { p_trip: tripId, p_at: new Date(askMs).toISOString(), p_req: body.req_id ?? null });
            nd.rest = rErr ? { error: String(rErr.message ?? rErr).slice(0, 200) } : rest;
          }
          nowOut = nd;
          return null;
        }
        if (cfg.exact_k && st && !phase2) {
          // Proof check (run config exact_k, stats only, the plan is unchanged):
          // tomorrow's night plan vs the near-exhaustive search. A higher exact
          // score means the beam missed a better day.
          const { E, pe, se } = exactOver(fcSc[0], st, list.flatMap(mustOf), Number(cfg.exact_k));
          if (!pe) exStats = { skipped: `${E.size} stops` };
          else {
            const names = (s: State) => s.route.filter(v => nodes[v.n].w > 0).map(v => nodes[v.n].name + ' ' + new Date(p0.dayStart + v.start * 60000).toISOString().slice(11, 16));
            exStats = { k: E.size, beam_j: r3(st.j), exact_j: se ? r3(se.j) : null, gain: se ? r3(se.j - st.j) : null,
                        same_stops: se ? se.route.length === st.route.length && se.route.every(v => st.visited[v.n]) : null,
                        exact: se ? names(se) : null, beam: names(st), ms: pe.ms, extends: pe.extends, capped: pe.capped };
          }
        }
        if ((kind === 'mc1' || kind === 'mrmc') && st && !phase2) {
          // Monte Carlo (Phil, 27 Oct 2026): a few candidate plans for tomorrow
          // (the fm1 plan, its next-best routes, and tomorrow with each open ski
          // outing or none), each scored as tomorrow plus the rest of the week
          // played out in 51 weather versions: forecast days in the forecast's
          // own versions (one model each), later days in light-only versions
          // shuffled per day. In each version a quick stand-in fills every later
          // day with the best places per minute that fit its daylight (ski
          // outings once, gear window kept); a ski outing never done costs
          // MISS_PENALTY x its tier weight, and a candidate after which the days
          // left cannot hold every open ski outing is dropped first. Best mean
          // + 0.5 x CVaR wins.
          const tMc = performance.now(), S = 51;
          // Run config mc_outings caps the outing candidates (the best tomorrow, in their
          // usual order); default: every open outing.
          const outs = longs.filter((u, k) => !want.includes(u) && okOn(u, remaining[0]) && !held.includes(u) && !protBig.includes(u) && !mfAdd.includes(u)
                                            && !pfLow.includes(u) && !pfNoOut.includes(u) && !(pfBig.includes(u) && win[k][0] === 0));
          const candTag = (u: number[]) => (pfBig.includes(u) ? 'photo ' : 'outing ') + nodes[u[0]].name;
          // dyn_cands (run config, Phil 6 Dec 2026: "The plans should be absolutely dynamic and not preset"): besides T's own
          // best route and the ski outings, tomorrow's options include the best day built around EACH GOD / S place still
          // wanted that night (short or long, skied or not), made afresh from the night's state. A 4-hour place (the barns) is
          // otherwise cut early by the route search, which keeps routes of quick high-value stops.
          const dynU = cfg.dyn_cands && tierFirst
            ? open.filter(u => hiU(u) && okOn(u, remaining[0]) && !held.includes(u) && !req.includes(u) && !want.includes(u) && !outs.includes(u) && !u.every(x => skip.has(x)))
            : [];
          // ... and the best day holding EVERY GOD place still wanted (then every GOD and S place), lowest dropped only when
          // they do not all fit (planList drops from the end of the tier order). Sunday 6 Dec 2026: the barns, Snake River and
          // Glacier View fit in one clear day, but no one-place option grew into it.
          const dynOk = (u: number[]) => okOn(u, remaining[0]) && !held.includes(u) && !u.every(x => skip.has(x));
          const dynAll = cfg.dyn_cands && ladder
            ? [{ tag: 'all GOD', l: open.filter(u => dynOk(u) && u.some(x => levelOf(x) === 0)) },
               { tag: 'all GOD + S', l: open.filter(u => dynOk(u) && hiU(u)) }].filter(o => o.l.length > 1)
            : [];
          // photo_first (3): a candidate is polished before it is scored (photo_polish_cands false = as the beam left it).
          const pfPol = PF && !!cfg.polish_k && cfg.photo_polish_cands !== false;
          const polC = (p: DayPlan, s: State, l: number[][]) => { if (!pfPol) return { p, st: s }; const r = polish(fcSc[0], p, s, l.flatMap(mustOf)); return { p: r.p, st: r.st }; };
          const nOut = Number(cfg.mc_outings ?? Infinity);
          const keepOut = new Set([...outs].sort((a, b) => gainT[longs.indexOf(b)][0] - gainT[longs.indexOf(a)][0]).slice(0, nOut));
          // Best V per free node per later day per version (0-250), versions shuffled beyond the forecast.
          const makeVb = () => days.map((_, h) => {
            const p = looks[h], m = new Map<number, Uint8Array>();
            for (const x of freeNodes) {
              const b = new Uint8Array(S);
              for (let i = p.winLo; i <= p.winHi; i++) { const w = p.W(x, i); if (!w) continue; for (let k = 0; k < S; k++) { const v = w[k % w.length]; if (v > b[k]) b[k] = v; } }
              const sc = HEDGE ? hedgeOf(h) : h >= 1 ? LATER_W * farOf(h) : 1;
              if (sc !== 1) for (let k = 0; k < S; k++) b[k] = Math.round(b[k] * sc);
              if (h >= nFc) { const sh = new Uint8Array(S); for (let k = 0; k < S; k++) sh[k] = b[(k * 7 + h * 13) % S]; m.set(x, sh); } else m.set(x, b);
            }
            return m;
          });
          const cap = days.map((_, h) => freeNodes.map(x => (h === 0 ? 0 : winOn(h, [x]))));
          const onceUnits = [...unitsAll.values()].filter(u => u.some(x => nodes[x].once) && !covered(u) && (!winOf.size || remaining.some(td => unitInWin(u, td))));
          // s_outing_guard (run config, lab, 8 Dec 2026; Phil: "Yes test both"; needs tier_ladder; off = unchanged). Teton Live
          // draft 18142, Wed 9 Dec: the option with Jenny Lake (S, once-only, never shot; j -2.3) lost to 'place T.A. Moulton
          // Barn...' (j -36.6, the Monte Carlo expects Jenny missed in every version) on the ladder's GOD level (14.0 vs 9.3),
          // although the barns were already on that day's plan. Rule: a GOD place already being done cannot beat the last
          // chance at a never-shot GOD / S outing. 'Already being done' (a repeat; 8 Dec correction) = (a) marked got or nailed
          // (Phil's ticks), or (b) on today's T plan still ahead of the draft's start (rest_of.at; not yet happened); on the
          // bench (no ticks) a place with a value shot so far. A GOD place visited and missed is NOT a repeat (Phil, 1 Dec: "a
          // GOD visited and missed comes before an S not yet visited"): it is a new GOD place. For each open once-only GOD / S outing with no shot yet (sgUnits): the candidates that keep it are those
          // that miss it in at most s_guard_keep (0.25) of the Monte Carlo's weather versions, those that drop it miss it in
          // at least s_guard_drop (0.75) (share = versions where the outing is never done, counted in scoreCand; the same
          // misses its MISS_PENALTY part of j comes from). When both exist, a dropper with no NEW GOD place on its route
          // (a GOD place that is not a repeat and is not on any keeper's route too: a GOD place the keepers
          // also get is not what puts the dropper ahead) has its GOD level (and god_now
          // value) capped at the best keeper's, so it can no longer win on GOD; the next ladder levels decide. A dropper
          // that adds a new GOD place competes as before (GOD first). stats.mc.s_guard = {fired, outing, dropped}.
          const SG = !!cfg.s_outing_guard && ladder;
          const SG_KEEP = Number(cfg.s_guard_keep ?? 0.25), SG_DROP = Number(cfg.s_guard_drop ?? 0.75);
          const sgUnits = SG ? onceUnits.filter(u => hiU(u) && !u.every(x => skip.has(x)) && u.every(x => (groupBase.get(nodes[x].group) ?? 0) === 0)) : [];
          const sgKey = (u: number[]) => unitKey(u[0]);
          // (b) today's plan ahead: a draft (rest_of) reads T's newest published plan of rest_of.date made by rest_of.at
          // (rank 1; steps night / morning / early / now, as planner_t_rest_seed) and keeps its visits starting at or after
          // rest_of.at.
          const sgAhead = new Set<number>();
          if (SG && sgUnits.length && cfg.rest_of?.date) {
            const at = String(cfg.rest_of.at ?? new Date().toISOString());
            const { data: rs } = await db.from('solver_runs').select('id, params').eq('trip_id', tripId).eq('plan_date', String(cfg.rest_of.date))
              .eq('params->>planner', 'T').lte('created_at', at).order('created_at', { ascending: false }).limit(50);
            const r0 = ((rs ?? []) as any[]).find(r => ['night', 'morning', 'early', 'now'].includes(r.params?.step));
            if (r0) {
              const { data: ps } = await db.from('solver_plans').select('visits').eq('run_id', r0.id).eq('rank', 1);
              for (const p of (ps ?? []) as any[]) for (const v of (p.visits ?? []) as any[]) {
                const x = pos.get(v.stop_id); if (x != null && v.start && Date.parse(v.start) >= Date.parse(at)) sgAhead.add(nodes[x].group);
              }
            }
          }
          const sgRepeat = (x: number) => tickedGroups.has(nodes[x].group) || sgAhead.has(nodes[x].group) || (!ticks && (groupBase.get(nodes[x].group) ?? 0) > 0);
          const isGod = (x: number) => nodes[x].w > 0 && levelOf(x) === 0;
          const sGuard = <T,>(pool: T[], lvOf: (x: T) => number[], msOf: (x: T) => Record<string, number> | undefined,
                              routeOf: (x: T) => number[], tagOf: (x: T) => string) => {
            if (!SG) return { lvOf, stat: null as any };
            const capped = new Map<T, number[]>(), outing: string[] = [], dropped = new Set<string>();
            for (const u of sgUnits) {
              const sh = (x: T) => msOf(x)?.[sgKey(u)] ?? 0;
              const keep = pool.filter(x => sh(x) <= SG_KEEP), drop = pool.filter(x => sh(x) >= SG_DROP);
              if (!keep.length || !drop.length) continue;
              const kG = Math.max(...keep.map(x => lvOf(x)[0] ?? 0)), kN = Math.max(...keep.map(x => lvOf(x)[nLv] ?? 0));
              const keptG = new Set<number>(keep.flatMap(x => routeOf(x).filter(isGod).map(y => nodes[y].group)));
              const newGod = (y: number) => isGod(y) && !sgRepeat(y) && !keptG.has(nodes[y].group);
              const hit = drop.filter(x => !routeOf(x).some(newGod) && ((lvOf(x)[0] ?? 0) > kG || (GOD_NOW && (lvOf(x)[nLv] ?? 0) > kN)));
              if (!hit.length) continue;
              outing.push(uName(u));
              for (const x of hit) {
                const a = [...(capped.get(x) ?? lvOf(x))];
                a[0] = Math.min(a[0] ?? 0, kG); if (GOD_NOW) a[nLv] = Math.min(a[nLv] ?? 0, kN);
                capped.set(x, a); dropped.add(tagOf(x));
              }
            }
            const stat = { fired: outing.length > 0, outing, dropped: [...dropped] };
            return { lvOf: (x: T) => capped.get(x) ?? lvOf(x), stat };
          };
          // Z, week brute force (run config week_exact, v59, Phil 3 Nov 2026: "start building the
          // week brute force"): in each weather version the rest of the week is solved exactly
          // instead of by the quick stand-in below. Same model as the stand-in: every open place
          // on any later day or on none (keep-together places as one, on one day), each day's
          // size cap[h] (80% of daylight less 45 min, the gear window kept, 30 min a stop for
          // getting there), a subject counted once at its best over the week, every ski outing
          // never done costing MISS_PENALTY x its weight. Depth first from the stand-in's answer
          // (so never worse), cut by a bound: value so far, plus the best each undecided place
          // could add, filling the minutes left fractionally by value per minute, less the misses
          // already certain. week_cap (default 200k) stops a search; it then keeps the best found.
          const WEEK_CAP = Number(cfg.week_cap ?? 200_000), PEN = Number(cfg.miss_penalty ?? MISS_PENALTY);
          const capMax = cap.map(row => Math.max(0, ...row));
          const laterExact = (vb: Map<number, Uint8Array>[], k: number, bestG0: Map<number, number>, did0: Set<number>, greedyLater: number) => {
            const Hn = days.length;
            const elig = freeNodes.map((x, j) => ({ x, j })).filter(o => !skip.has(o.x) && !(nodes[o.x].once && did0.has(o.x)));
            const byKey = new Map<string, { x: number; j: number }[]>();
            for (const o of elig) { const key = nodes[o.x].together ? 't:' + nodes[o.x].together : 'n:' + o.x; byKey.set(key, [...(byKey.get(key) ?? []), o]); }
            const gainOn = (ms: { x: number }[], h: number) => ms.reduce((t, o) => t + nodes[o.x].w * Math.max(0, vb[h].get(o.x)![k] - (bestG0.get(nodes[o.x].group) ?? 0)) / 250, 0);
            const items = [...byKey.values()].map(ms => {
              const dur = ms.reduce((t, o) => t + nodes[o.x].dur + 30, 0);
              const ds: { h: number; c: number; g: number }[] = [];
              for (let h = 1; h < Hn; h++) { const c = Math.min(...ms.map(o => cap[h][o.j])); if (c > 0 && c >= dur) ds.push({ h, c, g: gainOn(ms, h) }); }
              ds.sort((a, b) => b.g - a.g);
              return { ms, dur, ds, ub: ds.length ? ds[0].g : 0, once: ms.some(o => nodes[o.x].once) };
            }).filter(it => it.ds.length && (it.ub > 0 || it.once));
            items.sort((a, b) => (Number(b.once) - Number(a.once)) || (b.ub / b.dur - a.ub / a.dur));
            const itemOf = new Map<number, number>();
            items.forEach((it, i) => it.ms.forEach(o => itemOf.set(o.x, i)));
            const suf = items.map((_, i) => items.map((it, q) => ({ it, q })).slice(i).sort((a, b) => b.it.ub / b.it.dur - a.it.ub / a.it.dur).map(o => o.q));
            const chosen = new Int8Array(items.length).fill(-1);
            const used = new Array(Hn).fill(0), lim = new Array(Hn).fill(Infinity);
            const bestG = new Map(bestG0);
            const unitW = onceUnits.map(u => u.reduce((t, x) => t + nodes[x].w, 0));
            const doneAt = (x: number, upto: number) => did0.has(x) || (itemOf.has(x) && itemOf.get(x)! < upto && chosen[itemOf.get(x)!] >= 0);
            // Misses already certain once items before i are decided (a place not offered counts as decided).
            const missed = (i: number, final: boolean) => {
              let p = 0;
              onceUnits.forEach((u, ui) => {
                if (u.some(x => !doneAt(x, items.length) && (final || !itemOf.has(x) || (itemOf.get(x)! < i && chosen[itemOf.get(x)!] < 0)))) p += PEN * unitW[ui];
              });
              return p;
            };
            let best = greedyLater, tried = 0, stopped = false;
            const dfs = (i: number, cur: number) => {
              if (stopped) return;
              if (++tried > WEEK_CAP) { stopped = true; return; }
              if (i === items.length) { const v = cur - missed(i, true); if (v > best + 1e-9) best = v; return; }
              let room = 0;
              for (let h = 1; h < Hn; h++) room += Math.max(0, Math.min(capMax[h], lim[h]) - used[h]);
              let b = 0;
              for (const q of suf[i]) { const it = items[q]; if (it.dur <= room) { b += it.ub; room -= it.dur; } else { b += it.ub * room / it.dur; break; } }
              if (cur + b - missed(i, false) <= best + 1e-9) return;
              const it = items[i];
              for (const d of it.ds) {
                if (used[d.h] + it.dur > Math.min(lim[d.h], d.c)) continue;
                let g = 0; const undo: [number, number | undefined][] = [];
                for (const o of it.ms) {
                  const gr = nodes[o.x].group, vv = vb[d.h].get(o.x)![k], pb = bestG.get(gr) ?? 0;
                  if (vv > pb) { g += nodes[o.x].w * (vv - pb) / 250; undo.push([gr, bestG.get(gr)]); bestG.set(gr, vv); }
                }
                const ol = lim[d.h]; used[d.h] += it.dur; lim[d.h] = Math.min(ol, d.c); chosen[i] = d.h;
                dfs(i + 1, cur + g);
                used[d.h] -= it.dur; lim[d.h] = ol; chosen[i] = -1;
                for (let q = undo.length - 1; q >= 0; q--) { const [gr, pv] = undo[q]; if (pv === undefined) bestG.delete(gr); else bestG.set(gr, pv); }
                if (stopped) return;
              }
              dfs(i + 1, cur);
            };
            dfs(0, 0);
            return { later: best, gain: best - greedyLater, tried, capped: stopped };
          };
          // mc_walk (run config, 30 Nov 2026, Phil's week walk-through): a once-only outing counts as done only in
          // the weather versions where it comes out good (V >= GOOD); in the others it stays wanted (Phil marks it
          // Missed and T plans it again), so skiing Jenny Lake on a day every forecast calls hidden no longer looks
          // like it frees a later day.
          const mcWalk = !!cfg.mc_walk;
          // photo_first (4): in the stand-in a long place (an outing or a long photo place) gets ONE later day, the one the
          // outing-day search gives it once tomorrow is the candidate's (day sizes kept, lowest tier left out first). Before,
          // the stand-in tried a long place again on every later day at no cost, so "the barns can go later" always looked
          // nearly as good as the barns on the clear day.
          const laterDay = (st: State) => {
            const m = new Map<number, number>();
            if (!PF) return m;
            const ks2 = longs.map((u, k) => k).filter(k => !longs[k].some(x => st.visited[x]));
            const nD = days.length;
            const os2 = outingSearch({ nDays: nD, dur: ks2.map(k => durOf(longs[k])), tw: ks2.map(k => twS(longs[k])),
                                       win: ks2.map(k => win[k].slice(0, nD).map((w, i) => (i === 0 ? 0 : w))), gain: ks2.map(k => gainT[k].slice(0, nD)),
                                       tierFirst, leaveAny: true, maxCalls: 50000 });
            ks2.forEach((k, q) => { for (const x of longs[k]) m.set(x, os2.assign[q] ?? -1); });
            for (const u of longs) if (u.some(x => st.visited[x])) for (const x of u) m.set(x, -1);
            return m;
          };
          const scoreCand = (c: { p: DayPlan; st: State }, vb: Map<number, Uint8Array>[]) => {
            const later = laterDay(c.st);
            const tot = new Float32Array(S);
            const lvSum: number[] = new Array(nLv).fill(0);
            let godNow = 0;
            const we = cfg.week_exact ? { better: 0, gain: 0, tried: 0, capped: 0 } : null;
            const sgMiss = sgUnits.map(() => 0);
            for (let k = 0; k < S; k++) {
              const bestG = new Map<number, number>(groupBase);
              const did = new Set<number>(freeNodes.filter(x => done(x)));
              let v = 0;
              for (const r of c.st.route) {
                const x = r.n; if (nodes[x].w <= 0) continue;
                const w = c.p.W(x, Math.round(r.start / SLOT)); const val0 = w ? w[k % w.length] : 0;
                const g = nodes[x].group, prev = bestG.get(g) ?? 0;
                if (tierFirst) { const lv = levelOf(x); if (lv >= 0) lvSum[lv] += nodes[x].w * Math.max(0, val0 - prev) / 250; if (lv === 0) godNow += nodes[x].w * Math.max(0, val0 - prev) / 250; }
                v += nodes[x].w * Math.max(0, val0 - prev) / 250; bestG.set(g, Math.max(prev, val0));
                if (!mcWalk || !nodes[x].once || val0 >= GOOD) did.add(x);
              }
              const v0 = v, bestG0 = we ? new Map(bestG) : bestG, did0 = we ? new Set(did) : did;
              for (let h = 1; h < days.length; h++) {
                const opts = freeNodes.map((x, j) => ({ x, j })).filter(o => !skip.has(o.x) && !(nodes[o.x].once && did.has(o.x)) && cap[h][o.j] > 0 && (!later.has(o.x) || later.get(o.x) === h))
                  .map(o => { const g = nodes[o.x].group, gain = nodes[o.x].w * Math.max(0, vb[h].get(o.x)![k] - (bestG.get(g) ?? 0)) / 250;
                              const d = nodes[o.x].dur + (PF && nodes[o.x].dur >= 90 ? 0 : 30), lvl = PF ? (later.has(o.x) && !hiN(o.x) ? 1.5 : levelOf(o.x) < 0 ? 9 : levelOf(o.x)) : 0;  // GOD, S, then the day's lower outing, then A, B, C
                              return { ...o, gain, d, lvl, r: gain / d }; })
                  .filter(o => o.gain > 0 || nodes[o.x].once).sort((a, b) => (a.lvl - b.lvl) || b.r - a.r);
                let used = 0;
                for (const o of opts) {
                  const d = o.d; if (used + d > cap[h][o.j]) continue;
                  if (MCD) { o.gain = nodes[o.x].w * Math.max(0, vb[h].get(o.x)![k] - (bestG.get(nodes[o.x].group) ?? 0)) / 250; if (o.gain <= 0 && !nodes[o.x].once) continue; }
                  used += d; v += o.gain;
                  if (!mcWalk || !nodes[o.x].once || vb[h].get(o.x)![k] >= GOOD) did.add(o.x);
                  if (tierFirst) { const lv = levelOf(o.x); if (lv >= 0) lvSum[lv] += o.gain; }
                  const g = nodes[o.x].group; bestG.set(g, Math.max(bestG.get(g) ?? 0, vb[h].get(o.x)![k]));
                }
              }
              for (const u of onceUnits) if (!u.every(x => did.has(x))) v -= Number(cfg.miss_penalty ?? MISS_PENALTY) * u.reduce((t, x) => t + nodes[x].w, 0);
              sgUnits.forEach((u, q) => { if (!u.every(x => did.has(x))) sgMiss[q]++; });
              if (we) {
                const r = laterExact(vb, k, bestG0, did0, v - v0);
                v = v0 + r.later;
                we.tried += r.tried; if (r.capped) we.capped++; if (r.gain > 1e-9) { we.better++; we.gain += r.gain; }
              }
              tot[k] = v;
            }
            const m1 = metric(tot), m0 = SG ? { ...m1, ms: Object.fromEntries(sgUnits.map((u, q) => [sgKey(u), r3(sgMiss[q] / S)])) } : m1;
            const m = tierFirst ? { ...m0, lv: [...lvSum.map(v => v / S), ...(GOD_NOW ? [godNow / S] : [])] } : m0;
            return we ? { ...m, we: { better: we.better, gain: r3(we.gain / S), tried: we.tried, capped: we.capped } } : m;
          };
          // Every ski outing must still fit after tomorrow: a candidate that leaves
          // more outings than the days after it can hold is out (Phil: every place
          // is a must-do), whatever the weather says.
          // tier_protect (run config, 29 Nov 2026, Phil: "The first things that get dropped are by lowest tier"): a candidate
          // that spends tomorrow on an outing also has to leave room for every open outing of a HIGHER tier than its own
          // lowest one (31 Dec 2024 test week: Taggart & Bradley (B) took two ski days after hidden-peak misses and Jenny
          // Lake (A) was never planned). A day with no outing is unaffected: GOD / S still come first.
          const tierProtect = tierFirst && !!cfg.tier_protect;
          const outTier = (st: State) => {
            let lo = Infinity;
            for (const v of st.route) for (const u of longs) if (u.includes(v.n)) lo = Math.min(lo, Math.max(...u.map(x => nodes[x].ws)));
            return lo;
          };
          // missed_first (2): a candidate whose lower-tier outing takes tomorrow from a missed GOD / S place that has a fair
          // chance tomorrow and would fit without it is out (its name goes to stats.missed_first.mc_dropped).
          const mfBlocks = (st: State) => {
            for (const m of mfUnits) {
              if (m.some(x => st.visited[x])) continue;
              const km = longs.indexOf(m), dm = durOf(m), wm = twU(m);
              if (!mfFair(m, 0) || win[km][0] < dm) continue;
              let hi = 0; const low: string[] = [];
              for (const v of st.route) {
                if (nodes[v.n].w <= 0) continue;
                const lu = longs.find(u => u.includes(v.n));
                if (lu && twU(lu) < wm) { low.push(nodes[v.n].name); continue; }
                if (nodes[v.n].ws > wm || lu) hi += nodes[v.n].dur;
              }
              if (low.length && hi + dm <= win[km][0]) return low.join(' + ') + ' over ' + m.map(x => nodes[x].name).filter((x, i, a) => a.indexOf(x) === i).join(' + ');
            }
            return null;
          };
          const fitsLater = (st: State) => {
            if (mfUnits.length) { const b = mfBlocks(st); if (b) { if (!mfDbg.mc_dropped.includes(b)) mfDbg.mc_dropped.push(b); return false; } }
            const lo = tierProtect ? outTier(st) : Infinity;
            // photo_first (5): by tier letter (B above C), counting the candidate's once-only outings.
            let loR = Infinity;
            if (PF) for (const v of st.route) for (const u of longs0) if (u.includes(v.n)) loR = Math.min(loR, rankU(u));
            const keepU = (u: number[]) => !tierFirst || hiU(u) || (lo < Infinity && Math.max(...u.map(x => nodes[x].ws)) > lo) || (loR < Infinity && rankU(u) > loR);
            // v103: a place whose window has closed (no date left from tomorrow's on) cannot be fitted anywhere: not counted.
            const left = longs.filter(u => keepU(u) && !u.every(x => st.visited[x]) && (!winOf.size || remaining.some(td => unitInWin(u, td))));
            const used = remaining.map(() => 0);
            // Same 200k cap as the outing-day search (run config mc_fit_steps); past it, keep the candidate.
            let steps = 0;
            const place = (k: number): boolean => {
              if (k === left.length || ++steps > Number(cfg.mc_fit_steps ?? 200000)) return true;
              const u = left[k], d = durOf(u), wk = winRaw[longs.indexOf(u)];
              for (let i = 1; i < remaining.length; i++) {
                if (used[i] + d > wk[i]) continue;
                used[i] += d; const ok = place(k + 1); used[i] -= d;
                if (ok) return true;
              }
              return false;
            };
            return place(0);
          };
          if (!cfg.split_mc) {
            if (pfPol) ({ p: p0, st } = polC(p0, st, list) as { p: DayPlan; st: State });
            const cands: { p: DayPlan; st: State; tag: string; list: number[][] }[] = [{ p: p0, st, tag: 'fm1', list }];
            const sameSet = (a: State, b: State) => a.route.length === b.route.length && a.route.every(v => b.visited[v.n]);
            for (const alt of p0.routes.slice(1, 6)) {
              if (cands.length >= 3) break;
              if (!cands.some(c => sameSet(c.st, alt))) cands.push({ p: p0, st: alt, tag: 'alt', list });
            }
            const tryList = (l: number[][], tag: string) => {
              const r0 = planList(l, !!cfg.dyn_cands && tag.startsWith('all ')), r = r0.st ? { ...polC(r0.p, r0.st, r0.list), list: r0.list } : r0;
              if (r.st && !cands.some(c => sameSet(c.st, r.st!))) cands.push({ p: r.p, st: r.st, tag, list: r.list });
            };
            tryList([...req], 'no outing');
            if (tierFirst && [...req, ...want].some(u => !hiU(u))) tryList([...req, ...want].filter(hiU), 'big only');
            for (const u of outs) if (keepOut.has(u)) tryList([...req, u], candTag(u));
            for (const u of dynU) tryList([...req, u], 'place ' + uName(u));
            for (const o of dynAll) {
              const n0 = cands.length; tryList([...req, ...o.l.filter(u => !req.includes(u))], o.tag);
              if (cfg.lab_dbg) console.log('DYNDBG', o.tag, o.l.map(uName).join(' / '), 'added', cands.length > n0);
            }
            if (cfg.lab_dbg) console.log('DYNDBG dynAll', dynAll.length, 'dynU', dynU.map(uName).join(' / '));
            await mark('cands');
            const vb = makeVb();
            await mark('vb');
            const ok = cands.filter(c => fitsLater(c.st));
            await mark('fits');
            const pool = ok.length ? ok : cands.slice(0, 1);
            const scored = pool.map(c => ({ c, m: scoreCand(c, vb) }));
            const sg = sGuard(scored, x => (x.m as any).lv as number[], x => (x.m as any).ms, x => x.c.st.route.map(v => v.n), x => x.c.tag);
            const pick = (tierFirst ? tierKeep(scored, sg.lvOf) : scored).reduce((a, b) => (b.m.j > a.m.j ? b : a));
            mcStats = { dropped: cands.length - pool.length, cands: scored.map(x => ({ tag: x.c.tag, j: r3(x.m.j), mean: r3(x.m.mean), ...(tierFirst ? { lv: ((x.m as any).lv as number[]).map(r3) } : {}), ...(SG ? { ms: (x.m as any).ms } : {}), stops: x.c.st.route.filter(v => nodes[v.n].w > 0).map(v => nodes[v.n].name), ...((x.m as any).we ? { we: (x.m as any).we } : {}) })),
                        chose: pick.c.tag, ms: Math.round(performance.now() - tMc), ...(godNowStat ? { god_now: godNowStat } : {}), ...(sg.stat ? { s_guard: sg.stat } : {}) };
            p0 = pick.c.p; st = pick.c.st; list = pick.c.list;
          } else {
            // split_mc: the same candidates in the same order, one heavy step per request,
            // kept in sets.pending (stage 'cands'): first the fm1 plan and its next-best
            // routes, then their scores, then each other candidate (planned and scored),
            // then the pick, rebuilt exactly from its visits. Scores use tomorrow's
            // values (looks[0], the same day and forecast as every candidate's plan).
            const ser = (p: DayPlan, s: State, l: number[][], tag: string) => ({ tag,
              visits: s.route.map(v => ({ id: nodes[v.n].id, startMs: p.dayStart + v.start * 60000, start: v.start, drive: v.drive, anchor: v.anchor })),
              units: l.map(u => mustOf(u).map(x => nodes[x].id)) });
            const lite = (c: any) => {
              const visited: boolean[] = new Array(nodes.length).fill(false);
              const route = (c.visits as any[]).map(v => { const x = pos.get(v.id)!; visited[x] = true; return { n: x, start: v.start }; });
              return { p: looks[0], st: { route, visited } as unknown as State };
            };
            const sameIds = (c: any, s: State) => c.visits.length === s.route.length && s.route.every(v => (c.visits as any[]).some(w => w.id === nodes[v.n].id));
            const saveMc = async (cs: any[], todo: any[]) => {
              const pending = { night: n, stage: 'cands', visits: st!.route.map(v => ({ id: nodes[v.n].id, startMs: p0.dayStart + v.start * 60000, drive: v.drive, anchor: v.anchor })),
                                units: list.map(u => mustOf(u).map(x => nodes[x].id)), cands: cs, todo, ms: (stage === 'cands' ? pend.ms ?? 0 : 0) + Math.round(performance.now() - tMc),
                                ...(loStat ? { lo: loStat } : {}) };
              // v102: a chained draft (run config chain) goes straight on to its next Monte Carlo step too.
              const chainMc = (draft || (lab && !live)) && cfg.chain === true, tMcSave = new Date().toISOString();
              await db.from('replay_run_state').update({ sets: { ...(ks.sets ?? {}), pending }, status: chainMc ? 'planning' : 'idle', note: null,
                                                          ...(chainMc ? { started_at: tMcSave } : {}), updated_at: tMcSave })
                .eq('run_id', runId).eq('kind', kind);
              if (chainMc) {
                const go = fetch(SELF_URL(), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ run_id: runId, kind }) })
                  .then(r => r.body?.cancel()).catch(() => {});
                (globalThis as any).EdgeRuntime?.waitUntil?.(go);
              }
              return null;
            };
            const scoreLite = (c: any, vb: Map<number, Uint8Array>[]) => {
              const l = lite(c), m = scoreCand(l, vb);
              c.fits = fitsLater(l.st); c.m = { j: m.j, mean: m.mean, ...(tierFirst ? { lv: (m as any).lv } : {}), ...(SG ? { ms: (m as any).ms } : {}) }; if ((m as any).we) c.we = (m as any).we;
              c.stops = l.st.route.filter(v => nodes[v.n].w > 0).map(v => nodes[v.n].name);
            };
            let cs: any[], todo: any[];
            if (stage !== 'cands') {
              if (pfPol) ({ p: p0, st } = polC(p0, st, list) as { p: DayPlan; st: State });
              cs = [ser(p0, st, list, 'fm1')];
              for (const alt of p0.routes.slice(1, 6)) {
                if (cs.length >= 3) break;
                if (!cs.some(c => sameIds(c, alt))) cs.push(ser(p0, alt, list, 'alt'));
              }
              const ids = (l: number[][]) => l.map(u => u.map(x => nodes[x].id));
              todo = [{ tag: 'no outing', units: ids(byTier([...req])) },
                ...(tierFirst && [...req, ...want].some(u => !hiU(u)) ? [{ tag: 'big only', units: ids(byTier([...req, ...want].filter(hiU))) }] : []),
                ...outs.filter(u => keepOut.has(u)).map(u => ({ tag: candTag(u), units: ids(byTier([...req, u])) })),
                ...dynU.map(u => ({ tag: 'place ' + uName(u), units: ids(byTier([...req, u])) })),
                ...dynAll.map(o => ({ tag: o.tag, units: ids(byTier([...req, ...o.l.filter(u => !req.includes(u))])) }))];
              if (cfg.lab_dbg) console.log('DYNDBG split', dynAll.map(o => o.tag + ': ' + o.l.map(uName).join(' / ')).join(' || '));
              await mark('cands');
              // Round-trip through JSON so the next step sees exactly what a saved stage holds.
              if (!goOn()) return await saveMc(cs, todo);
              cs = JSON.parse(JSON.stringify(cs)); todo = JSON.parse(JSON.stringify(todo));
            } else { cs = pend.cands as any[]; todo = pend.todo as any[]; }
            // Each day search is its own step (planList's retries with one place fewer
            // included, same order), and a request starts another only while the
            // slowest so far still fits in mc_budget_ms (default 800). The steps do not
            // depend on how they are grouped, so results are the same.
            const tB = performance.now(), budget = Number(cfg.mc_budget_ms ?? 800);
            let vbL: Map<number, Uint8Array>[] | null = null;
            const getVb = () => (vbL ??= makeVb());
            for (const c of cs) if (!c.m) scoreLite(c, getVb());
            const unitIds = (l: number[][]) => l.map(u => u.map(x => nodes[x].id));
            let k = 0, searched = 0, slowest = 0;
            while (k < todo.length) {
              if (searched && performance.now() - tB + slowest > budget) break;
              const l = (todo[k].units as string[][]).map(u => u.map(id => pos.get(id)!));
              const t1 = performance.now();
              let pp = planDay({ ...days[0], light: draftLight }, fcSc[0], true, undefined, l.flatMap(mustOf), skip0);
              let ss = pp.routes[0] ?? null;
              // dyn_cands: as planList does, the exact search gets a try before a place is dropped (the route search missed
              // barns + Snake River + Glacier View on Sun 6 Dec 2026, which fit with hours to spare).
              rescueRan = false;
              if (!ss && l.length && cfg.dyn_cands && todo[k].tag.startsWith('all ')) { const r = rescue(fcSc[0], draftLight, l.flatMap(mustOf), undefined, true); if (r) { pp = r.p; ss = r.st; } }
              if (!ss && l.length && LOF) { const r = loRescue(fcSc[0], draftLight, l); if (r) { pp = r.p; ss = r.st; } }
              searched++; slowest = Math.max(slowest, performance.now() - t1);
              if (cfg.lab_dbg) console.log('DYNDBG try', todo[k].tag, '|', l.map(uName).join(' / '), '| found', !!ss, ss ? ss.route.map(v => nodes[v.n].name + '@' + v.start).join(', ') : '');
              if (!ss && l.length) { todo[k] = { ...todo[k], units: unitIds(cutOne(l)) }; continue; }
              const pc = ss ? polC(pp, ss, l) : null;
              if (pc && !cs.some(c => sameIds(c, pc.st))) { const c = ser(pc.p, pc.st, l, todo[k].tag); scoreLite(c, getVb()); cs.push(c); }
              k++;
            }
            await mark('fits');
            if (k < todo.length) return await saveMc(cs, todo.slice(k));
            const ok = cs.filter(c => c.fits);
            const pool = ok.length ? ok : cs.slice(0, 1);
            const sg = sGuard(pool, c => (c.m.lv ?? []) as number[], c => c.m.ms, c => (c.visits as any[]).map(v => pos.get(v.id)!).filter(x => x != null), c => c.tag);
            const pick = (tierFirst ? tierKeep(pool, sg.lvOf) : pool).reduce((a, b) => (b.m.j > a.m.j ? b : a));
            mcStats = { dropped: cs.length - pool.length, cands: pool.map(c => ({ tag: c.tag, j: r3(c.m.j), mean: r3(c.m.mean), ...(tierFirst ? { lv: ((c.m.lv ?? []) as number[]).map(r3) } : {}), ...(SG ? { ms: c.m.ms } : {}), stops: c.stops, ...(c.we ? { we: c.we } : {}) })),
                        chose: pick.tag, ms: (pend?.ms ?? 0) + Math.round(performance.now() - tMc), ...(godNowStat ? { god_now: godNowStat } : {}), ...(sg.stat ? { s_guard: sg.stat } : {}) };
            const vis = (pick.visits as any[]).map(v => ({ n: pos.get(v.id)!, startMs: v.startMs, drive: v.drive, anchor: v.anchor }));
            list = (pick.units as string[][]).map(u => u.map(id => pos.get(id)!));
            p0 = planDay({ ...days[0], light: draftLight }, fcSc[0], false, undefined, list.flatMap(u => u), skip0, { visits: vis, atMs: 0 });
            st = p0.routes[0] ?? null;
          }
          await mark('mc');
        }
        const save = async (stg: string) => {
          const pending = { night: n, stage: stg, visits: st!.route.map(v => ({ id: nodes[v.n].id, startMs: p0.dayStart + v.start * 60000, drive: v.drive, anchor: v.anchor })),
                            units: list.map(u => mustOf(u).map(x => nodes[x].id)), mc: mcStats, ex: exStats, pol: polStats, ...(mrStats ? { mr: mrStats } : {}), ...(pfDbg && cfg.lab_dbg ? { pf: pfDbg } : {}),
                            ...(loStat ? { lo: loStat } : {}) };
          // Drafts chain their own steps (v77, worksheet C5, 6 Nov 2026): instead of waiting for the next
          // 20-s tick, a draft marks its next step as planning and calls itself; the tick skips planning
          // steps and resets one stuck for 2 min, so a lost call costs only that wait.
          const chain = (draft || (lab && !live)) && cfg.chain === true; // lab bench too (29 Nov 2026); off by default until a quiet-bench test shows it helps (6 Nov: 11 min vs 5 under load)
          const now = new Date().toISOString();
          await db.from('replay_run_state').update({ sets: { ...(ks.sets ?? {}), pending }, status: chain ? 'planning' : 'idle', note: null,
                                                      ...(chain ? { started_at: now } : {}), updated_at: now })
            .eq('run_id', runId).eq('kind', kind);
          if (chain) {
            const go = fetch(SELF_URL(), {
              method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ run_id: runId, kind }),
            }).then(r => r.body?.cancel()).catch(() => {});
            (globalThis as any).EdgeRuntime?.waitUntil?.(go);
          }
          return null;
        };
        if (split && !phase2 && (cfg.polish_k || cfg.brute) && st && !goOn()) return await save('mc');
        const pastNight = stage === 'night' || stage === 'morning';
        if (cfg.polish_k && st && !pastNight) {
          const r = polish(fcSc[0], p0, st, list.flatMap(mustOf));
          polStats = { night: r.gain, ...(r.capped ? { night_capped: true } : {}), ...(r.short ? { night_short: r.short } : {}) }; p0 = r.p; st = r.st;
        }
        if (cfg.brute && st && !pastNight) {
          const r = bruteOver(fcSc[0], p0, st, list.flatMap(mustOf));
          polStats = { ...(polStats ?? {}), brute_night: r.gain, brute_night_info: r.info }; p0 = r.p; st = r.st;
        }
        // photo_first (7): fill. A lower outing joins a good photo day only in time the photo plan leaves free.
        if (PF && pfGood0 && st && !pastNight && pfLow.length) {
          const sunS = Math.ceil((sunrise(days[0].date, mid.lat, mid.lng, tz) - p0.dayStart) / (SLOT * 60000));
          const lvPlan = (p: DayPlan, s: State) => {
            const lv: number[] = new Array(5).fill(0), bg = new Map<number, number>(groupBase);
            for (const r of s.route) {
              const x = r.n; if (nodes[x].w <= 0) continue;
              const w = p.W(x, Math.round(r.start / SLOT)); let m = 0; if (w) { for (const v of w) m += v; m /= w.length; }
              const g = nodes[x].group, prev = bg.get(g) ?? 0, L = 5 - rankN(x);
              if (L >= 0 && L < 5) lv[L] += nodes[x].w * Math.max(0, m - prev) / 250;
              bg.set(g, Math.max(prev, m));
            }
            return lv;
          };
          const fill: { name: string; added: boolean; why?: string }[] = [];
          const cand = pfLow.filter(u => okOn(u, remaining[0]) && !held.includes(u)).sort((a, b) => rankU(b) - rankU(a) || val(b, 0) - val(a, 0));
          for (const u of cand) {
            if (u.some(x => st!.visited[x])) continue;
            const s0: State = st!, add: number[] = mustOf(u), cur: number[] = s0.route.filter(v => nodes[v.n].free).map(v => v.n), E: number[] = [...new Set([...cur, ...add])];
            if (E.length > Number(cfg.polish_max ?? 9)) { fill.push({ name: uName(u), added: false, why: 'day is full' }); continue; }
            exactCap = Number(cfg.polish_cap ?? 250_000);
            const pe: DayPlan = planDay({ ...days[0], light: draftLight }, fcSc[0], true, undefined, [...new Set([...list.flatMap(mustOf), ...E])], skip, undefined, E);
            exactCap = EXACT_MAX_EXTENDS;
            const se: State | null = pe.routes.find(r => E.every(x => r.visited[x])) ?? null;
            if (!se) { fill.push({ name: uName(u), added: false, why: 'no room' }); continue; }
            if (se.route.some(v => add.includes(v.n) && Math.round(v.start / SLOT) < sunS)) { fill.push({ name: uName(u), added: false, why: 'only before sunrise' }); continue; }
            const a = lvPlan(p0, st!), b = lvPlan(pe, se), L = 5 - rankU(u);
            let lost = -1; for (let i = 0; i < L; i++) if (b[i] < a[i] - Number(cfg.photo_fill_tol ?? 0.25)) { lost = i; break; }
            if (lost >= 0) { fill.push({ name: uName(u), added: false, why: 'costs ' + ['GOD', 'S', 'A', 'B', 'C'][lost] + ' ' + r3(a[lost] - b[lost]) }); continue; }
            p0 = pe; st = se; fill.push({ name: uName(u), added: true });
          }
          pfUse(true, st!.route.map(v => v.n));
          if (fill.length) polStats = { ...(polStats ?? {}), fill };
        }
        // Live: the morning step comes hours later, so the night plan is always saved here.
        if (split && !pastNight && st && ((live && !draft) || !goOn())) { if (!draft) await publish('night', p0, st); return await save('night'); }
        // Look before you leave (v69): 15 min before the plan's first departure, on a build made for that
        // time; re-plans from there (what is begun or left for is kept), same required places.
        const dawnAt = sunrise(days[0].date, mid.lat, mid.lng, tz) - LOOK_BEFORE_SUNRISE_MIN * 60000;
        const departAt = () => {
          if (!st || !st.route.length) return null;
          const v = st.route[0], dep = p0.dayStart + (v.arrive - v.drive) * 60000;
          return Math.floor((dep - DEPART_LOOK_MIN * 60000) / 300000) * 300000;
        };
        const departStep = async (atMs: number, key = 'depart') => {
          const LEAD = 1 + WX + FOG + FADE + SUN;
          let id = (blds ?? []).find(x => x.replay_day_id === horizon[0].dayId && x.kind === depKind && x.lead === LEAD && x.look_at && Date.parse(x.look_at) === atMs)?.id as string | undefined;
          if (!id) {
            // Direct connection: the API stops a statement at 8 s and a build takes ~10 s.
            const t = performance.now();
            const sql = postgres(Deno.env.get('SUPABASE_DB_URL')!, { max: 1, prepare: false });
            try {
              const rows = await sql`select public.replay_build(${horizon[0].dayId}::bigint, ${depKind}::text, ${LEAD}::int, ${new Date(atMs).toISOString()}::timestamptz) id`;
              id = rows[0].id as string;
            } finally { await sql.end(); }
            tWait += performance.now() - t;
          }
          const sc = await scoresOf(id!);
          if (!sc.length) throw new Error('empty depart build');
          const leftBy = (v: { start: number; arrive: number; drive: number }) =>
            cfg.mr_commit === 'departure' ? p0.dayStart + (v.arrive - v.drive) * 60000 < atMs : false;
          const before = st!.route.filter(v => p0.dayStart + v.start * 60000 < atMs || leftBy(v))
            .map(v => ({ n: v.n, startMs: p0.dayStart + v.start * 60000, drive: v.drive, anchor: v.anchor }));
          let l = list, pp: DayPlan | null = null, sp: State | null = null;
          const ghD = KEEP_GOD ? godHold(l, st!, before, await truthHid(atMs)) : null;
          if (ghD) l = [...l, ...ghD.add];
          pfStep(sc, atMs);
          for (;;) {
            pp = planDay({ ...days[0], light: false }, sc, true, undefined, l.flatMap(mustOf), skip0, { visits: before, atMs });
            sp = pp.routes[0] ?? null;
            if (sp || !l.length) break;
            { const r = rescue(sc, false, l.flatMap(mustOf), { visits: before, atMs }); if (r) { pp = r.p; sp = r.st; break; } }
            l = l.slice(0, -1);
          }
          if (cfg.polish_k && sp && pp) {
            const r = polish(sc, pp, sp, l.flatMap(mustOf), { visits: before, atMs });
            polStats = { ...(polStats ?? {}), [key]: r.gain, ...(r.capped ? { [key + '_capped']: true } : {}) }; pp = r.p; sp = r.st;
          }
          const kgD = godInfo(ghD, l, sp);
          if (ghD) l = l.filter(u => !ghD.add.includes(u));
          await mark(key);
          const { data: look } = await db.from('replay_hidden_truth').select('hr, hidden').eq('trip_id', tripId)
            .gte('hr', new Date(atMs - 3600000).toISOString()).lte('hr', new Date(atMs).toISOString()).order('hr', { ascending: false }).limit(1);
          const show = (p: DayPlan, s: State) => s.route.filter(v => nodes[v.n].w > 0)
            .map(v => nodes[v.n].name + ' ' + new Date(p.dayStart + v.start * 60000).toISOString().slice(11, 16));
          const was = show(p0, st!);
          const dd: any = { look_at: new Date(atMs).toISOString(), before_dawn: atMs < dawnAt, hidden: look?.[0]?.hidden ?? null, kept: before.length, was, ...(kgD ? { kept_god: kgD } : {}) };
          if (sp && pp) {
            const now = show(pp, sp);
            Object.assign(dd, { plan: now, changed: now.join('|') !== was.join('|'), dropped: list.length - l.length });
            p0 = pp; st = sp; list = l;
          } else dd.error = 'no route from the depart look: the plan stands';
          if (key === 'depart') mrStats = { ...(mrStats ?? {}), depart: dd };
          else mrStats = { ...(mrStats ?? {}), [key]: [...((mrStats ?? {})[key] ?? []), dd] };
        };
        let departDone = false;
        if (departOn && st && !draft && stage !== 'morning') {
          const at = departAt();
          if (at != null && at < dawnAt) { await departStep(at); departDone = true; }
        }
        // clear_hold at the morning looks (30 Nov 2026): the night picks a ski day on the evening forecast, but on the
        // cloudy outing days of the bench it was the dawn look (airport / cameras) that turned it hopeless (Jenny Lake
        // ~50% at night, ~9% at dawn), and the re-plan kept the night's required places. So each morning re-plan holds
        // a once-only outing that needs the peaks when, on the morning build, its best moment today is below clear_min,
        // nothing of it is begun, it is not its last chance, and every open outing still fits on the days after today.
        // A held outing is no candidate today (heldOn). Off = unchanged.
        const lookHold = (l: number[][], sc: any[], before: { n: number }[], tag: string): number[][] => {
          if (!cfg.clear_hold || !l.length || !sc.length) return l;
          const cmin = Number(cfg.clear_min ?? 0.3);
          const keyOf = (u: number[]) => u.join(',');
          const outs = [...unitsAll.values()].filter(u => !covered(u) && durOf(u) >= 90 && u.some(x => nodes[x].once) && !u.some(x => cloudOk.has(nodes[x].id)));
          const outKeys = new Set(outs.map(keyOf)), today = new Set(l.map(keyOf)), begun = new Set(before.map(v => v.n));
          const cand = l.filter(u => outKeys.has(keyOf(u)) && !u.some(x => begun.has(x)));
          if (!cand.length) return l;
          const pz = planDay({ ...days[0], light: false }, sc, false);
          const bestZ = (u: number[]) => { let b = 0; for (const x of u) for (let i = pz.winLo; i <= pz.winHi; i++) { const w = pz.W(x, i); if (!w) continue; let t = 0; for (const v of w) t += v; b = Math.max(b, t / w.length / 250); } return b; };
          const fits = (L: number[][]) => {
            const used = remaining.map(() => 0); let steps = 0;
            const place = (k: number): boolean => {
              if (k === L.length || ++steps > 200000) return true;
              const u = L[k], d = durOf(u);
              for (let i = 1; i < remaining.length; i++) {
                if (used[i] + d > winOn(i, u)) continue;
                used[i] += d; const ok = place(k + 1); used[i] -= d;
                if (ok) return true;
              }
              return false;
            };
            return place(0);
          };
          const later = outs.filter(u => !today.has(keyOf(u)));
          const hold: number[][] = [];
          clearDbg = clearDbg ?? [];
          for (const u of cand) {
            const nm = u.map(x => nodes[x].name).filter((x, i, a) => a.indexOf(x) === i).join(' + '), v0 = Math.round(bestZ(u) * 1000) / 1000;
            const say = (why: string) => clearDbg!.push({ name: nm, v0, why: tag + ': ' + why });
            if (lastDay(u) <= 0) { say('last chance'); continue; }
            if (days[0].notes && u.some(x => days[0].notes!.mustG.has(nodes[x].group))) { say('note'); continue; }
            if (v0 >= cmin) { say('good enough'); continue; }
            if (!fits([...later, ...hold, u])) { say('no room later'); continue; }
            hold.push(u); for (const x of u) heldOn.set(x, remaining[0]); say('held');
          }
          return hold.length ? l.filter(u => !hold.includes(u)) : l;
        };
        if ((kind === 'mr1' || kind === 'mrmc') && st && !draft && stage !== 'morning') {
          // Morning-of replan (Phil, 27 Oct 2026): the night's plan (v3, or the one
          // Monte Carlo chose) stands up to 30 min before sunrise; then the planner
          // sees whether the peaks are hidden (the airport or the camera, the
          // latest report in the hour before) and re-plans the rest of the day on
          // the morning build, with the same required places (dropped from the
          // end only if they no longer fit).
          if (!mSc.length) throw new Error('morning build missing');
          const atMs = dawnAt;
          // mr_commit 'departure' (27 Oct 2026, the first full test lost the sunrise
          // shot on 50 of 97 clear mornings): a visit you have already left for at
          // the look is kept too; without it the replan restarts from where you were.
          const leftBy = (v: { start: number; arrive: number; drive: number }) =>
            cfg.mr_commit === 'departure' ? p0.dayStart + (v.arrive - v.drive) * 60000 < atMs : false;
          const before = st.route.filter(v => p0.dayStart + v.start * 60000 < atMs || leftBy(v))
            .map(v => ({ n: v.n, startMs: p0.dayStart + v.start * 60000, drive: v.drive, anchor: v.anchor }));
          let l = lookHold(list, mSc, before, 'dawn'), pm: DayPlan | null = null, sm: State | null = null;
          const ghM = KEEP_GOD ? godHold(l, st, before, await truthHid(atMs)) : null;
          if (ghM) l = [...l, ...ghM.add];
          pfStep(mSc, atMs);
          for (;;) {
            pm = planDay({ ...days[0], light: false }, mSc, true, undefined, l.flatMap(mustOf), skip0, { visits: before, atMs });
            sm = pm.routes[0] ?? null;
            if (sm || !l.length) break;
            { const r = rescue(mSc, false, l.flatMap(mustOf), { visits: before, atMs }); if (r) { pm = r.p; sm = r.st; break; } }
            l = l.slice(0, -1);
          }
          if (cfg.polish_k && sm && pm) {
            const r = polish(mSc, pm, sm, l.flatMap(mustOf), { visits: before, atMs });
            polStats = { ...(polStats ?? {}), morning: r.gain, ...(r.capped ? { morning_capped: true } : {}) }; pm = r.p; sm = r.st;
          }
          if (cfg.brute && sm && pm) {
            const r = bruteOver(mSc, pm, sm, l.flatMap(mustOf), { visits: before, atMs });
            polStats = { ...(polStats ?? {}), brute_morning: r.gain, brute_morning_info: r.info }; pm = r.p; sm = r.st;
          }
          const kgM = godInfo(ghM, l, sm);
          if (ghM) l = l.filter(u => !ghM.add.includes(u));
          await mark('morning');
          const { data: look } = await db.from('replay_hidden_truth').select('hr, hidden').eq('trip_id', tripId)
            .gte('hr', new Date(atMs - 3600000).toISOString()).lte('hr', new Date(atMs).toISOString()).order('hr', { ascending: false }).limit(1);
          const show = (p: DayPlan, s: State) => s.route.filter(v => nodes[v.n].w > 0)
            .map(v => nodes[v.n].name + ' ' + new Date(p.dayStart + v.start * 60000).toISOString().slice(11, 16));
          mrStats = { ...(mrStats ?? {}), look_at: new Date(atMs).toISOString(), hidden: look?.[0]?.hidden ?? null, kept: before.length, night: show(p0, st), ...(kgM ? { kept_god: kgM } : {}) };
          if (sm && pm) {
            const morning = show(pm, sm);
            mrStats = { ...mrStats, morning, changed: morning.join('|') !== mrStats.night.join('|'), dropped: list.length - l.length };
            p0 = pm; st = sm;
            if (middayOn || earlyOn || departOn) list = l;
          } else mrStats.error = 'no morning route: the night plan stands';
        }
        // Leaving after the dawn look: the look before you leave follows it.
        if (departOn && !departDone && st && !draft && stage !== 'morning') {
          const at = departAt();
          if (at != null && at > dawnAt) await departStep(at);
        }
        if (earlyOn && st) {
          // Camera look (v65, Phil 5 Nov 2026): the morning plan stands until the first camera pictures
          // after sunrise; then the majority of the cameras and the airport re-conditions the odds from an
          // hour later and the rest of the day is re-planned on the early build, same required places
          // (dropped from the end only if they no longer fit). Visits begun (or left for, mr_commit
          // 'departure') by then are kept, so the sunrise spot stays. Live: the dawn re-plan goes to the
          // app now and is saved (stage 'morning'); the tick calls again once the pictures are in.
          if (stage !== 'morning' && (live || (split && !goOn()))) {
            if (live) { await publish('morning', p0, st, mrStats ? { mr: mrStats } : {}); await saveToday(p0, st, list, 'morning', mrStats); await chainRest(); }
            return await save('morning');
          }
          if (!eSc.length) throw new Error('early build missing');
          const { data: ea, error: eaE } = await db.rpc('replay_early_at', { p_trip: tripId, p_date: days[0].date });
          if (eaE) throw eaE;
          const atMs = Date.parse(ea as string);
          const leftBy = (v: { start: number; arrive: number; drive: number }) =>
            cfg.mr_commit === 'departure' ? p0.dayStart + (v.arrive - v.drive) * 60000 < atMs : false;
          const before = st.route.filter(v => p0.dayStart + v.start * 60000 < atMs || leftBy(v))
            .map(v => ({ n: v.n, startMs: p0.dayStart + v.start * 60000, drive: v.drive, anchor: v.anchor }));
          let l = lookHold(list, eSc, before, 'cameras'), pe: DayPlan | null = null, se: State | null = null;
          const ghE = KEEP_GOD ? godHold(l, st, before, await voteHid(atMs)) : null;
          if (ghE) l = [...l, ...ghE.add];
          pfStep(eSc, atMs);
          for (;;) {
            pe = planDay({ ...days[0], light: false }, eSc, true, undefined, l.flatMap(mustOf), skip0, { visits: before, atMs });
            se = pe.routes[0] ?? null;
            if (se || !l.length) break;
            { const r = rescue(eSc, false, l.flatMap(mustOf), { visits: before, atMs }); if (r) { pe = r.p; se = r.st; break; } }
            l = l.slice(0, -1);
          }
          if (cfg.polish_k && se && pe) {
            const r = polish(eSc, pe, se, l.flatMap(mustOf), { visits: before, atMs });
            polStats = { ...(polStats ?? {}), early: r.gain, ...(r.capped ? { early_capped: true } : {}) }; pe = r.p; se = r.st;
          }
          const kgE = godInfo(ghE, l, se);
          if (ghE) l = l.filter(u => !ghE.add.includes(u));
          await mark('early');
          const { data: tt } = await db.rpc('t_truth', { p_trip: tripId, p_hr: new Date(Math.floor(atMs / 3600000) * 3600000).toISOString(), p_lat: mid.lat, p_lng: mid.lng });
          const show = (p: DayPlan, s: State) => s.route.filter(v => nodes[v.n].w > 0)
            .map(v => nodes[v.n].name + ' ' + new Date(p.dayStart + v.start * 60000).toISOString().slice(11, 16));
          const was = show(p0, st);
          const ed: any = { look_at: new Date(atMs).toISOString(), hidden: (tt as any)?.a ?? (tt as any)?.old ?? null, majority: (tt as any)?.a ?? null,
                            cams: (tt as any)?.cams ?? null, cams_hidden: (tt as any)?.cams_hidden ?? null, airport: (tt as any)?.airport ?? null, kept: before.length, ...(kgE ? { kept_god: kgE } : {}) };
          if (se && pe) {
            const now = show(pe, se);
            Object.assign(ed, { plan: now, changed: now.join('|') !== was.join('|'), dropped: list.length - l.length });
            p0 = pe; st = se; list = l;
          } else ed.error = 'no early route: the morning plan stands';
          mrStats = { ...(mrStats ?? {}), early: ed };
        }
        if (middayOn && st) {
          // Midday re-plan (v62, Phil 4 Nov 2026): the morning plan stands until local noon; then
          // the latest report on the peaks (the hour before noon) re-conditions the odds from 13:00
          // and the afternoon is re-planned on the midday build, same required places (dropped from
          // the end only if they no longer fit). A visit already left for at noon is kept
          // (mr_commit 'departure'). With split on, the morning plan is saved first (stage 'morning').
          if (split && stage !== 'morning' && !goOn()) return await save('morning');
          const atMs = zonedToUtc(days[0].date, 12 * 60, tz);
          const leftBy = (v: { start: number; arrive: number; drive: number }) =>
            cfg.mr_commit === 'departure' ? p0.dayStart + (v.arrive - v.drive) * 60000 < atMs : false;
          const before = st.route.filter(v => p0.dayStart + v.start * 60000 < atMs || leftBy(v))
            .map(v => ({ n: v.n, startMs: p0.dayStart + v.start * 60000, drive: v.drive, anchor: v.anchor }));
          let l = list, pd: DayPlan | null = null, sd: State | null = null;
          const ghMd = KEEP_GOD ? godHold(l, st, before, await truthHid(atMs)) : null;
          if (ghMd) l = [...l, ...ghMd.add];
          pfStep(dSc, atMs);
          for (;;) {
            pd = planDay({ ...days[0], light: false }, dSc, true, undefined, l.flatMap(mustOf), skip0, { visits: before, atMs });
            sd = pd.routes[0] ?? null;
            if (sd || !l.length) break;
            { const r = rescue(dSc, false, l.flatMap(mustOf), { visits: before, atMs }); if (r) { pd = r.p; sd = r.st; break; } }
            l = l.slice(0, -1);
          }
          if (cfg.polish_k && sd && pd) {
            const r = polish(dSc, pd, sd, l.flatMap(mustOf), { visits: before, atMs });
            polStats = { ...(polStats ?? {}), midday: r.gain, ...(r.capped ? { midday_capped: true } : {}) }; pd = r.p; sd = r.st;
          }
          const kgMd = godInfo(ghMd, l, sd);
          if (ghMd) l = l.filter(u => !ghMd.add.includes(u));
          await mark('midday');
          const { data: look } = await db.from('replay_hidden_truth').select('hr, hidden').eq('trip_id', tripId)
            .gte('hr', new Date(atMs - 3600000).toISOString()).lte('hr', new Date(atMs).toISOString()).order('hr', { ascending: false }).limit(1);
          const show = (p: DayPlan, s: State) => s.route.filter(v => nodes[v.n].w > 0)
            .map(v => nodes[v.n].name + ' ' + new Date(p.dayStart + v.start * 60000).toISOString().slice(11, 16));
          const was = show(p0, st);
          const md: any = { look_at: new Date(atMs).toISOString(), hidden: look?.[0]?.hidden ?? null, kept: before.length, ...(kgMd ? { kept_god: kgMd } : {}) };
          if (sd && pd) {
            const now = show(pd, sd);
            Object.assign(md, { plan: now, changed: now.join('|') !== was.join('|'), dropped: list.length - l.length });
            p0 = pd; st = sd;
          } else md.error = 'no midday route: the morning plan stands';
          mrStats = { ...(mrStats ?? {}), midday: md };
        }
        if (hourlyOn && st) {
          const fromH = Number(cfg.hourly_from ?? 9), toH = Number(cfg.hourly_to ?? 15), maxN = Number(cfg.hourly_max ?? 2);
          const ats: number[] = [];
          for (let h = fromH; h <= toH; h++) ats.push(zonedToUtc(days[0].date, h * 60, tz));
          const { data: hv } = await db.from('replay_hidden_vote').select('hr, hidden').eq('trip_id', tripId)
            .gte('hr', new Date(ats[0] - 2 * 3600000).toISOString()).lte('hr', new Date(ats[ats.length - 1]).toISOString());
          const voteAt = new Map<number, boolean>((hv ?? []).map((r: any) => [Date.parse(r.hr), !!r.hidden]));
          let prev = voteAt.get(ats[0] - 2 * 3600000) ?? null, done = 0, skipped = 0;
          const flips: string[] = [];
          for (const at of ats) {
            const cur = voteAt.get(at - 3600000) ?? null;
            if (cur != null && prev != null && cur !== prev) {
              flips.push(new Date(at).toISOString().slice(11, 16) + (cur ? ' hidden' : ' clear'));
              if (done < maxN && st) {
                if (reqBudget > 0 && !goOn()) skipped++;
                else { await departStep(at, 'hourly'); done++; }
              }
            }
            if (cur != null) prev = cur;
          }
          mrStats = { ...(mrStats ?? {}), hourly_flips: flips, hourly_done: done, ...(skipped ? { hourly_skipped: skipped } : {}) };
        }
        // own_days (run config, 30 Nov 2026, Phil: test "you doing your own list for a day, and Accept versus not
        // accepting"): on these trip days Phil does not take T's plan: the day is his own itinerary, its rated stops at
        // their own times. T's plan for the day is kept in stats.own_day; the evening marks and what counts as shot
        // come from what he did, and T plans the following days from there. Bench only (walk).
        let ownDay: any = null;
        if (walk && Array.isArray(cfg.own_days) && (cfg.own_days as string[]).includes(String(days[0].tripDate ?? days[0].date))) {
          const own = ownOf(days[0]).filter(o => nodes[o.n!].w > 0 || o.s.time_locked);
          const route: Visit[] = own.map(o => {
            const start = (zonedToUtc(days[0].date, o.min!, tz) - p0.dayStart) / 60000;
            return { n: o.n!, arrive: start, start, end: start + nodes[o.n!].dur, drive: Number(o.s.drive_override_minutes ?? 0), anchor: !!o.s.time_locked };
          }).sort((a, b) => a.start - b.start);
          const visited = new Uint8Array(nodes.length); for (const v of route) visited[v.n] = 1;
          ownDay = { t_plan: st ? st.route.filter(v => nodes[v.n].w > 0).map(v => nodes[v.n].name) : [], did: route.filter(v => nodes[v.n].w > 0).map(v => nodes[v.n].name) };
          st = { ...(st ?? ({} as State)), route, visited, mean: 0, drive: route.reduce((t, v) => t + v.drive, 0), t: route.length ? route[route.length - 1].end : 0 } as State;
        }
        const winSt = winOf.size ? winStatsOf(list, st) : null;  // v103: before tonight's visits count as done
        // miss_good (run config, lab bench only, 1 Dec 2026, Phil: redo the miss-a-top-stop test): the FIRST visit of the week
        // to a GOD / S place that the truth says was a good shot, on a night with 2+ trip days after it, is missed (not shot,
        // not seen, marked Missed it); stats.missed keeps its name, truth and date, so the later nights show whether T goes back.
        // The miss_seed test (3 Nov) picked a night by hash and mostly fell on hidden days or the last days: void.
        const missDone = !!(ks.sets as any)?.miss_done;
        let missInfo: any = null;
        if (st && cfg.miss_good && !cfg.publish && truthN && !missDone && run.nights - 1 - n >= 2) {
          for (const v of st.route) {
            if (nodes[v.n].w < 5) continue;
            const t = truthAt(truthN, { n: v.n, startMs: p0.dayStart + v.start * 60000 });
            if (t >= GOOD) { missedNode = v.n; missInfo = { name: nodes[v.n].name, id: nodes[v.n].id, truth: r2(t / 250), date: days[0].tripDate ?? days[0].date, night: n }; break; }
          }
        } else if (st && !cfg.miss_good) missedNode = pickMissed(st.route);
        if (st) for (const v of st.route) if (v.n !== missedNode) seenIds.add(nodes[v.n].id);
        nextSets = { seen: [...seenIds], ...((missDone || missInfo) ? { miss_done: true, miss: missInfo ?? (ks.sets as any)?.miss } : {}) } as any;
        // missed_first: every rated place visited so far this week (sets.seen keeps only the ticks + the last night on the
        // walk path, so a miss two nights back would be forgotten).
        if (cfg.missed_first) (nextSets as any).visited = [...new Set<string>([...(((ks.sets as any)?.visited ?? []) as string[]), ...(st ? st.route.filter(v => nodes[v.n].w > 0).map(v => nodes[v.n].id) : [])])];
        if (walk) {
          // The evening marks (walk): each rated visit of the day, scored on the truth at its time.
          const nailAt = Number(cfg.walk_nail ?? 0.9), goodAt = 0.6;
          const tk: Record<string, { s: string; v: number }> = { ...walkTicks };
          const marked: any[] = [], bad: string[] = [];
          const onceDone = new Set<number>(rated.map((r, i) => (onceIds.has(r.stop_id) && walkTicks[r.stop_id] ? find(i) : -1)).filter(g => g >= 0));
          const byTog = new Map<string, number>();
          for (const v of st?.route ?? []) {
            const nd = nodes[v.n]; if (nd.w <= 0) continue;
            const t0 = walkTicks[nd.id];
            // Checks: a nailed place planned again; a once-only place repeated; a keep-together group split.
            if (tickedGroups.has(nd.group) && rated.some((r, i) => find(i) === nd.group && walkTicks[r.stop_id]?.s === 'nailed')) bad.push('nailed again: ' + nd.name);
            if (nd.once && onceDone.has(nd.group)) bad.push('once-only repeated: ' + nd.name);
            if (nd.together) byTog.set(nd.together, (byTog.get(nd.together) ?? 0) + 1);
            if (v.n === missedNode || !truthN) continue;
            const t = truthAt(truthN, { n: v.n, startMs: p0.dayStart + v.start * 60000 }) / 250;
            const s = t >= nailAt ? 'nailed' : t >= goodAt ? 'got' : null;
            marked.push({ name: nd.name, truth: r2(t), mark: s ?? 'missed', was: t0?.s ?? null });
            if (!s || t0?.s === 'nailed') continue;
            if (s === 'nailed' || !t0 || t > (t0.v ?? 0)) tk[nd.id] = { s, v: r2(t) };
          }
          for (const [key, k] of byTog) {
            const all = nodes.filter(x => x.together === key && x.free).length;
            if (k < all) bad.push('together split: ' + key);
          }
          walkStats = { marked, bad, nailed: Object.values(tk).filter(x => x.s === 'nailed').length, got: Object.values(tk).filter(x => x.s === 'got').length };
          (nextSets as any).ticks = tk;
        }
        if (st) await publish(draft ? 'week' : earlyOn ? 'early' : 'morning', p0, st, mrStats ? { mr: mrStats } : {});
        if (st && !draft) await saveToday(p0, st, list, earlyOn ? 'early' : 'morning', mrStats);
        // Camera look chains the rest of the trip (run config early_rest, with one_pass): as a Re-plan now does, the
        // published camera re-plan starts a rest-of-trip draft seeded from it (planner_t_rest), so a place the cameras
        // made unlikely today is wanted again on a later day at once, not at the next forecast refresh. Off = as before.
        // An error there never fails the camera look.
        if (st && !draft && earlyOn) { const rest = await chainRest(); if (rest) mrStats = { ...(mrStats ?? {}), rest }; }
        return record(st ? routeOf(p0, st) : [], {
          predicted: st ? r3(st.mean) : null, drive_minutes: st ? Math.round(st.drive) : null, visits: st ? visitsOf(p0, st) : [],
          stats: { members: fcB[0]?.members ?? 51, required: req.length, wanted: want.length, kept: list.length, open: open.length,
                   ms: p0.ms, ...(winSt ? { windows: winSt } : {}), ...(clearDbg ? { clear_hold: clearDbg } : {}), ...(protDbg ? { protect_big: protDbg } : {}), ...(pfDbg ? { photo_first: pfDbg } : {}), ...(mfDbg ? { missed_first: mfDbg } : {}), ...(oracleMiss != null ? { oracle: { missing: oracleMiss } } : {}), ...(ownDay ? { own_day: ownDay } : {}), ...(mustRescued ? { must_rescued: mustRescued } : {}), ...(dynTries || dynSkipped ? { dyn_rescue: { tried: dynTries, skipped: dynSkipped } } : {}), ...(loStat ? { last_outing: loStat } : {}), ...(exStats ? { exact: exStats } : {}), ...(polStats ? { polish: polStats } : {}), ...(mcStats ? { mc: mcStats } : {}), ...(mrStats ? { mr: mrStats } : {}), ...(st ? {} : { error: 'no route', why: whyNot(days[0]) }) },
        });
      };
      let shot: Record<string, number>;
      if (kind === 'fm1' || kind === 'mc1' || kind === 'mr1' || kind === 'mrmc') {
        const cs = await coverPlan();
        if (body.now) {
          if (!body.dry) await db.from('planner_t_now').update({ status: nowOut?.error ? 'error' : 'done', done_at: new Date().toISOString(), result: nowOut ?? null,
                                                  note: nowOut?.error ?? null }).eq('id', body.req_id);
          return json({ ok: true, now: nowOut, run_id: runId, kind, night: n });
        }
        if (!cs) return json({ ok: true, partial: 'night plan saved; the morning step comes next', run_id: runId, kind, night: n });
        shot = cs;
      }
      else if (kind === 'blk') { await mark('climb'); shot = improveWeek('blocks'); }
      else if (kind === 'imp') { await mark('climb'); shot = improveWeek('free'); }
      else if (kind === 'fc3') shot = plan(days.length, h => fcSc[h], false, fcB[0]!.members);
      else if (kind === 'fc1') shot = plan(1, h => fcSc[h], false, fcB[0]!.members);
      else if (kind === 'lt3') shot = plan(days.length, h => ltSc[h], true, 51);
      else if (kind === 'hs3') shot = plan(days.length, h => trSc[h], false, 1);
      else if (kind === 'my') {
        const own = ownOf(days[0]);
        shot = record(own.map(o => ({ n: o.n!, startMs: zonedToUtc(days[0].date, o.min!, tz) })), {
          drive_minutes: days[0].own.reduce((t: number, s: any) => t + (s.drive_override_minutes ?? 0), 0),
          visits: own.map(o => ({ stop_id: o.s.id, name: o.s.name, start: new Date(zonedToUtc(days[0].date, o.min!, tz)).toISOString(), rated: nodes[o.n!].w > 0 })),
          stats: { own_stops: days[0].own.length, rated: own.filter(o => nodes[o.n!].w > 0).length },
        });
      } else return json({ ok: false, error: `unknown plan ${kind}` }, 400);
      row.stats = { ...(row.stats ?? {}), t: { loaded: Math.round(tLoaded - tReq), wait: Math.round(tWait), light: Math.round(tLight), done: Math.round(performance.now() - tReq) } };
      const { error: rErr } = await db.from('replay_run_days').upsert(row, { onConflict: 'run_id,night,kind' });
      if (rErr) throw rErr;
      // chain_nights (v102, one-pass Re-plan): a draft starts its next night itself (the step marked planning and the run
      // moved on in one go, so the tick never sees an idle step to start twice; one that gets no answer is reset by the
      // tick after 2 min and then planned as usual). The last night ends idle and the tick closes the run.
      const chainN = (draft || (lab && !live)) && cfg.chain_nights === true && runId != null && n + 1 < run.nights && ((cfg.kinds ?? []) as any[]).length === 1;
      const tEnd = new Date().toISOString();
      await db.from('replay_run_state').update({ night: n + 1, state: shot, ...(nextSets ? { sets: nextSets } : {}), status: chainN ? 'planning' : 'idle', note: null,
                                                  ...(chainN ? { started_at: tEnd } : {}), updated_at: tEnd })
        .eq('run_id', runId).eq('kind', kind);
      if (chainN) {
        const { data: moved } = await db.from('replay_runs').update({ night: n + 1, updated_at: tEnd }).eq('id', runId).eq('night', n).eq('status', 'running').select('id');
        if (moved?.length) {
          const go = fetch(SELF_URL(), {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ run_id: runId, kind }),
          }).then(r => r.body?.cancel()).catch(() => {});
          (globalThis as any).EdgeRuntime?.waitUntil?.(go);
        } else await db.from('replay_run_state').update({ status: 'idle', updated_at: tEnd }).eq('run_id', runId).eq('kind', kind).eq('night', n + 1);
      }
      return json({ ok: true, run_id: runId, kind, night: n, realized: row.realized, predicted: row.predicted, ...(chainN ? { chained: n + 1 } : {}) });
    }

    // ---- One replay day ----
    const fcScores = fcSc[0], trScores = trSc[0], lightScores = ltSc[0], fcBuild = fcB[0]!;
    const day = days[0];
    const fc = planDay({ ...day, light: false }, fcScores);
    const lt = planDay({ ...day, light: true }, lightScores);
    const hs = planDay({ ...day, light: false }, trScores);
    const rows: any[] = [];
    const add = (plan: string, p: DayPlan | null, st: State | null, extra: any = {}) => {
      if (!p || !st) { rows.push({ replay_day_id: dayId, config: cfgName, plan, predicted: null, realized: null, stats: { error: 'no route' } }); return; }
      rows.push({
        replay_day_id: dayId, config: cfgName, plan, predicted: Math.round(st.mean * 1000) / 1000,
        realized: Math.round(evalVisits(hs, routeOf(p, st)) * 1000) / 1000, drive_minutes: Math.round(st.drive),
        visits: visitsOf(p, st), stats: { members: p === lt ? 51 : (p === hs ? 1 : fcBuild.members), ms: p.ms, routes: p.routes.length, ...extra },
      });
    };
    add('forecast', fc, fc.routes[0] ?? null);
    add('light', lt, lt.routes[0] ?? null);
    add('hindsight', hs, hs.routes[0] ?? null);

    // My day: the trip day's own rated stops at their time_labels.
    const own = ownOf(day);
    const ownVisits = own.map(o => ({ n: o.n!, startMs: zonedToUtc(day.date, o.min!, tz) }));
    const fcIdx = (ms: number) => Math.round((ms - fc.dayStart) / (SLOT * 60000));
    let predicted = 0;
    {
      const best = new Map<number, Uint8Array>();
      const M = fcBuild.members ?? 1;
      const tot = new Float32Array(M);
      for (const v of ownVisits) {
        if (nodes[v.n].w <= 0) continue;
        const w = fc.W(v.n, fcIdx(v.startMs)); if (!w) continue;
        const g = nodes[v.n].group, prev = best.get(g);
        for (let k = 0; k < M; k++) tot[k] += nodes[v.n].w * gain(g, w[k], prev?.[k]) / 250;
        best.set(g, prev ? Uint8Array.from(prev, (x, k) => Math.max(x, w[k])) : w);
      }
      predicted = metric(tot).mean;
    }
    rows.push({
      replay_day_id: dayId, config: cfgName, plan: 'my_day', predicted: Math.round(predicted * 1000) / 1000,
      realized: Math.round(evalVisits(hs, ownVisits) * 1000) / 1000,
      drive_minutes: day.own.reduce((t: number, s: any) => t + (s.drive_override_minutes ?? 0), 0),
      visits: own.map(o => ({ stop_id: o.s.id, name: o.s.name, start: new Date(zonedToUtc(day.date, o.min!, tz)).toISOString(), rated: nodes[o.n!].w > 0 })),
      stats: { own_stops: day.own.length, rated: own.filter(o => nodes[o.n!].w > 0).length, earliest: day.earliestMin, latest: day.latestMin },
    });

    const { error: wErr } = await db.from('replay_results').upsert(rows, { onConflict: 'replay_day_id,config,plan' });
    if (wErr) throw wErr;
    await db.from('replay_days').update({ status: 'done', note: null, updated_at: new Date().toISOString() }).eq('id', dayId);
    return json({ ok: true, day_id: dayId, config: cfgName, results: rows.map(r => ({ plan: r.plan, predicted: r.predicted, realized: r.realized, drive: r.drive_minutes })) });
  } catch (e) {
    const msg = String((e as any)?.message ?? e);
    // Re-plan now: an error marks the request only, never the run.
    if (dryReq) return json({ ok: false, error: msg }, 500);
    if (nowReqId != null) { await db.from('planner_t_now').update({ status: 'error', note: msg.slice(0, 300), done_at: new Date().toISOString() }).eq('id', nowReqId); return json({ ok: false, error: msg }, 500); }
    if (runId != null) await db.from('replay_run_state').update({ status: 'error', note: msg.slice(0, 300), updated_at: new Date().toISOString() }).eq('run_id', runId).eq('kind', kindOf);
    else if (dayId != null) await db.from('replay_days').update({ status: 'error', note: msg.slice(0, 300), updated_at: new Date().toISOString() }).eq('id', dayId);
    return json({ ok: false, error: msg }, 500);
  }
});
