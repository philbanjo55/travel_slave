// Plain words for T's numbers (Phil, 3 Nov 2026: "smart, usable, understandable").
//
// One chance per stop, everywhere: T's own (the p_good on T's plans: "your day" = rank 0, T's
// plan = rank 1), shown as a verdict with its reason, never as a bare %:
//   Good bet  = a good shot in at least half of T's forecasts
//   Long shot = in some of them
//   Skip      = in (almost) none
// A day is scored as the good shots T expects of the big subjects (GOD + S): the sum of their
// chances, so 2 Good bets at 4 of 6 = 1.3 good shots. The week adds the days up.
//
// T may publish its own counts and reasons on a visit (n_fc, n_good, why, move_why) and its
// own day totals on a run (stats.n_fc, exp_big, exp_big_mine); without them the app works the
// same numbers out from p_good.
import { colors } from '../theme';
import type { Plan, PlanRun } from './planner';
import { sunPosition, SUN_UP_GEO } from '../utils/sunEngine';
import { daylit } from './stopPagePure';

export type Verdict = 'good' | 'even' | 'long' | 'skip';
export const VERDICT_TEXT: Record<Verdict, string> = { good: 'Good bet', even: 'Toss-up', long: 'Long shot', skip: 'Skip' };
// The app's palette is black and white with one green: Good bet green, Toss-up white, Long shot light grey, Skip grey.
export const VERDICT_COLOR: Record<Verdict, string> = { good: colors.signalOk, even: colors.textPrimary, long: '#b5b5b5', skip: colors.textSecondary };

// Phil, 28 Nov 2026 ("Shouldn't good bet be higher than 50%"): 50% is a coin flip, about the share of winter daylight
// hours the Tetons are out anyway. Good bet from 70%, Toss-up 40-69%, Long shot 10-39%, Skip under 10%.
export const GOOD_AT = 0.7, EVEN_AT = 0.4, LONG_AT = 0.1;
// The word follows the number AS SHOWN (whole percents; round 10: a 39.6% chance reads "40%" and must not be a Long shot).
export const verdictOf = (p: number | null | undefined): Verdict => {
  if (p == null || !Number.isFinite(p)) return 'skip';
  const q = Math.round(100 * p);
  return q >= Math.round(GOOD_AT * 100) ? 'good' : q >= Math.round(EVEN_AT * 100) ? 'even' : q >= Math.round(LONG_AT * 100) ? 'long' : 'skip';
};

