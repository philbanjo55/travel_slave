// A stop's chance on the shown day at a given time (the trip page's cards and the stop page read the same function, so
// the two show one number). Pure (no React): tools/day_number/stop_hint_test.ts runs it in node.
import { LIGHT_WORDS, PlanVisit, clock12, labelMinutes, tzMinutes } from './planner';
import { VERDICT_TEXT, countText, isLightOnly, tenOfShown, verdictOf } from './plannerWords';
import type { DayPlanner } from '../components/planner/DayPlannerHints';

// A stop's T chance at its time on the shown day, its light, and one hint: a better time that
// day, else a better trip day (both from T's own plans).
export type StopHint = { p: number; light: string | null; chip: string | null; changed?: boolean; done?: boolean; count: string; peaks?: number | null;
  // The whole stay is in the dark: the card says so instead of a verdict (plannerWords oneChance).
  dark?: 'before sunrise' | 'after sunset' | null;
  // No visit of the place within 20 min of the row's time: p is another time of day's chance (the stop page then reads the
  // row's own time off the day's curve instead, look-around #5).
  offTime?: boolean };
// A visit of the same place counts too (27 Nov 2026, Phil: only Snake River had a chip after Accept): the trip holds one
// entry per visit of a place, and an Accept can put a different entry of the place on the day than the one T's plan
// named, so a miss by entry falls back to the plan's visit with the same name.
const placeName = (n: unknown) => String(n ?? '').trim().toLowerCase();
// timeLabel = the time the row shows. A visit of the place at another time of day must not speak for this row (Phil,
// 28 Nov 2026: Snake River Overlook at 3:45 PM read "Done · this time has passed" at 1:25 PM in Jackson: the row had
// taken the sunrise visit, which was over when T planned): the plan's visit of the place nearest the row's time wins,
// and "done" is only said when that visit is the row's own time.
// p is the visit's p_good = the one CHANCE number (oneChance). A row of Phil's that T did not score (1 Dec 2026: Jenny
// Lake on Tue, 10:45 AM-5:15 PM, "your day" held another entry of the once-only place than T's plan, so T gave it no
// number) takes the number of T's own visit of the place at the same time.
export function stopHint(stopId: string, planner: DayPlanner | null, name?: string | null, timeLabel?: string | null): StopHint | null {
  const tz: string | undefined = planner?.run?.params?.tz;
  const at = labelMinutes(timeLabel);
  const gap = (x: PlanVisit) => { const m = x.start ? tzMinutes(x.start, tz) : null; return at == null || m == null ? null : Math.abs(m - at); };
  const mineOf = (x: PlanVisit) => x.stop_id === stopId || (!!name && placeName(x.name) === placeName(name));
  let key = stopId;
  let v = planner?.byStop.get(stopId);
  if (!v && planner && name) {
    for (const [k, x] of planner.byStop) if (placeName(x.name) === placeName(name)) { v = x; key = k; break; }
  }
  let offTime = false;
  if (planner && at != null && (!v || v.p_good == null || (gap(v) ?? 0) > 20)) {
    const all = [...(planner.mine?.visits ?? []), ...(planner.best?.visits ?? [])].filter(x => mineOf(x) && x.p_good != null && gap(x) != null);
    const near = all.sort((x, y) => gap(x)! - gap(y)!)[0];
    if (near && gap(near)! <= 20) { v = near; if (planner.byStop.has(near.stop_id)) key = near.stop_id; }
    else if (v && v.p_good != null) offTime = true;
  }
  stopId = key;
  if (!v || v.p_good == null) return null;
  const light = v.light ? LIGHT_WORDS[v.light] ?? v.light : null;
  const count = countText(v, planner?.run).replace(/ forecasts$/, '');
  // Over by the time of the newest re-plan: done, no chance or hint (worksheet B2).
  if (v.done && !offTime) return { p: v.p_good, light: null, chip: null, done: true, count: '' };
  const peaks = typeof v.peaks === 'number' && Number.isFinite(v.peaks) ? v.peaks : null;
  const dark = v.dark ?? null;
  if (planner?.changed.has(stopId)) return { p: v.p_good, light, chip: null, changed: true, count, peaks, dark, offTime };
  const better = planner?.betterDay.get(stopId);
  const tryAt = v.best && v.best.p_good != null && verdictOf(v.best.p_good) !== verdictOf(v.p_good) && v.best.p_good > v.p_good ? v.best : null;
  const chip = dark ? null : tryAt ? `Try ${clock12(tryAt.start, tz)} · ${VERDICT_TEXT[verdictOf(tryAt.p_good)]}`
    // the other day's number, not its word (look-around #2: "Better Wed · 68%"); betterDays decides on a real gain
    : better ? `Better ${better.day ?? (better.dayNumber != null ? `Day ${better.dayNumber}` : '')} · ${Math.round(100 * better.p_good)}%` : null;
  return { p: v.p_good, light, chip, count, peaks, dark, offTime };
}


// The day number from the cards as they are drawn (emulator run 7, 1 Dec 2026: Tue's cards read 76%, 76%, 77% under
// "6 /10 Toss-up day": the number came from T's plan, which still held a 7:15 AM visit T had made before the camera
// re-plan, and not the 6:30 AM ski outing under way on Phil's list). On a day that IS T's plan ("THIS DAY") the trip page
// shows Phil's rows, so the number is the average of exactly the numbers those cards show: each rated photo row with a
// chance (the same stopHint as the card), a place twice counted once at its better row; rows that are over (history,
// no number), nailed places (no number) and typical-light days (no number) are left out. null = no card with a number.
export type CardRow = { id: string; name?: string | null; time_label?: string | null; duration_minutes?: number | null; shot_type?: string | null };
export function cardsTen(rows: CardRow[], planner: DayPlanner | null, opts: { nowMin?: number | null; past?: boolean; minutesOf: (label?: string | null) => number | null }): number | null {
  if (!planner?.run || opts.past || isLightOnly(planner.run)) return null;
  const best = new Map<string, number>();
  for (const r of rows) {
    if (!r?.id || !r.shot_type || r.shot_type === 'logistics' || !planner.tiers?.get(r.id)) continue;
    const a = opts.minutesOf(r.time_label);
    if (opts.nowMin != null && a != null && a + Number(r.duration_minutes ?? 0) <= opts.nowMin) continue;   // over: history
    if (planner.nailed?.has(r.id)) continue;
    const h = stopHint(r.id, planner, r.name, r.time_label);
    if (!h || h.done) continue;
    const k = placeName(r.name) || r.id;
    best.set(k, Math.max(best.get(k) ?? 0, h.p));
  }
  return tenOfShown([...best.values()]);
}
