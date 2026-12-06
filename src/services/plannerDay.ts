// The trip page's day card, in words (no React, no network): the good shots T expects of the
// big subjects on T's plan and on Phil's own day, the week from today, one line per change
// saying where the stop went and why, and a flag when the morning re-plan came too late.
import { DayChange, Plan, PlanRun, PlanVisit, clockAt, labelMinutes, mineReason, tzMinutes } from './planner';
import { DarkEnd, LOWER_WORDS, RouteStop, chanceCmp, endsAfterDark, takenBy } from './stopPagePure';
import { VERDICT_TEXT, chancePct, countText, expShots, isBig, isLightOnly, lateReplan, planTen, verdictOf } from './plannerWords';
import { Placement, TWeek, WeekTotals, mineLeftOut, mineVisit, movedTo, samePlace, weekTotals } from './plannerWeekPure';
import { shortStop } from './dayOrder';
import { AsideCtx, asideSplit } from './wantedPure';

export type DayCore = {
  run: PlanRun | null; mine?: Plan; best?: Plan; tiers: Map<string, string>; week?: TWeek | null; nailed?: Set<string>;
};

export type DayScore = {
  mine: number | null; best: number; others: number; bigOnDay: boolean; reason: string | null; changes: DayChange[];
  reasons: string[]; week: WeekTotals | null; late: string | null; first: PlanVisit | null; lowerWhy: string | null;
  // The day number: how good the day is for shooting, out of 10 (plannerWords dayTen), T's plan and your order.
  ten: number | null; tenMine: number | null;
};
// The one CHANCE number in a reason ("47%"), or the typical-light words on a day the forecast does not reach.
const short = (v: { p_good?: number | null } | null | undefined, run: PlanRun | null | undefined) =>
  !v || v.p_good == null ? 'not scored' : isLightOnly(run) ? countText(v, run) : chancePct(v.p_good);
// T's own reason text when it gives one, unless it counts forecasts its own way ("good in 14 of 51 forecasts"): the app
// then words the change itself, in the one CHANCE number (emulator run 3, 1 Dec 2026).
const ownWhy = (why: unknown): string | null =>
  typeof why === 'string' && why && !/\b\d+ of \d+ forecasts\b|\bin 10 forecasts\b/.test(why) ? why : null;