// ---- What T's sources say about the peaks, in words beside the CHANCE number (round 5, 1 Dec 2026) -------------------
// The count (how many of T's sources give the peaks better-than-even odds) and the chance (their average) can point
// different ways: run 5 showed "All 6 say peaks hidden" over "40% CHANCE · Toss-up" and "peaks out in 2 of 6 forecasts"
// beside 47-49%. When the count's direction disagrees with the chance's band (most / all "hidden" while the chance is
// 40%+, or most / all "out" while it is under 40%) the words say "sources split on the peaks" instead of a count.
// n = sources saying out, of = sources, pct = the chance shown beside it (0-100).
// Round 10 (1 Dec 2026, NEW-3 again: "all 6 say peaks hidden" beside 34%, "6 of 7 say peaks hidden" beside 39%, "all 6"
// beside 23%): the direction rule above let through a count whose SIZE reads against the chance. A reader takes
// "6 of 7 hidden" as about 1 in 7 (14%), not 39%. The cause: the count is how many sources give the peaks better-than-even
// odds, the chance is the average of their odds; six sources each at 30-45% are "all hidden" by count and 39% by chance.
// So below the Good bet line a count is also refused when its share (n of of) is more than COUNT_SLACK points from the
// chance shown. Unanimous sources then read "sources unsure about the peaks" (they agree, none is sure), mixed ones
// "sources split on the peaks". At 70%+ "all 6 say peaks out" stays (the chance is a good bet either way).
// Round 12 (fourth review, T16: "sources unsure about the peaks" beside "sources split on the peaks", two near-twins a
// reader had to guess apart): ONE phrase for both, "sources unsure about the peaks" (T's sources give no clear answer:
// they disagree, or none is sure). Day weather says what it means once (UNSURE_MEANS).
export const UNSURE_WORDS = 'sources unsure about the peaks';
export const SPLIT_WORDS = UNSURE_WORDS;
export const UNSURE_MEANS = "Unsure: T's weather sources disagree about the peaks. CHANCE is their average.";
// Round 12 (fourth review, NEW-3: Thu Cunningham "5 of 7 say peaks hidden" over 39%: 2 of 7 out reads as 29%, ten points
// off, inside the old 15-point slack). A count is a whole number of sources, so it can only be as close to the chance as
// half of one source's share: the slack is that half share plus a point for rounding (6 sources 9.3 points, 7 sources
// 8.1); a count further off reads "sources unsure about the peaks".
// Round 13 (fifth review, NEW-3: Wed Moulton "5 of 7 say peaks hidden" beside 36%, Thu Shane "5 of 7" beside 34%): both
// passed the half-a-source rule (2 of 7 = 29%, 7 and 5 points off, slack 8.1), and a reader still did the sum: "2 of 7 is
// 29%, not 36%". The count is how many sources lean out (better than even odds), the chance their average, so the two only
// agree when the count's share reads as the number beside it. A count is shown only when its share, in whole percents, is
// within COUNT_READ points of the chance shown (2 of 7 = 29% beside 25-33%); else "sources unsure about the peaks". "All 6
// say peaks hidden" reads as "no chance", so it stays beside a Skip (under 10%); "all 6 say peaks out" beside a Good bet.
export const COUNT_READ = 4;
export const COUNT_SLACK = COUNT_READ;
export const countSlack = (_of: number) => COUNT_READ;
export function countDisagrees(n: number, of: number, pct: number | null | undefined): boolean {
  if (pct == null || !Number.isFinite(pct) || !(of > 0)) return false;
  const hid = of - n, q = Math.round(pct);
  if ((hid > n && pct >= EVEN_AT * 100) || (n > hid && pct < EVEN_AT * 100)) return true;
  if (q >= Math.round(GOOD_AT * 100)) return false;
  if (n === 0 && q < Math.round(LONG_AT * 100)) return false;
  return Math.abs(Math.round((100 * n) / of) - q) > COUNT_READ;
}
// How many sources a day is read from, and why that number can differ from another day's (round 13, N5-7: finished visits
// said "All 6 say ..." and the days ahead "5 of 7 say ...", and no screen said why). T's builds leave out a source that has
// no forecast for the day, and one that only repeats another source's forecast that day (Teton Live, Mon / Tue: the US
// short-range model repeated another and was counted once: 6 sources; Wed / Thu: 7).
// Sweep 2 (#12, B-14): short. "6 weather sources this day (one with no forecast, or a copy of another, is left out)."
export const sourcesLine = (of: number) =>
  `${of} weather sources this day (one with no forecast, or a copy of another, is left out).`;
// The words for a count that does not fit the chance beside it. Sweep 2 (#9, B-3): sources that all point the same way
// are not "unsure" (8:45 AM read "sources unsure about the peaks" with 0 of 6 saying out, 8:55 AM "all 6 say peaks hidden"):
// they all lean that way, none of them sure, and the chance beside the words says how far: "all 6 lean hidden" (24%).
// Only sources that point different ways are "unsure".
// A lean that points against the number beside it (a chance read at another moment) stays "unsure".
export const notFitWords = (n: number, of: number, pct?: number | null) => {
  const q = pct == null || !Number.isFinite(pct) ? null : Math.round(pct);
  if (n === 0 && (q == null || q < 50)) return of === 2 ? 'both lean hidden' : `all ${of} lean hidden`;
  if (n === of && (q == null || q >= 50)) return of === 2 ? 'both lean out' : `all ${of} lean out`;
  return SPLIT_WORDS;
};
// "5 of 6 say peaks hidden" / "all 6 say peaks out" / "sources split on the peaks" / "sources unsure about the peaks".
export function peaksWords(n: number, of: number, pct?: number | null): string {
  const hid = of - n;
  if (n === hid) return SPLIT_WORDS;
  if (countDisagrees(n, of, pct)) return notFitWords(n, of, pct);
  if (n === of) return `all ${of} say peaks out`;
  if (hid === of) return `all ${of} say peaks hidden`;
  return n > hid ? `${n} of ${of} say peaks out` : `${hid} of ${of} say peaks hidden`;
}
// "peaks out in 2 of 6 forecasts" (the best-window line, the chart's tooltip), or the split / unsure words.
export function peaksOutIn(n: number, of: number, pct?: number | null, unit = ' forecasts'): string {
  return countDisagrees(n, of, pct) ? notFitWords(n, of, pct) : `peaks out in ${n} of ${of}${unit}`;
}

