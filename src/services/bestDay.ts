// ONE "best day" for a place, used by every screen that names one (trip page hints, the Stops page, the stop page's
// day strip, the old Planner's Subjects tab). App walk-through, 1 Dec 2026: three screens named three different best
// days for Snake River Overlook, and two of them were days already over.
//
// Rule: the best day is the day STILL AHEAD (today counts while the visit has not ended) on which T's plan gives the
// place its highest shown chance. A day that is over is never a best day. No visit ahead = no best day (null).
import type { TWeek, Placement } from './plannerWeekPure';
import { placements } from './plannerWeekPure';

// `today` = the trip's own date (YYYY-MM-DD, trip time zone). `now` = the moment now (omit to count all of today): a
// visit of today that has already ended is not ahead. A place is one or more stop rows (repeat visits): pass every id.
export function bestDayAhead(week: TWeek | null, stopIds: string | string[], today: string, now?: Date | null): Placement | null {
  const ids = Array.isArray(stopIds) ? stopIds : [stopIds];
  const seen = new Set<string>();
  const all: Placement[] = [];
  for (const id of ids) for (const p of placements(week, id)) {
    const k = `${p.date}|${p.visit.stop_id}|${p.visit.start}`;
    if (seen.has(k)) continue;
    seen.add(k);
    if (p.date < today) continue;
    const end = p.visit.end ?? p.visit.start;
    if (p.date === today && now && end && new Date(end).getTime() <= now.getTime()) continue;
    all.push(p);
  }
  all.sort((a, b) => (b.visit.p_good ?? 0) - (a.visit.p_good ?? 0) || (a.date < b.date ? -1 : 1));
  return all[0] ?? null;
}