// "Wed" for a trip date (YYYY-MM-DD): the date's own weekday, whatever the phone's time zone.
export const weekdayOf = (date: string) => new Date(`${date}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' });

// Today in the trip's own time zone (falls back to the plan's date).
export function tripToday(run: PlanRun | null | undefined, fallback: string): string {
  try { return new Intl.DateTimeFormat('en-CA', { timeZone: run?.params?.tz }).format(new Date()); } catch { return fallback; }
}
// Another day T plans a stop on that hasn't passed yet: the one plannerWeekPure movedTo names (the faded card's
// "T moved it to ..." reads the same).
const elsewhere = (week: TWeek | null, stopId: string, date: string, today: string) => {
  const p = movedTo(week, stopId, date, today);
  return p ? [p] : [];
};

// T keeps another visit of the same place on this same day (round 8, NEWER-3: Wed Details said "Cunningham Cabin: left
// out, 23% here; T has no better day left for it" while the list kept Cunningham Cabin 4:30 PM at 50%: T left out the
// 8:40 AM visit, not the place). The visit of T's plan of the place on this day, if any.
export function keptToday(planner: DayCore | null | undefined, stopId: string, name: string | null | undefined): PlanVisit | null {
  const key = (n: unknown) => String(n ?? '').trim().toLowerCase();
  return planner?.best?.visits.find(v => !v.booked && v.start && (samePlace(planner.week ?? null, v.stop_id, stopId) || key(v.name) === key(name))) ?? null;
}
// Why T leaves one of your rows off its day (round 15, N7-5: Thu's chip said "− Snake River Overlook → Wed" while the
// same 9:45 AM row and Details said "T keeps the 7:30 AM visit instead": two functions, two orders). ONE answer for the
// chip, the faded row, Details and the stop page: nailed; else T takes the place to another day ahead where your list
// does not have it (that is where this visit went: Wed's "Snake River Overlook from Thu"); else T keeps another visit
// of the place this day; else another day ahead that has it; else none.
export type SkipWhy = { kind: 'nailed' } | { kind: 'moved'; to: Placement } | { kind: 'kept'; visit: PlanVisit } | { kind: 'none' };
export function skipWhy(planner: DayCore | null | undefined, stopId: string, date: string, today: string, name?: string | null): SkipWhy {
  if (planner?.nailed?.has(stopId)) return { kind: 'nailed' };
  const week = planner?.week ?? null;
  const to = movedTo(week, stopId, date, today);
  if (to && !mineVisit(week, stopId, to.date)) return { kind: 'moved', to };
  const kept = keptToday(planner, stopId, name);
  if (kept?.start) return { kind: 'kept', visit: kept };
  return to ? { kind: 'moved', to } : { kind: 'none' };
}

// The numbers on one of your rows T leaves out (look-around #1, 5 Dec 2026: the faded row said "T moved it to Wed" with no
// number while both chances were loaded): your row's own chance and, when T takes the place to another day, T's chance
// there, "23% here · Wed 61%". `p` = the row's own chance (null when it has none at its own time: then only T's day). No
// numbers on a typical-light day or for a nailed place; a day T plans on typical light gets no number either.
export function goneNumbers(planner: DayCore | null | undefined, stopId: string, date: string, today: string,
                            p: number | null | undefined, name?: string | null): string | null {
  if (isLightOnly(planner?.run) || planner?.nailed?.has(stopId)) return null;
  const here = p != null && Number.isFinite(p) ? `${Math.round(100 * p)}% here` : null;
  const w = skipWhy(planner, stopId, date, today, name);
  if (w.kind === 'nailed') return null;
  const there = w.kind === 'moved' && w.to.visit.p_good != null && !isLightOnly(w.to.run)
    ? `${weekdayOf(w.to.date)} ${Math.round(100 * w.to.visit.p_good)}%` : null;
  return [here, there].filter(Boolean).join(' · ') || null;
}

// "4:30 PM" in the plan's time zone.
const clockOf = (iso: string | null | undefined, tz?: string) => {
  try { return iso ? new Intl.DateTimeFormat('en-US', { timeZone: tz, hour: 'numeric', minute: '2-digit', hour12: true }).format(new Date(iso)).replace(/[\u00a0\u202f]/g, ' ') : null; }
  catch { return null; }
};

// The day's changes, one per place (round 12, R4-7: Wed's tile said "7 changes" while its card showed 2 chips; the tile
// counted every row in or out, Cunningham's two left-out visits as two, and the card showed only the stops coming in).
// A stop T brings in from another day isn't also "left out" here (Phil had it twice); two left-out visits of one place
// are one change ("(both visits)", NEWER-7), keeping the time and chance of the better one. Time moves stay as they are.
export type PlaceChange = DayChange & { visits?: number };
export function placeChanges(changes: DayChange[], week: TWeek | null): PlaceChange[] {
  const added = changes.filter(c => c.kind === 'added').map(c => c.stop_id);
  const placeK = (c: DayChange) => String(c.name ?? '').trim().toLowerCase();
  const joined: PlaceChange[] = [];
  for (const c of changes) {
    if (c.kind === 'skipped' && added.some(a => samePlace(week, a, c.stop_id))) continue;
    const twin = c.kind === 'skipped' ? joined.find(j => j.kind === 'skipped' && placeK(j) === placeK(c)) : null;
    if (twin) {
      twin.visits = (twin.visits ?? 1) + 1;
      if (!c.begun) twin.begun = undefined;   // the place is "begun" only when every left-out visit of it has begun
      if ((c.wasP ?? -1) > (twin.wasP ?? -1)) { twin.wasP = c.wasP; twin.was = c.was; twin.dur = c.dur; }
      continue;
    }
    joined.push({ ...c });
  }
  return joined;
}
// ONE count of a day's changes for the week tile and the day card: places T brings in (in) and places T leaves out of
// the day (out); time moves are counted apart (the tile says "new times" when they are all there is).
// fixed (round 15, N7-4): places left out whose rows are under way now; they count, but Accept cannot change them, so a
// day whose only changes are these is on T's plan for "Use T's plan" (29 Nov 2026: the tile must reach "On T's plan").
export function changeCount(changes: DayChange[], week: TWeek | null): { in: number; out: number; total: number; moves: number; fixed: number } {
  const j = placeChanges(changes, week);
  const n = (k: DayChange['kind']) => j.filter(c => c.kind === k).length;
  return { in: n('added'), out: n('skipped'), total: n('added') + n('skipped'), moves: n('moved'), fixed: j.filter(c => c.kind === 'skipped' && c.begun).length };
}

// One line per change: where the stop goes and why, in T's own chances.
// Two visits of one place on the day that T both leaves out are ONE line (round 8, NEWER-7: Thu Details listed
// "Snake River Overlook → Wed instead" twice, 50% vs 35% then 50% vs 40%): "(both visits)", the better of your chances.
export function moveReasons(changes: DayChange[], planner: DayCore, date: string): string[] {
  const run = planner.run, week = planner.week ?? null;
  const dateOfDay = (n: number | null | undefined) => week?.days.find(d => d.dayNumber === n)?.date ?? null;
  // Days by their weekday, never "Day 6" (T6, 1 Dec 2026: hints said "Day 3" for a Sunday that was over).
  const wd = (date: string | null | undefined, n?: number | null) => (date ? weekdayOf(date) : n != null ? `Day ${n}` : 'another day');
  const today = tripToday(run, date);
  const joined = placeChanges(changes, week);
  // T's plan for the day as a route (round 12): what T does at your time is the only reason the app gives of its own
  const tz: string | undefined = run?.params?.tz;
  const route: RouteStop[] = (planner.best?.visits ?? []).filter(v => v.start)
    .map(v => ({ name: v.name, arrive: v.arrive ? tzMinutes(v.arrive, tz) : null, from: tzMinutes(v.start, tz), to: v.end ? tzMinutes(v.end, tz) : null, drive: v.drive_min ?? null }));
  const yourTime = (c: DayChange) => {
    const a = labelMinutes(c.was);
    // round 13: only another stop T is AT during your time counts as a reason (a wait or a drive there is none)
    return a == null || !c.was ? null : takenBy(route.filter(r => String(r.name ?? '').trim().toLowerCase() !== String(c.name ?? '').trim().toLowerCase()), a, a + Math.max(15, c.dur ?? 0), c.was);
  };
  return joined.map(c => {
    const nm = c.visits && c.visits > 1 ? `${c.name} (${c.visits === 2 ? 'both' : `all ${c.visits}`} visits)` : c.name;
    // T's own reason when it gives one (move_why on its plan, newer solver), unless it counts forecasts.
    const tv: any = c.kind !== 'skipped' ? planner.best?.visits.find(v => v.stop_id === c.stop_id) : null;
    const why = ownWhy(tv?.move_why);
    if (why) return `${c.name}: ${why}`;
    if (c.kind === 'moved') {
      const now = c.p_good != null ? (isLightOnly(run) ? countText({ p_good: c.p_good }, run) : `${chancePct(c.p_good)} chance`) : 'not scored';
      // a move to a lower chance says so, then what T's plan does at your time (round 12)
      const lower = !isLightOnly(run) && c.p_good != null && c.wasP != null && Math.round(100 * c.p_good) < Math.round(100 * c.wasP) - 2;
      const at = lower ? yourTime(c) : null;
      if (lower) return `${c.name} ${c.was ?? ''} → ${c.now ?? '?'}: ${LOWER_WORDS} (${chancePct(c.p_good!)} vs ${short({ p_good: c.wasP }, run)} at your time)${at ? `; ${at}` : ''}`.replace('  ', ' ');
      return `${c.name} ${c.was ?? ''} → ${c.now ?? '?'}: ${now}${c.wasP != null ? `, vs ${short({ p_good: c.wasP }, run)} at your time` : ''}`.replace('  ', ' ');
    }
    if (c.kind === 'added') {
      const fromDate = c.fromDay ? dateOfDay(c.fromDay) : null;
      // A day that is over is never named as where T takes a stop from (walk-through T6): the stop just reads as added.
      const from = fromDate && fromDate >= today && fromDate !== date ? fromDate : null;
      // your visit of the place on that day that T leaves out there (round 15, N6-1), else your best one, with its time
      const there = from ? mineLeftOut(week, c.stop_id, from) : null;
      const fromRun = from ? week?.byDate.get(from)?.run : null;
      const thereAt = there?.visit.start ? clockOf(there.visit.start, fromRun?.params?.tz ?? run?.params?.tz) : null;
      const here = short({ p_good: c.p_good ?? 0 }, run);
      return from
        ? `${c.name} from ${wd(from)} at ${c.now ?? '?'}: ${here} here${there ? `, vs ${short(there.visit, fromRun)} at your ${wd(from)}${thereAt ? ` ${thereAt}` : ''}` : ''}`
        : `${c.name} added at ${c.now ?? '?'}: ${here}${isLightOnly(run) ? '' : ' chance'}`;
    }
    // Skipped: where T does it instead, if anywhere (skipWhy: the chip and the faded row say the same).
    const sw = skipWhy(planner, c.stop_id, date, today, c.name);
    if (sw.kind === 'nailed') return `${nm}: left out, already nailed`;
    const here = c.wasP != null ? short({ p_good: c.wasP }, run) : null;
    // T keeps another visit of the place this same day (NEWER-3)
    if (sw.kind === 'kept') {
      const kept = sw.visit;
      const at = clockOf(kept.start, run?.params?.tz);
      return `${c.name}${c.was ? ` ${c.was}` : ''}: T keeps the ${at ?? 'other'} visit instead (${short(kept, run)} there${here ? ` vs ${here} here` : ''})`;
    }
    // Round 12 (R4-1, fourth review: "→ Thu instead: Long shot, 32% there vs 38% here" read as the reason, and "it frees
    // this day for others" was said whether or not anything took the time): the two chances plainly, then what T's plan
    // does at your time, or that your time is free on it. Nothing else: T publishes no reason for these moves.
    const at = yourTime(c);
    const other = sw.kind === 'moved' ? sw.to : null;
    if (other) {
      const when = `${wd(other.date)}${other.visit.start ? ` ${clockOf(other.visit.start, other.run?.params?.tz ?? run?.params?.tz)}` : ''}`;
      if (isLightOnly(other.run)) return `${nm} → ${when} instead: no forecast there yet (typical light)${here ? `, ${here} here` : ''}${at ? `; ${at}` : ''}`;
      // the visit T leaves out, named by its time when your list has the place more than once that day (round 14 / 15, N6-1:
      // the other day's "from Wed" line names the same visit)
      const many = (c.visits ?? 1) > 1 || (mineLeftOut(week, c.stop_id, date)?.count ?? 1) > 1;
      const cmp = isLightOnly(run) ? `${short(other.visit, other.run)} there${here ? `, ${here} here` : ''}` : chanceCmp(other.visit.p_good, c.wasP, many ? c.was : null);
      return `${nm} → ${when} instead: ${cmp}${at ? `; ${at}` : ''}`;
    }
    return `${nm}: left out${here ? `, ${here} here` : ''}; no other day ahead has it${at ? `; ${at}` : ''}`;
  });
}

// Why T's day scores below your own list (NEW-6, round 5, 1 Dec 2026: Thu read "T'S PLAN 4/10 · your own list 5/10"
// under a big "Use T's plan" with no reason). One short line from the move reasons: the stop T takes to a better day
// (the biggest gain), else a stop T moves to a worse time of this day to fit its route, else T's general reason.
export function lowerWhyLine(changes: DayChange[], planner: DayCore, date: string): string {
  const week = planner.week ?? null, run = planner.run;
  const today = tripToday(run, date);
  const pct = (p: number | null | undefined) => `${Math.round((p ?? 0) * 100)}%`;
  let best: { gain: number; text: string } | null = null;
  for (const c of changes) {
    if (c.kind !== 'skipped' || planner.nailed?.has(c.stop_id)) continue;
    const o = movedTo(week, c.stop_id, date, today);
    if (!o || o.visit.p_good == null || isLightOnly(o.run)) continue;
    const gain = o.visit.p_good - (c.wasP ?? 0);
    if (gain <= 0 || (best && gain <= best.gain)) continue;
    best = { gain, text: `T moves ${shortStop(c.name)} to ${weekdayOf(o.date)}, where it's ${pct(o.visit.p_good)}${c.wasP != null ? ` vs ${pct(c.wasP)} here` : ''}` };
  }
  if (best) return best.text;
  const worse = changes.filter(c => c.kind === 'moved' && c.p_good != null && c.wasP != null && c.p_good < c.wasP)
    .sort((a, b) => (b.wasP! - b.p_good!) - (a.wasP! - a.p_good!))[0];
  if (worse) return `T moves ${shortStop(worse.name)} to ${worse.now ?? 'another time'}, a lower chance: ${pct(worse.p_good)} vs ${pct(worse.wasP)} at your time`;
  return 'T saves big subjects for better days';
}