export const BIG = new Set(['GOD', 'S']);
export const isBig = (tier: string | null | undefined) => BIG.has(tier ?? '');

// How many forecasts T's chances are out of: T's own count when it publishes one, else 6 for
// Wyoming and 8 for the Faroes (its ECMWF members). Light-only days (no forecast reaches them
// yet) have none: T plays typical weather for the date.
export function forecastCount(run: PlanRun | null | undefined): number | null {
  if (!run) return null;
  if (run.stats?.days?.[0]?.light_only) return null;
  const n = Number(run.stats?.n_fc);
  if (Number.isFinite(n) && n > 0) return n;
  return run.params?.tz === 'Atlantic/Faroe' ? 8 : 6;
}
export const isLightOnly = (run: PlanRun | null | undefined) => !!run?.stats?.days?.[0]?.light_only;

type V = { p_good?: number | null; n_fc?: number | null; n_good?: number | null; why?: string | null };

// ---- ONE chance per stop (Phil, 30 Nov 2026; app walk-through fix, 1 Dec 2026) ------------------------------------
// Every screen shows one number called CHANCE: the chance the peaks are out at the visit's time, from T's own weather
// sources. The plan loaders (useDayPlanner, the week, fetchPlans) run oneChance on every plan they read, so every
// reader of visit.p_good (stop cards, the day number, the week tiles, verdict words, best-day hints, the stop page,
// the old Planner screens) gets that same number:
//   1. T's `peaks` on the visit (peaks out at its best moment);
//   2. else the day's sky (RPC t_day_sky: per 15 min the share of T's sources that say the peaks are out), best slot
//      over the stay: fine-under-cloud stops (T publishes no peaks for them) and Phil's own rows T did not score;
//   3. else T's calibrated good-shot chance (`chance`), else T's raw share (old plans, typical-light days).
// A visit wholly in the dark (the sun below the horizon for its whole stay at the stop: blue hour before sunrise, after
// sunset) is no good shot whatever the peaks do: its number is the lower of the peaks number and T's own good-shot
// chance (calibrated, else raw, else 0), and `dark` says "before sunrise" / "after sunset" for the card.
// The earlier values stay on the visit: p_raw (T's raw share of forecasts with a good shot), p_calib (T's calibrated
// good-shot chance), n_good_shot (T's count of forecasts with a good shot). p_src says where the number came from.
// Idempotent: running it again (e.g. on a plan saved on the phone) gives the same numbers.
export type ChanceSky = { slots: { t: string; out: number; n?: number; of?: number }[] } | null | undefined;
export type ChancePlace = { lat?: number | null; lng?: number | null; duration_minutes?: number | null } | null | undefined;
export type ChanceCtx = { sky?: ChanceSky; place?: (stopId: string) => ChancePlace };
const fin = (x: unknown): number | null => (typeof x === 'number' && Number.isFinite(x) ? x : null);
const MIN = 60_000;

// The peaks-out chance (0-1) over a stay from the day's sky: its best 15-min slot from 8 min before the start to the
// end; a stay between two slots takes the nearest one within 31 min. null = the sky does not cover it.
// ok (round 8, NEWER-2): the daylight rule (stopPagePure daylit): a slot with the sun down is never a stay's best moment.
export function skyOver(sky: ChanceSky, startMs: number, endMs: number, ok?: ((iso: string) => boolean) | null): number | null {
  if (!sky?.slots?.length || !Number.isFinite(startMs)) return null;
  const b = Number.isFinite(endMs) ? Math.max(endMs, startMs) : startMs;
  let best: number | null = null, near: number | null = null, gap = 31 * MIN;
  for (const sl of sky.slots) {
    const t = Date.parse(sl.t);
    if (!Number.isFinite(t)) continue;
    if (t >= startMs - 8 * MIN && t <= b && (!ok || ok(sl.t)) && (best == null || sl.out > best)) best = sl.out;
    if (Math.abs(t - startMs) < gap) { gap = Math.abs(t - startMs); near = sl.out; }
  }
  const o = best ?? near;
  return o == null ? null : Math.max(0, Math.min(1, o / 100));
}

