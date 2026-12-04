// The old Planner screens (trip menu > Open the Planner) brought in line with the trip page (walk-through X4 / X5,
// 1 Dec 2026). Seen at 8:45 PM Mon 30 Nov: a brief for Monday (over), "Use this plan…" on a finished day, day scores
// as "good shots" decimals beside the trip page's /10, "OUTLOOK" on a day the forecast reached, "DAY 5" labels.
// Pure (no React Native): tools/old_planner/old_planner_test.ts.
import { parseISO, format } from 'date-fns';
import { parseTimeLabel } from '../utils/sunEngine';
import { dayTen, tenText, tenVerdict, VERDICT_TEXT, isLightOnly } from './plannerWords';
import type { Plan, PlanRun } from './planner';
import { colors } from '../theme';

const minutesOf = (label?: string | null) => parseTimeLabel((label ?? '').replace(/^~\s*/, ''));

// A trip day is over (history, nothing to act on) once its date is before today where the trip is, or it is today
// and every shoot stop with a time has ended (the trip page's "Today's stops are done").
// ONE rule for "today is over" (round 11): the trip page's tile "done" and day bar (tripClock.dayOver) and the old
// Planner (dayIsOver) both read this, so the two never disagree on the same minute.
export function stopsOver(stops: { time_label?: string | null; duration_minutes?: number | null; shot_type?: string | null }[] | null | undefined,
                          nowMin: number, mins: (label?: string | null) => number | null = minutesOf): boolean {
  const shoots = (stops ?? []).filter((s: any) => s?.shot_type && s.shot_type !== 'logistics' && mins(s.time_label) != null);
  return shoots.length > 0 && shoots.every((s: any) => mins(s.time_label)! + (s.duration_minutes ?? 0) <= nowMin);
}
export function dayIsOver(day: { date?: string | null; stops?: any[] | null }, today: string, nowMin: number): boolean {
  if (!day.date) return false;
  if (day.date < today) return true;
  if (day.date > today) return false;
  return stopsOver(day.stops, nowMin);
}

// The first trip day still ahead (today while it is not over), else null when the trip is over.
export function aheadDay<D extends { date?: string | null; stops?: any[] | null }>(days: D[], today: string, nowMin: number): D | null {
  return days.filter(d => d.date).sort((a, b) => String(a.date).localeCompare(String(b.date)))
    .find(d => !dayIsOver(d, today, nowMin)) ?? null;
}

// The whole trip is over (sweep 2, A-1 / C-1 / C-8: the last evening's bar offered "Re-plan from tomorrow on" with no day
// left): it has dated days and none is still ahead (after its last day, or its last day with every shoot stop ended).
// One rule for the trip page bar, the Re-plan buttons and the old Planner tabs. Nothing to re-plan then.
export function tripIsOver(days: { date?: string | null; stops?: any[] | null }[] | null | undefined, today: string, nowMin: number): boolean {
  const ds = (days ?? []).filter(d => d.date);
  return ds.length > 0 && aheadDay(ds, today, nowMin) == null;
}

// "Tue 1 Dec": every day label on these screens (no "DAY 5", no "D5").
export const dayLabel = (date: string) => format(parseISO(date), 'EEE d MMM');

// What a day's plan is made from: over / the forecast / typical light (no "OUTLOOK": the forecast reaches 7 days).
export type DayTag = 'past' | 'forecast' | 'typical';
export const DAY_TAG_TEXT: Record<DayTag, string> = { past: 'OVER', forecast: 'FORECAST', typical: 'TYPICAL LIGHT' };
export const TAG_COLOR: Record<DayTag, string> = { past: colors.textTertiary, forecast: colors.signalOk, typical: colors.textSecondary };
export function dayTag(over: boolean, run: PlanRun | null | undefined): DayTag | null {
  if (over) return 'past';
  if (!run) return null;
  return isLightOnly(run) ? 'typical' : 'forecast';
}

// The day number out of 10 for T's plan and Phil's own order (as the trip page: dayTen), with the day's word.
// Your order has no number when it is worth nothing (times passed, no light), as the old screens did.
export function dayScores(best: Plan | undefined, mine: Plan | undefined, tierOf: (id: string) => string | null | undefined) {
  const ten = dayTen(best, tierOf);
  const tenMine = mine && mine.mean > 0 ? dayTen(mine, tierOf) : null;
  const v = tenVerdict(ten);
  return { ten, tenMine, word: v ? `${VERDICT_TEXT[v]} day` : null };
}
// "3/10", "–" when there is no number.
export const outOf10 = (x: number | null | undefined) => (x == null ? '–' : `${tenText(x)}/10`);
// "3/10 · your own list 2" (your own list only when it differs; the trip page's words, X4 round 5).
export function tenPair(ten: number | null, tenMine: number | null): string {
  if (ten == null) return outOf10(tenMine);
  return tenMine != null && tenText(tenMine) !== tenText(ten) ? `${outOf10(ten)} · your own list ${tenText(tenMine)}` : outOf10(ten);
}

// T's own reason on a visit of the Plans tab, in the app's words (X4, round 5, 1 Dec 2026: "moved here from your Fri,
// Nov 27: good in 0 of 6 forecasts today" beside "33% chance"). A day that is over is never named ("moved here from
// another day"); a count of forecasts is dropped, so only the one CHANCE number on the row speaks. today = the trip's
// date (YYYY-MM-DD); the year of a named day is today's (or the next, across New Year).
const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
// onDay: the place (another entry of it) is already on Phil's list for that date (round 10, R3-7: Tue's Snake River
// Overlook and Jenny Lake read "Moved here from another day" while both were on Tuesday; T's plan had used the trip's
// entry of the place from another day). Then the place was not moved here, and no "moved here" is said.
export function moveWhyPlain(why: string | null | undefined, today: string, onDay = false): string | null {
  if (!why) return null;
  if (onDay && /^\s*moved here from\b/i.test(String(why))) return null;
  let t = String(why).replace(/[:,;]?\s*(good|a good shot)?\s*in \d+ of \d+ forecasts( today| there| here| then)?(\s*vs \d+ of \d+( forecasts)?( at yours| there| here)?)?/gi, '').trim();
  t = t.replace(/from your (Mon|Tue|Wed|Thu|Fri|Sat|Sun)\w*,? (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w* (\d{1,2})/gi, (all, wd: string, mon: string, d: string) => {
    const y = Number(today.slice(0, 4)), m = MONTHS.indexOf(mon.slice(0, 3).toLowerCase()) + 1;
    let iso = `${y}-${String(m).padStart(2, '0')}-${String(Number(d)).padStart(2, '0')}`;
    if (Number(today.slice(5, 7)) === 12 && m === 1) iso = `${y + 1}${iso.slice(4)}`;
    return iso < today ? 'from another day' : `from ${wd.slice(0, 3)}`;
  });
  t = t.replace(/[:,;\s]+$/, '');
  return t ? t.charAt(0).toUpperCase() + t.slice(1) : null;
}