export function dayScore(planner: DayCore | null, date: string, dayStops: any[], changes: DayChange[], nowMs: number = Date.now()): DayScore | null {
  if (!planner?.run || !planner.best) return null;
  const tierOf = (id: string) => planner.tiers.get(id) ?? null;
  const tz: string | undefined = planner.run.params?.tz;
  const reason = mineReason(planner.mine, date, dayStops, tierOf, tz);
  const best = planner.run.stats?.exp_big != null ? Number(planner.run.stats.exp_big) : expShots(planner.best, tierOf);
  const mine = reason ? null : planner.run.stats?.exp_big_mine != null ? Number(planner.run.stats.exp_big_mine) : expShots(planner.mine, tierOf);
  const bigOnDay = [planner.best, planner.mine].some(p => (p?.visits ?? []).some(v => isBig(tierOf(v.stop_id))));
  const first = planner.best.visits.filter(v => v.p_good != null && v.start).sort((a, b) => a.start!.localeCompare(b.start!))[0] ?? null;
  const today = tripToday(planner.run, date);
  const week = weekTotals(planner.week ?? null, tierOf, date < today ? date : today, id => !!planner.nailed?.has(id));
  // T's day can score below yours: it moved a big subject to a better day of the week.
  let lowerWhy: string | null = null;
  if (mine != null && best + 0.05 < mine) {
    const wk = planner.week ?? null;
    const gone = changes.find(c => c.kind === 'skipped' && isBig(tierOf(c.stop_id)) && elsewhere(wk, c.stop_id, date, today).length > 0);
    const to = gone ? elsewhere(wk, gone.stop_id, date, today)[0] : null;
    lowerWhy = gone && to
      ? `T's day is lower than yours because it moves ${gone.name} to Day ${to.dayNumber}, where it's a ${VERDICT_TEXT[verdictOf(to.visit.p_good)]}. The week is what counts.`
      : "T's day is lower than yours because it saves big subjects for better days. The week is what counts.";
  }
  return {
    mine, best, others: expShots(planner.best, tierOf, false), bigOnDay, reason, changes,
    // the week tile's own number (parity Q-03): T's plan by the opened day's rules, the clock on today
    ten: planTen(planner.best, tierOf, { mine: planner.mine, nailed: planner.nailed, nowMs: date === today ? nowMs : null }),
    tenMine: reason ? null : planTen(planner.mine, tierOf, { nailed: planner.nailed, nowMs: date === today ? nowMs : null }),
    // every change T makes on the day, once each (round 12, R4-1: Wed's Details left out North of Kelly and Oxbow Bend)
    reasons: moveReasons(changes, planner, date),
    week, late: lateReplan(planner.run, [planner.best, planner.mine]), first, lowerWhy,
  };
}