// When a visit ends: its own end, else its start plus the stop's length.
export function visitEndMs(v: { start?: string | null; end?: string | null }, place?: ChancePlace): number {
  const a = Date.parse(v.start ?? '');
  const e = Date.parse(v.end ?? '');
  if (Number.isFinite(e)) return e;
  return a + Math.max(0, Number(place?.duration_minutes ?? 0)) * MIN;
}

// "before sunrise" / "after sunset" when the sun is below the horizon at the stop for the whole stay, else null.
export function darkOf(v: { start?: string | null; end?: string | null }, place?: ChancePlace): 'before sunrise' | 'after sunset' | null {
  const lat = Number(place?.lat), lng = Number(place?.lng);
  const a = Date.parse(v.start ?? '');
  if (place?.lat == null || place?.lng == null || !Number.isFinite(lat) || !Number.isFinite(lng) || !Number.isFinite(a)) return null;
  const b = Math.max(a, visitEndMs(v, place));
  for (let t = a; ; t = Math.min(b, t + 15 * MIN)) {
    if (sunPosition(t, lat, lng).geo >= SUN_UP_GEO) return null;
    if (t >= b) break;
  }
  // Morning or evening: the sun is in the east before sunrise, in the west after sunset.
  return sunPosition(a, lat, lng).az < 180 ? 'before sunrise' : 'after sunset';
}

// The same rule for a row of the day by its own time label (no plan behind it): the card's words. A row that starts before
// sunrise and stays into daylight is no dark stay and says nothing (24 Dec 2026: Taggart Lake 6:30 AM - 1:10 PM on a
// finished day read "After sunset", because any row starting with the sun down did).
export function darkRowText(startMs: number | null | undefined, place?: ChancePlace): 'Before sunrise' | 'After sunset' | null {
  if (startMs == null || !Number.isFinite(startMs)) return null;
  const d = darkOf({ start: new Date(startMs).toISOString() }, place);
  return d === 'before sunrise' ? 'Before sunrise' : d === 'after sunset' ? 'After sunset' : null;
}

export function oneChance<P extends { visits?: any[] }>(plans: (P | null | undefined)[], ctx: ChanceCtx = {}): P[] {
  for (const p of plans) for (const v of p?.visits ?? []) {
    if (!v || v.booked) continue;
    if (!('p_raw' in v)) v.p_raw = fin(v.p_good);
    if (!('n_good_shot' in v) && 'n_good' in v) { v.n_good_shot = v.n_good; delete v.n_good; }
    const calib = fin(v.chance);
    if (calib != null) v.p_calib = calib;
    const raw = fin(v.p_raw);
    const peaks = fin(v.peaks);
    // Only visits T scores (or Phil's rated rows): never a hotel, gear shop or booking.
    if (raw == null && calib == null && peaks == null && v.rated !== true) continue;
    const place = ctx.place?.(v.stop_id);
    const a = Date.parse(v.start ?? '');
    let p = peaks, src = 'peaks';
    if (p == null) { p = skyOver(ctx.sky, a, visitEndMs(v, place), daylit(place?.lat, place?.lng)); src = 'sky'; }
    if (p == null) { p = calib ?? raw; src = calib != null ? 'calib' : 'raw'; }
    const dark = p == null ? null : darkOf(v, place);
    if (dark) { v.dark = dark; p = Math.min(p!, calib ?? raw ?? 0); } else delete v.dark;
    if (p == null) { v.p_good = null; delete v.p_src; continue; }
    v.p_good = p; v.p_src = src;
    // T's best time that day (old plans: the "Try 10:00" chip) in the same number, else no such hint.
    if (v.best && v.best.start) {
      const bs = Date.parse(v.best.start);
      const sb = skyOver(ctx.sky, bs, bs + Math.max(0, visitEndMs(v, place) - a), daylit(place?.lat, place?.lng));
      if (sb != null) v.best = { ...v.best, p_good: sb };
      else if (src !== 'calib' && src !== 'raw') v.best = null;
    }
  }
  return plans.filter((p): p is P => !!p);
}
// Each stop's position and length from the trip's days (the dark check and stays without an end need them).
export function placesOf(days: any[] | null | undefined): (stopId: string) => ChancePlace {
  const m = new Map<string, ChancePlace>();
  for (const d of days ?? []) for (const st of d?.stops ?? []) if (st?.id) m.set(st.id, st);
  return id => m.get(id) ?? null;
}
// Does a plan need the day's sky? Only when a rated visit has no peaks number of its own (fine-under-cloud stops,
// Phil's rows T did not score) and the day has a forecast.
export function needsSky(plans: ({ visits?: any[] } | null | undefined)[], run: PlanRun | null | undefined): boolean {
  if (!run || isLightOnly(run)) return false;
  return plans.some(p => (p?.visits ?? []).some(v => v && !v.booked && fin(v.peaks) == null
    && (v.rated === true || fin(v.p_raw) != null || fin(v.p_good) != null || fin(v.chance) != null)));
}
// Kept for the old callers: the same rule with no sky and no stop positions (peaks, else T's chance).
export function withChance<P extends { visits?: any[] }>(plans: P[]): P[] {
  return oneChance(plans);
}
const cap = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);

