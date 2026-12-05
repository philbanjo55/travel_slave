// ONE "best day" for a place, used by every screen that names one (trip page hints, the Stops page, the stop page's
// day strip, the old Planner's Subjects tab). App walk-through, 1 Dec 2026: three screens named three different best
// days for Snake River Overlook, and two of them were days already over.
//
// Rule (round 5, 1 Dec 2026): the best day is the day STILL AHEAD (today counts while the visit has not ended) on which
// the place shows its HIGHEST chance, counting T's visits AND Phil's own rows of it (each at the chance the screens show
// for it). The reviewer saw "Best: Thu" for Shane Cabins at 37% while Phil's own Wed row read 40% Toss-up, and
// "Best: Wed" for Snake River at 47% while Thu read 49%: the old rule looked at T's visits only. A day that is over is
// never a best day. No visit ahead = no best day (null). Ties go to the earlier day.
import type { TWeek, Placement } from './plannerWeekPure';
import { samePlace } from './plannerWeekPure';
import type { PlanRun, PlanVisit } from './planner';
import { dateAt } from './planner';
import { format } from 'date-fns';
import { EVEN_AT, isLightOnly } from './plannerWords';

const of = (week: TWeek | null, ids: string[], v: PlanVisit) => ids.some(id => samePlace(week, v.stop_id, id));

// The place's entries on one date (T's visits and Phil's own rows), each with the chance it shows, highest first.
// `now` (omit to count all of the day) drops an entry of `today` that has already ended.
export function placeOnDay(week: TWeek | null, stopIds: string | string[], date: string, today?: string | null, now?: Date | null): Placement[] {
  const ids = Array.isArray(stopIds) ? stopIds : [stopIds];
  const d = week?.byDate.get(date);
  if (!d) return [];
  const out: Placement[] = [];
  const seen = new Set<string>();
  for (const p of [d.best, d.mine]) for (const v of p?.visits ?? []) {
    if (v.p_good == null || v.booked || v.done || !of(week, ids, v)) continue;
    const k = `${v.stop_id}|${v.start}`;
    if (seen.has(k)) continue;
    seen.add(k);
    const end = v.end ?? v.start;
    if (today && date === today && now && end && new Date(end).getTime() <= now.getTime()) continue;
    out.push({ date, dayNumber: d.dayNumber, visit: v, run: d.run });
  }
  return out.sort((a, b) => (b.visit.p_good ?? 0) - (a.visit.p_good ?? 0));
}

// `today` = the trip's own date (YYYY-MM-DD, trip time zone). `now` = the moment now (omit to count all of today): a
// visit of today that has already ended is not ahead. A place is one or more stop rows (repeat visits): pass every id.
// Only days with a forecast count (look-around #7, 5 Dec 2026: the real Grand Teton trip, every day planned on typical
// light, named a "best day" whose number was no weather chance at all): a day T planned on typical light is never a best
// day. When every day ahead holding the place is typical light there is no best day (null; bestDayRead says why).
export function bestDayAhead(week: TWeek | null, stopIds: string | string[], today: string, now?: Date | null): Placement | null {
  return bestDayRead(week, stopIds, today, now).top;
}
// The best day and, when there is none, whether that is because every day ahead holding the place is typical light
// (typicalOnly: the Stops page then says "No forecast yet").
export function bestDayRead(week: TWeek | null, stopIds: string | string[], today: string, now?: Date | null): { top: Placement | null; typicalOnly: boolean } {
  let top: Placement | null = null, typical = false;
  for (const d of week?.days ?? []) {
    if (d.date < today) continue;
    const p = placeOnDay(week, stopIds, d.date, today, now)[0];
    if (!p) continue;
    if (isLightOnly(d.run)) { typical = true; continue; }
    const better = !top || (p.visit.p_good ?? 0) > (top.visit.p_good ?? 0)
      || ((p.visit.p_good ?? 0) === (top.visit.p_good ?? 0) && p.date < top.date);
    if (better) top = p;
  }
  return { top, typicalOnly: !top && typical };
}

// "Better Wed · 68%": the stop's best day still ahead in T's plans (services/bestDay, the one best-day rule: forecast days
// only) when it is another day with a real gain over here: at least BETTER_GAIN points higher and at least a Toss-up
// (look-around #2, 5 Dec 2026: 41% here -> 68% Wed had no chip because both read "Toss-up", while a 39% -> 40% step
// across the word line had one). Never a day that is over, never on a day that is over, never on a day planned on
// typical light (its number is no weather chance).
export const BETTER_GAIN = 10;
export function betterDays(week: TWeek | null, byStop: Map<string, PlanVisit>, date: string, run: PlanRun | null,
                           now: Date = new Date()): Map<string, { date: string; dayNumber: number | null; p_good: number; day: string }> {
  const out = new Map<string, { date: string; dayNumber: number | null; p_good: number; day: string }>();
  const today = dateAt(run?.params?.tz, now);
  if (!week || date < today || isLightOnly(run)) return out;
  for (const [stopId, v] of byStop) {
    const o = bestDayAhead(week, stopId, today, now);
    const here = Math.round(100 * (v.p_good ?? 0)), there = Math.round(100 * (o?.visit.p_good ?? 0));
    if (!o || o.date === date || there < here + BETTER_GAIN || there < Math.round(EVEN_AT * 100)) continue;
    out.set(stopId, { date: o.date, dayNumber: o.dayNumber, p_good: o.visit.p_good ?? 0, day: format(new Date(`${o.date}T12:00:00`), 'EEE') });
  }
  return out;
}