// ---- After sunset, in plain and true words (round 15, R3-4) ----------------------------------------------------------------
// "T's plan ends after dark: Cunningham Cabin to 5:15 PM (sunset 4:45 PM)" used sunset while T's own rule is done by civil
// dusk (5:16 PM there), and blamed T for a visit your own list has too (your 4:30-5:10 PM Cunningham). Now: "T's plan ends
// after sunset: Cunningham Cabin to 5:15 PM (sunset 4:45 PM, dark 5:16 PM), on your list too". mine = whether your own
// list has that place ending after sunset too (by place name); wd = the weekday, for the Accept bar's lines.
export function darkPart(x: DarkEnd, tz: string | null | undefined, mine: boolean, wd?: string | null): string {
  const c = (ms: number) => clockAt(new Date(ms), tz);
  return `${wd ? `${wd} ` : ''}${shortStop(x.name)} to ${c(x.end)} (sunset ${c(x.sunset)}${x.dark ? `, dark ${c(x.dark)}` : ''})${mine ? ', on your list too' : ''}`;
}
export const DARK_HEAD = "T's plan ends after sunset";
// Your rows of a day that end after sunset there, by place (lower-case short name): the "on your list too" test.
export function mineDarkPlaces(rows: { name?: string | null; time_label?: string | null; duration_minutes?: number | null; lat?: number | null; lng?: number | null }[],
                               startMs: (label: string | null | undefined) => number | null): Set<string> {
  const vs = rows.flatMap(r => {
    const a = startMs(r.time_label), d = Number(r.duration_minutes ?? 0);
    return a != null && d > 0 ? [{ name: String(r.name ?? ''), start: a, end: a + d * 60_000, lat: r.lat, lng: r.lng }] : [];
  });
  return new Set(endsAfterDark(vs).map(x => shortStop(x.name).toLowerCase()));
}

