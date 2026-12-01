// The trip page's day card, in words (no React, no network): the good shots T expects of the
// big subjects on T's plan and on Phil's own day, the week from today, one line per change
// saying where the stop went and why, and a flag when the morning re-plan came too late.
import { DayChange, Plan, PlanRun, PlanVisit, mineReason } from './planner';
import { VERDICT_TEXT, chancePct, countText, dayTen, expShots, isBig, isLightOnly, lateReplan, verdictOf } from './plannerWords';
import { TWeek, WeekTotals, mineVisit, movedTo, samePlace, weekTotals } from './plannerWeekPure';
import { shortStop } from './dayOrder';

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
// "4:30 PM" in the plan's time zone.
const clockOf = (iso: string | null | undefined, tz?: string) => {
  try { return iso ? new Intl.DateTimeFormat('en-US', { timeZone: tz, hour: 'numeric', minute: '2-digit', hour12: true }).format(new Date(iso)).replace(/[\u00a0\u202f]/g, ' ') : null; }
  catch { return null; }
};

// One line per change: where the stop goes and why, in T's own chances.
// Two visits of one place on the day that T both leaves out are ONE line (round 8, NEWER-7: Thu Details listed
// "Snake River Overlook → Wed instead" twice, 50% vs 35% then 50% vs 40%): "(both visits)", the better of your chances.
export function moveReasons(changes: DayChange[], planner: DayCore, date: string): string[] {
  const run = planner.run, week = planner.week ?? null;
  const dateOfDay = (n: number | null | undefined) => week?.days.find(d => d.dayNumber === n)?.date ?? null;
  // Days by their weekday, never "Day 6" (T6, 1 Dec 2026: hints said "Day 3" for a Sunday that was over).
  const wd = (date: string | null | undefined, n?: number | null) => (date ? weekdayOf(date) : n != null ? `Day ${n}` : 'another day');
  const today = tripToday(run, date);
  // A stop T brings in from another day isn't also "left out" here (Phil had it twice).
  const added = changes.filter(c => c.kind === 'added').map(c => c.stop_id);
  // skipped visits of one place joined (NEWER-7)
  const placeK = (c: DayChange) => String(c.name ?? '').trim().toLowerCase();
  const joined: (DayChange & { visits?: number })[] = [];
  for (const c of changes) {
    if (c.kind === 'skipped' && added.some(a => samePlace(week, a, c.stop_id))) continue;
    const twin = c.kind === 'skipped' ? joined.find(j => j.kind === 'skipped' && placeK(j) === placeK(c)) : null;
    if (twin) { twin.visits = (twin.visits ?? 1) + 1; if ((c.wasP ?? -1) > (twin.wasP ?? -1)) twin.wasP = c.wasP; continue; }
    joined.push({ ...c });
  }
  return joined.map(c => {
    const nm = c.visits && c.visits > 1 ? `${c.name} (${c.visits === 2 ? 'both' : `all ${c.visits}`} visits)` : c.name;
    // T's own reason when it gives one (move_why on its plan, newer solver), unless it counts forecasts.
    const tv: any = c.kind !== 'skipped' ? planner.best?.visits.find(v => v.stop_id === c.stop_id) : null;
    const why = ownWhy(tv?.move_why);
    if (why) return `${c.name}: ${why}`;
    if (c.kind === 'moved') {
      const now = c.p_good != null ? (isLightOnly(run) ? countText({ p_good: c.p_good }, run) : `${chancePct(c.p_good)} chance`) : 'not scored';
      return `${c.name} ${c.was ?? ''} → ${c.now ?? '?'}: ${now}${c.wasP != null ? `, vs ${short({ p_good: c.wasP }, run)} at your time` : ''}`.replace('  ', ' ');
    }
    if (c.kind === 'added') {
      const fromDate = c.fromDay ? dateOfDay(c.fromDay) : null;
      // A day that is over is never named as where T takes a stop from (walk-through T6): the stop just reads as added.
      const from = fromDate && fromDate >= today && fromDate !== date ? fromDate : null;
      const there = from ? mineVisit(week, c.stop_id, from) : null;
      const fromRun = from ? week?.byDate.get(from)?.run : null;
      const here = short({ p_good: c.p_good ?? 0 }, run);
      return from
        ? `${c.name} from ${wd(from)} at ${c.now ?? '?'}: ${here} here${there ? `, vs ${short(there, fromRun)} on ${wd(from)}` : ''}`
        : `${c.name} added at ${c.now ?? '?'}: ${here}${isLightOnly(run) ? '' : ' chance'}`;
    }
    // Skipped: where T does it instead, if anywhere.
    if (planner.nailed?.has(c.stop_id)) return `${nm}: left out, already nailed`;
    const here = c.wasP != null ? short({ p_good: c.wasP }, run) : null;
    // T keeps another visit of the place this same day (NEWER-3)
    const kept = keptToday(planner, c.stop_id, c.name);
    if (kept) {
      const at = clockOf(kept.start, run?.params?.tz);
      return `${c.name}${c.was ? ` ${c.was}` : ''}: T keeps the ${at ?? 'other'} visit instead (${short(kept, run)} there${here ? ` vs ${here} here` : ''})`;
    }
    const other = elsewhere(week, c.stop_id, date, today)[0];
    if (other) {
      const there = short(other.visit, other.run);
      if (isLightOnly(other.run)) return `${nm} → ${wd(other.date)} instead: no forecast there yet (typical light)${here ? `, ${here} here` : ''}`;
      const same = here != null && Math.abs((other.visit.p_good ?? 0) - (c.wasP ?? 0)) < 0.05;
      return same
        ? (here === there
          ? `${nm} → ${wd(other.date)} instead: same chance there (${there}), and it frees this day for others`
          : `${nm} → ${wd(other.date)} instead: about the same chance (${there} there, ${here} here), and it frees this day for others`)
        : `${nm} → ${wd(other.date)} instead: ${VERDICT_TEXT[verdictOf(other.visit.p_good)]}, ${there} there${here ? ` vs ${here} here` : ''}`;
    }
    return `${nm}: left out${here ? `, ${here} here` : ''}; T has no better day left for it`;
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
  if (worse) return `T moves ${shortStop(worse.name)} to ${worse.now ?? 'another time'} to fit its route: ${pct(worse.p_good)} vs ${pct(worse.wasP)} at your time`;
  return 'T saves big subjects for better days';
}

export function dayScore(planner: DayCore | null, date: string, dayStops: any[], changes: DayChange[]): DayScore | null {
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
    ten: dayTen(planner.best, tierOf), tenMine: reason ? null : dayTen(planner.mine, tierOf),
    reasons: moveReasons(changes.filter(c => isBig(tierOf(c.stop_id)) || c.kind !== 'skipped'), planner, date),
    week, late: lateReplan(planner.run, [planner.best, planner.mine]), first, lowerWhy,
  };
}