// The chance in words, the ONE number every screen shows: "47% chance" (p_good = the chance the peaks are out, set by
// oneChance at plan load). T's own member counts ("24 of 51 forecasts") and "about 5 in 10" are a different measure and
// are no longer shown (emulator run 3, 1 Dec 2026: Details reasons said "24 of 51 forecasts there, about 5 in 10 here"
// beside cards that say 47%). A day the forecast does not reach is light only: "4 in 10 typical days".
export function chancePct(p: number | null | undefined): string {
  return `${Math.round((p ?? 0) * 100)}%`;
}
export function countText(v: V, run: PlanRun | null | undefined): string {
  const p = v.p_good ?? 0;
  if (isLightOnly(run)) {
    const k = Math.round(p * 10);
    return k <= 0 ? 'under 1 in 10 typical days' : k >= 10 ? 'nearly every typical day' : `${k} in 10 typical days`;
  }
  return `${chancePct(p)} chance`;
}

// "Good bet · 47% chance".
export function chanceText(v: V, run: PlanRun | null | undefined): string {
  return `${VERDICT_TEXT[verdictOf(v.p_good)]} · ${countText(v, run)}`;
}

// The reason in words: T's own when it gives one, else from the count.
export function reasonText(v: V, run: PlanRun | null | undefined): string {
  if (v.why) return cap(v.why);
  const p = v.p_good ?? 0;
  const c = countText(v, run);
  if (isLightOnly(run)) return p > 0 ? `No forecast yet: good light ${c}` : 'No forecast yet: the light is rarely right here then';
  return `${cap(c)} the peaks are out`;
}

// Expected good shots of the big subjects (GOD + S) on a plan: each one's chance added up.
export function expShots(plan: Plan | undefined, tierOf: (id: string) => string | null | undefined, big = true): number {
  if (!plan) return 0;
  const seen = new Set<string>();
  let t = 0;
  for (const v of plan.visits) {
    if (v.p_good == null || seen.has(v.stop_id)) continue;
    const tier = tierOf(v.stop_id);
    if (!tier || (big ? !isBig(tier) : isBig(tier))) continue;
    seen.add(v.stop_id);
    t += v.p_good;
  }
  return t;
}
export const shotsText = (x: number) => (x >= 9.95 ? String(Math.round(x)) : x.toFixed(1));