// ---- The Accept bar says what Accept does (round 13, fifth review, 2 Dec 2026) --------------------------------------------
// R3-4: T's own Wed plan runs Snake River Overlook to 5:15 PM (sunset 4:46 PM); the day bar said so, but the Accept bar
// ("Accept T's plan from now on") offered the whole week with no word. weekDark: every T row Accept would apply (today's
// still ahead, every later day's) that runs past sunset, in the day bar's own words, one line for the bar.
export function weekDark(week: TWeek | null | undefined, today: string, nowMs: number, tiers: Map<string, string | null> | null | undefined,
  posOf: (stopId: string) => { lat?: number | null; lng?: number | null } | null | undefined, tz?: string | null,
  mineOn?: (date: string) => Set<string>): string | null {
  const parts: string[] = [];
  let sunsetAt: number | null = null;
  for (const d of week?.days ?? []) {
    if (d.date < today || !d.best) continue;
    const vs = (d.best.visits ?? []).filter(v => !v.booked && !(v as any).done && v.start && v.end && tiers?.get(v.stop_id)
      && (d.date !== today || Date.parse(v.end) > nowMs));
    const dk = endsAfterDark(vs.map(v => ({ name: v.name, start: Date.parse(v.start!), end: Date.parse(v.end!), lat: posOf(v.stop_id)?.lat, lng: posOf(v.stop_id)?.lng })));
    const mine = mineOn ? mineOn(d.date) : new Set<string>();
    for (const x of dk) {
      parts.push(darkPart(x, tz, mine.has(shortStop(x.name).toLowerCase()), weekdayOf(d.date)));
      sunsetAt = sunsetAt ?? x.sunset;
    }
  }
  return parts.length ? `${DARK_HEAD}: ${parts.join('; ')}` : null;
}
// N5-3: the robot trip's preview read "4 moved or added · 4 new times" (8) and Accept then changed 14 stops: the line
// counted only stops that change day or time, while Accept (solver_apply_plan's stops_changed) also counts stops whose
// order or drive minutes change and the ones set aside. One line led by Accept's own total, then what it is made of.
// wanted = the TEST app's words (Wanted, not today, Phil 5 Dec 2026; ctx = the trip's clock, so a visit already over keeps
// no place); the main app keeps "N set aside".
export function acceptLine(r: any, wanted = false, ctx: AsideCtx | null = null): string {
  const all = (r?.days ?? []).flatMap((d: any) => d.stops ?? []);
  const moved = all.filter((x: any) => x.moved_from || x.kind === 'new').length;
  const retimed = all.filter((x: any) => x.retimed && !x.moved_from && x.kind !== 'new').length;
  const aside = (r?.set_aside ?? []).length;
  const total = Number.isFinite(Number(r?.stops_changed)) && r?.stops_changed != null ? Number(r.stops_changed) : moved + retimed + aside;
  const other = Math.max(0, total - moved - retimed - aside);
  // What Accept takes off a day keeps its rating: never "set aside" in the TEST app (it read as gone for good). Wanted is
  // counted in places (two entries of one place are one); the other entries taken off are extra visits.
  const split = wanted ? asideSplit(r, ctx) : null;
  const bits = [`${moved} moved or added`, ...(retimed ? [`${retimed} new time${retimed === 1 ? '' : 's'}`] : []),
    ...(split ? [
      ...(split.wanted.length ? [`${split.wanted.length} to Wanted, not today`] : []),
      // every other entry taken off is an extra visit (checkers, 5 Dec 2026: counted in places, the parts did not add
      // up to the total), so the parts always add up to Accept's own total
      ...(aside - split.wanted.length > 0 ? [`${aside - split.wanted.length} extra visit${aside - split.wanted.length === 1 ? '' : 's'} off`] : []),
    ] : aside ? [`${aside} set aside`] : []),
    ...(other ? [`${other} only reordered or new drive time`] : [])];
  return `${total} stop${total === 1 ? '' : 's'} change: ${bits.join(' · ')}`;
}
