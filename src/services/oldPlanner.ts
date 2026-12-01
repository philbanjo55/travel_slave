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
export function dayIsOver(day: { date?: string | null; stops?: any[] | null }, today: string, nowMin: number): boolean {
  if (!day.date) return false;
  if (day.date < today) return true;
  if (day.date > today) return false;
  const shoots = (day.stops ?? []).filter((s: any) => s?.shot_type && s.shot_type !== 'logistics' && minutesOf(s.time_label) != null);
  return shoots.length > 0 && shoots.every((s: any) => minutesOf(s.time_label)! + (s.duration_minutes ?? 0) <= nowMin);
}

// The first trip day still ahead (today while it is not over), else null when the trip is over.
export function aheadDay<D extends { date?: string | null; stops?: any[] | null }>(days: D[], today: string, nowMin: number): D | null {
  return days.filter(d => d.date).sort((a, b) => String(a.date).localeCompare(String(b.date)))
    .find(d => !dayIsOver(d, today, nowMin)) ?? null;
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
// "3/10 · your order 2" (your order only when it differs).
export function tenPair(ten: number | null, tenMine: number | null): string {
  if (ten == null) return outOf10(tenMine);
  return tenMine != null && tenText(tenMine) !== tenText(ten) ? `${outOf10(ten)} · your order ${tenText(tenMine)}` : outOf10(ten);
}