// The day number (Phil, 28 Nov 2026: "It should just be a number that represents how good the day is for shooting"):
// the average chance over the rated stops on a plan, at the plan's times, out of 10. Tiers do not enter: they decide
// what T goes for, not how good the day is, so a day of A and B stops in great weather scores high. A stop visited
// twice counts once, at its better visit. null = no rated stop with a chance on the plan.
// A visit that is over (T's `done`: before the re-plan that made the plan) is history and shows no number anywhere, so it
// does not count either (emulator run 7, 1 Dec 2026: Tue read "6 /10 Toss-up day" over cards of 76%, 76%, 77% because
// T's plan still held its 7:15 AM Cunningham Cabin at 33%, done before the camera re-plan; the trip page then reads the
// day number off the cards themselves: stopHint cardsTen).
export function dayTen(plan: Plan | undefined | null, tierOf: (id: string) => string | null | undefined): number | null {
  if (!plan) return null;
  const best = new Map<string, number>();
  for (const v of plan.visits) {
    if (v.p_good == null || v.done || !tierOf(v.stop_id)) continue;
    best.set(v.stop_id, Math.max(best.get(v.stop_id) ?? 0, v.p_good));
  }
  return tenOfShown([...best.values()]);
}
// ---- ONE day number for the week tile and the day bar (parity Q-03, Phil 2 Dec 2026) ----------------------------------
// A closed tile read dayTen(T's plan) and an opened day with no changes read its cards (stopHint cardsTen), so today's
// tile changed when tapped: T's visits over since the last re-plan still counted closed and not open, and a place on the
// day twice counted twice closed and once open. Now both read T's plan by the opened day's rules: the visits still ahead
// by the clock (nowMs, today only; T's own `done` too), each place once at its better visit, nailed places and unrated
// stops left out. A T visit that is your own row too (same place, starting within 10 min: not a change) counts with the
// number your card shows for it (your plan's visit), so the day bar matches the cards on a day that is T's plan.
// planVisits = exactly the visits the number counts (the tile's curve draws the same ones: parity Q-14).
type DayVisit = { stop_id: string; name?: string | null; start?: string | null; end?: string | null; p_good?: number | null; done?: boolean; booked?: boolean };
export type PlanTenOpts = { mine?: { visits: DayVisit[] } | null; nailed?: Set<string> | null; nowMs?: number | null };
const placeKeyOf = (v: DayVisit) => String(v.name ?? '').trim().toLowerCase() || v.stop_id;
export function planVisits<V extends DayVisit>(plan: { visits: V[] } | undefined | null, tierOf: (id: string) => string | null | undefined,
  opts: PlanTenOpts = {}): (V & { shown: number })[] {
  const out: (V & { shown: number })[] = [];
  for (const v of plan?.visits ?? []) {
    if (!v || v.booked || v.done || v.p_good == null || !tierOf(v.stop_id) || opts.nailed?.has(v.stop_id)) continue;
    const a = Date.parse(v.start ?? '');
    const e = Date.parse(v.end ?? v.start ?? '');
    if (opts.nowMs != null && Number.isFinite(e) && e <= opts.nowMs) continue;   // over: history
    let shown = v.p_good;
    if (opts.mine && Number.isFinite(a)) {
      const twin = opts.mine.visits.find(m => m && m.p_good != null && !m.done && placeKeyOf(m) === placeKeyOf(v)
        && Math.abs(Date.parse(m.start ?? '') - a) < 10 * 60_000);
      if (twin) shown = twin.p_good!;
    }
    out.push({ ...v, shown });
  }
  return out;
}
export function planTen(plan: { visits: DayVisit[] } | undefined | null, tierOf: (id: string) => string | null | undefined,
  opts: PlanTenOpts = {}): number | null {
  const best = new Map<string, number>();
  for (const v of planVisits(plan, tierOf, opts)) best.set(placeKeyOf(v), Math.max(best.get(placeKeyOf(v)) ?? 0, v.shown));
  return tenOfShown([...best.values()]);
}

// The day number from the chances AS THE CARDS SHOW THEM (whole percents), out of 10 (round 10, 1 Dec 2026: Thu's
// cards read 39%, 39%, 40%, 40%, 40%, 40% under "3/10 · Long shot day"; the day must be read off the same numbers the
// reader sees). null = no chance.
export const pctShown = (p: number) => Math.round(100 * p);
export function tenOfShown(ps: number[]): number | null {
  if (!ps.length) return null;
  let t = 0;
  for (const p of ps) t += pctShown(p);
  return t / (10 * ps.length);
}
// The day's word is the stops' word on the day's exact average (the same thresholds as a stop's chance), and the number
// shown stays inside that word's band (App walk-through, 1 Dec 2026: "4/10 Toss-up day" sat over stops reading 33%,
// 34%, 34% Long shot, because 3.5 rounded up into Toss-up): Good bet 7-10, Toss-up 4-6, Long shot 1-3, Skip 0.
// Round 10 rounded the average to the nearest whole; round 12 replaced that (see tenShown below): the number is the tens
// of the average percent, the word that percent's word, so the number, its word and the stops' words share one band.
// The week tile's last line and what a screen reader hears for it (round 9, run 10: today's tile read "same from now",
// a word the review had flagged on the tiles; the day bar for the same state says "REST OF TODAY" and "Matches T from
// now on"). past = done; no plan; stops in or out; only new times; today's morning differed but the rest matches; matches.
export function tileWords(tile: { past: boolean; planned: boolean; changes: number; moves: number; earlier?: boolean; unknown?: boolean } | null | undefined): { text: string; label: string } {
  if (!tile) return { text: '', label: '' };
  if (tile.past) return { text: 'done', label: 'done' };
  if (tile.unknown) return { text: '', label: 'loading' };
  if (!tile.planned) return { text: 'not planned', label: 'not planned' };
  if (tile.changes) { const t = `${tile.changes} change${tile.changes === 1 ? '' : 's'}`; return { text: t, label: t }; }
  if (tile.moves) return { text: 'new times', label: 'new times' };
  if (tile.earlier) return { text: 'rest matches', label: 'matches T from now on' };
  return { text: 'matches T', label: 'matches T' };
}

