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
import type { PlanVisit } from './planner';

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
export function bestDayAhead(week: TWeek | null, stopIds: string | string[], today: string, now?: Date | null): Placement | null {
  let top: Placement | null = null;
  for (const d of week?.days ?? []) {
    if (d.date < today) continue;
    const p = placeOnDay(week, stopIds, d.date, today, now)[0];
    if (!p) continue;
    const better = !top || (p.visit.p_good ?? 0) > (top.visit.p_good ?? 0)
      || ((p.visit.p_good ?? 0) === (top.visit.p_good ?? 0) && p.date < top.date);
    if (better) top = p;
  }
  return top;
}
