// The pure half of plannerWeek (no network, no React): where T puts a stop across the trip,
// T's chance at Phil's own time, and the week's totals.
import type { Plan, PlanRun, PlanVisit } from './planner';
import { expShots, isBig } from './plannerWords';

export type TDay = { date: string; dayNumber: number | null; run: PlanRun; mine?: Plan; best?: Plan };
export type TWeek = { days: TDay[]; byDate: Map<string, TDay>; at: number };

// Phil keeps one stop row per day for the same place (Snake River Overlook is three rows), and T
// may plan any of them. So a stop is matched by its place: the row's own id, or the same name.
const placeName = (n: string | null | undefined) => (n ?? '').toLowerCase().replace(/\s+/g, ' ').trim();
const keyCache = new WeakMap<TWeek, Map<string, string>>();
function keysOf(week: TWeek): Map<string, string> {
  let m = keyCache.get(week);
  if (!m) {
    m = new Map();
    for (const d of week.days) for (const p of [d.best, d.mine]) for (const v of p?.visits ?? []) if (v.name) m.set(v.stop_id, placeName(v.name));
    keyCache.set(week, m);
  }
  return m;
}
export function samePlace(week: TWeek | null, a: string, b: string): boolean {
  if (a === b) return true;
  if (!week) return false;
  const k = keysOf(week), ka = k.get(a);
  return !!ka && ka === k.get(b);
}
export function placeKey(week: TWeek | null, id: string): string { return (week && keysOf(week).get(id)) || id; }

// Where T's plans put a stop across the trip, best first (its T chance each time).
export type Placement = { date: string; dayNumber: number | null; visit: PlanVisit; run: PlanRun };
export function placements(week: TWeek | null, stopId: string): Placement[] {
  const out: Placement[] = [];
  for (const d of week?.days ?? []) {
    const v = d.best?.visits.find(x => x.p_good != null && samePlace(week, x.stop_id, stopId));
    if (v) out.push({ date: d.date, dayNumber: d.dayNumber, visit: v, run: d.run });
  }
  return out.sort((a, b) => (b.visit.p_good ?? 0) - (a.visit.p_good ?? 0) || a.date.localeCompare(b.date));
}
// Where T does a place that a day leaves out (round 5, 1 Dec 2026: on Thu the faded card said "T moved it to Tue" and
// Details "→ Wed instead", one reading the earliest of T's other days and the other the best): ONE answer for both,
// T's visit of the place on another day still ahead with the highest chance (ties: the earlier day). A visit of today
// that has already begun does not count (it is no longer somewhere to take the stop to).
export function movedTo(week: TWeek | null, stopId: string, date: string, today: string, nowMs: number = Date.now()): Placement | null {
  return placements(week, stopId).filter(p => p.date !== date && p.date >= today
    && !(p.date === today && p.visit.start && Date.parse(p.visit.start) < nowMs))[0] ?? null;
}
// T's chance for a stop at Phil's own time on a day ("your day").
export function mineVisit(week: TWeek | null, stopId: string, date: string): PlanVisit | null {
  return week?.byDate.get(date)?.mine?.visits.find(v => v.p_good != null && samePlace(week, v.stop_id, stopId)) ?? null;
}
// Your best visit of a place on a day and how many visits of it your list has that day (round 14, N6-1: Cunningham on Wed
// at 8:40 AM 20% and 4:30 PM 56%; Wed Details compared T's Thu move with 56%, Thu Details and the 8:40 stop page with 20%).
// One rule: a move of the place is compared with your BEST visit that day, and the time is named when there are two or more.
export function mineBest(week: TWeek | null, stopId: string, date: string): { visit: PlanVisit; count: number } | null {
  const vs = week?.byDate.get(date)?.mine?.visits.filter(v => v.p_good != null && samePlace(week, v.stop_id, stopId)) ?? [];
  if (!vs.length) return null;
  const visit = vs.reduce((a, b) => ((b.p_good ?? 0) > (a.p_good ?? 0) ? b : a));
  return { visit, count: vs.length };
}

// The week in good shots of the big subjects, from today on: T's plans vs Phil's own days,
// and how many big subjects T gives at least one good shot (chances combined per subject).
export type WeekTotals = { t: number; mine: number | null; days: number; covered: number; bigLeft: number };
export function weekTotals(week: TWeek | null, tierOf: (id: string) => string | null | undefined, fromDate: string,
                           done: (id: string) => boolean = () => false): WeekTotals | null {
  const ds = (week?.days ?? []).filter(d => d.date >= fromDate && d.best);
  if (!ds.length) return null;
  let t = 0, mine = 0, mineDays = 0;
  const miss = new Map<string, number>();
  const doneKeys = new Set<string>();
  for (const d of ds) {
    t += expShots(d.best, tierOf);
    if (d.mine) { mine += expShots(d.mine, tierOf); mineDays++; }
    for (const v of d.best!.visits) {
      if (v.p_good == null || !isBig(tierOf(v.stop_id))) continue;
      const k = placeKey(week, v.stop_id);
      miss.set(k, (miss.get(k) ?? 1) * (1 - v.p_good));
      if (done(v.stop_id)) doneKeys.add(k);
    }
  }
  const bigIds = new Set<string>();
  for (const d of ds) for (const p of [d.best, d.mine]) for (const v of p?.visits ?? []) {
    if (!isBig(tierOf(v.stop_id))) continue;
    if (done(v.stop_id)) doneKeys.add(placeKey(week, v.stop_id)); else bigIds.add(placeKey(week, v.stop_id));
  }
  for (const k of doneKeys) bigIds.delete(k);
  let covered = 0;
  for (const [k, m] of miss) if (!doneKeys.has(k)) covered += 1 - m;
  return { t, mine: mineDays === ds.length ? mine : null, days: ds.length, covered, bigLeft: bigIds.size };
}

// (bestElsewhere was removed 1 Dec 2026: every "better day" hint uses services/bestDay bestDayAhead.)