// Round 12 (fourth review, 2 Dec 2026, T5 / R3-10 again: Thu read "4/10 · Toss-up day" over four Long shot stops of 32,
// 39, 38 and 35%; their average 36% rounded to 4, inside the Toss-up band). Rounding to the nearest whole cannot keep the
// day's word with its stops: an average of 35-39% always rounds into Toss-up, 65-69% into Good bet. ONE rule since: the
// day is read like one stop at its average chance. The average of the shown percents is rounded to a whole percent (the
// way every card shows its chance), its word is that percent's word (Good bet 70+, Toss-up 40-69, Long shot 10-39, Skip
// under 10), and the number out of 10 is that percent's tens (36% -> 3, 39.7% -> 40% -> 4, 77% -> 7, 100% -> 10). The
// number and its word share the stops' bands, so a day of Long shot stops can never read Toss-up, nor a day of Toss-ups
// Long shot. tenPct gives the average percent for the Details line ("average chance 36%").
export const tenPct = (x: number) => Math.max(0, Math.min(100, Math.round(10 * x + 1e-9)));
export const tenShown = (x: number) => Math.floor(tenPct(x) / 10 + 1e-9);
export const tenText = (x: number | null | undefined) => (x == null ? '–' : String(tenShown(x)));
export const tenVerdict = (x: number | null | undefined): Verdict | null => (x == null ? null : verdictOf(tenShown(x) / 10));

// Which plan this is and when it was made: "Evening plan · 9:30 PM", "Morning re-plan · 6:40 AM".
// The planner version that made the plan (Phil, 8 Nov 2026): "T (BA)" once solver-replay v91 stamps it.
export function planVersionText(run: PlanRun | null | undefined): string {
  const v = run?.stats?.version ?? run?.params?.version;
  return v ? `T (${v})` : 'T';
}

export function planKindText(run: PlanRun | null | undefined): string {
  const v = run?.stats?.version ?? run?.params?.version;
  const base = planKindBase(run);
  if (!v) return base;
  return base === 'T plan' ? planVersionText(run) : `${planVersionText(run)}: ${base.charAt(0).toLowerCase()}${base.slice(1)}`;
}

// The same in plain words, without the version code (App walk-through T16: "T (BL)" means nothing to a reader).
export function planKindPlain(run: PlanRun | null | undefined): string {
  const b = planKindBase(run);
  return b === 'T plan' ? "T's plan" : `T's ${b.charAt(0).toLowerCase()}${b.slice(1)}`;
}

function planKindBase(run: PlanRun | null | undefined): string {
  const step = run?.stats?.step;
  if (isLightOnly(run)) return 'Week plan · no forecast yet';
  if (step === 'morning') return 'Morning re-plan';
  if (step === 'early') return 'Morning re-plan (cameras)';
  if (step === 'now') return 'Re-plan now';
  if (step === 'night') return 'Evening plan';
  if (step === 'week') return 'Week plan · forecast';   // a rest-of-trip day planned on the forecast (fc_live, 28 Nov 2026)
  return 'T plan';
}

// The morning re-plan is useless once the day's first shoot has started (Teton Live 2 Nov:
// re-plan at 6:40, first stop 6:00). Returns the first stop's start when the plan came after it.
export function lateReplan(run: PlanRun | null | undefined, plans: (Plan | undefined)[]): string | null {
  if (!run || run.stats?.step !== 'morning') return null;
  const made = Date.parse(run.created_at);
  let first: string | null = null;
  for (const p of plans) for (const v of p?.visits ?? []) {
    if (v.start && v.p_good != null && (!first || v.start < first)) first = v.start;
  }
  return first && Date.parse(first) < made ? first : null;
}
